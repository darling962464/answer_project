"""
知识库问答流式编排服务

职责:
- stream_answer: 流式问答唯一入口, 按"问题校验 -> 理解阶段 -> 历史清洗与追问改写 -> 检索阶段
  -> 意图识别与召回 -> 未命中短路 -> 生成阶段 -> 生成降级 -> 引用回查与结果归一化"编排,
  逐个 yield 事件 dict, 由路由层序列化为 SSE 的 data 行
- 事件种类只有三种: stage(阶段进度) / delta(增量文本) / done(最终结果, 字段与 /ai/chat 对齐)

设计要点:
1. 与同步链路的分工不变: 历史清洗、追问改写、意图识别、知识召回全部复用既有服务,
   本文件只负责"按什么顺序调、失败了怎么办、事件怎么发", 不重复实现任何业务规则
2. 提示词与模型客户端是流式专用: 纯文本系统提示词(rag_stream_prompt_service) + SSE 增量客户端
   (llm_stream_service), 同步链路的 JSON 模式与提示词完全不受影响
3. 未命中短路: 召回为空时直接发 done, 不发 stage(generate) 也不调生成模型, 与 /ai/chat 一致
4. 引用回查: 流式没有 usedSourceNumbers 字段, 改为正则扫答案里的 [n] 回查来源;
   模型忘记写引用时回落 top1, 保证"有命中就一定有出处"
5. hit 判定: 全文非空且全文不等于未命中固定话术; 固定话术与提示词第 2 条同源(同一个常量),
   模型按规则输出该句时即视为资料不足, 统一清空来源
6. 生成降级: 只在尚未发出任何 delta 时补发 top1 原文(抽取式), fallback=True 并记录原因;
   已经发出部分增量时保留已生成文本不再覆盖, 避免前端已经显示的文本被"回滚"

边界:
- 只读 MySQL 与 Chroma, 不写库、不记日志; 会话消息落库由步骤五的 Java 编排负责
- 只捕获生成环节的 ApiError(未配置 Key/超时/断流/上游报错); 其它编程性异常照常向上抛,
  由路由层的流内异常处理统一包成 error 事件
- 本函数为惰性生成器: 首次迭代才开始执行, 校验异常也在首次迭代时抛出;
  空问题的 HTTP 500 由路由层提前校验保证
"""
import re  # 标准库: 正则提取答案中的 [编号] 引用
import time  # 标准库: 全流程耗时统计(elapsedMs)
from typing import Iterator  # 标准库: 生成器返回类型标注

from sqlalchemy.orm import Session  # 第三方: 数据库会话类型标注(由路由层创建并传入)

from core.exceptions import ApiError  # 项目内: 业务异常(空问题/生成失败)
from services.context_service import normalize_history  # 项目内: 历史清洗(只留 role/content, 截断与条数裁剪)
from services.intent_fallback_service import recognize_with_fallback  # 项目内: 意图识别统一入口(含关键词降级)
from services.llm_stream_service import chat_stream  # 项目内: 流式对话模型客户端(逐段增量)
from services.query_rewrite_fallback_service import rewrite_with_fallback  # 项目内: 追问改写统一入口(短路 + 改写 + 降级)
from services.rag_stream_prompt_service import NO_HIT_ANSWER, build_stream_messages  # 项目内: 流式纯文本提示词与未命中话术
from services.retrieval_service import retrieve  # 项目内: 知识召回与相似度打分

# 问题长度上限(字符): 与 qa_service / 改写服务 / 检索接口一致, 超长截断而非报错
_MAX_QUESTION_CHARS = 500

# 答案长度上限(字符): 与 qa_answer_service._MAX_ANSWER_CHARS 同源, 防止模型超长输出撑大 done 事件
_MAX_ANSWER_CHARS = 2000

# 来源条数上限: 与默认 RETRIEVAL_TOP_K=5 一致; 模型写了更多编号时只保留前 5 个
_MAX_SOURCE_COUNT = 5

# 生成降级原因截断长度(字符): 与同步链路、意图识别 reason 的 200 字上限一致
_MAX_FALLBACK_REASON_CHARS = 200

# 上下文说明截断长度(字符): 与 qa_context_service 的上下文说明上限一致
_MAX_CONTEXT_REASON_CHARS = 200

# 引用编号正则: 匹配答案中的 [1] / [12] 这类标注, 编号即参考资料序号
_CITATION_PATTERN = re.compile(r"\[(\d+)\]")

# 卡片明细取值上限(字符): 明细只用于一行展示, 完整正文会撑大 SSE 事件
_MAX_META_VALUE_CHARS = 40

# 情绪与紧急度中文标签: 卡片直接展示中文, 避免前端再维护一份映射
_EMOTION_LABELS = {"positive": "正向", "neutral": "中性", "negative": "负向"}
_URGENCY_LABELS = {"high": "高", "medium": "中", "low": "低"}


def _step(
    stage: str,
    state: str,
    title: str,
    tool: str,
    detail: str,
    elapsed_ms: float | None = None,
    meta: list[dict] | None = None,
) -> dict:
    """构造 stage 事件(一步工具调用卡片的一次状态推送)

    参数:
    - stage: 步骤标识(rewrite/intent/retrieve/generate), 前端以它作为卡片主键
    - state: running 运行中 / done 已完成 / failed 失败
    - title: 卡片标题(中文)
    - tool: 工具名, 前端用等宽字体展示, 营造真实调用感
    - detail: 一行结果摘要
    - elapsed_ms: 本步耗时(毫秒), running 阶段传 None 则不下发该字段
    - meta: 展开区键值对 [{k, v}], 值统一截断到 40 字
    """
    event = {
        "type": "stage",
        "stage": stage,
        "state": state,
        "title": title,
        "tool": tool,
        "detail": detail,
        # 兼容旧字段: 早期前端读 text 展示阶段文案, 新前端优先读 detail
        "text": detail,
    }
    if elapsed_ms is not None:
        event["elapsedMs"] = max(0, int(elapsed_ms))
    if meta:
        # 空值条目直接丢弃: 未发生的改写说明、降级原因没必要占一行
        event["meta"] = [
            {"k": str(item["k"]), "v": str(item["v"])[:_MAX_META_VALUE_CHARS]}
            for item in meta
            if item.get("v") not in (None, "")
        ]
    return event


def stream_answer(
    db: Session,
    question: str,
    history: list[dict] | None = None,
    top_k: int | None = None,
    score_threshold: float | None = None,
) -> Iterator[dict]:
    """流式问答编排: 逐个 yield stage/delta/done 事件(只读, 不写库、不记日志)

    参数与 /ai/chat 的问答服务一致:
    - question: 客户本轮问题, 纯空白抛 ApiError, 超长截断到 500 字
    - history: 前端上传的历史对话, 允许为 None; 本函数内部清洗, 调用方无需预处理
    - top_k / score_threshold: 不传时由 retrieve 取 .env 的 RETRIEVAL_TOP_K / RETRIEVAL_SCORE_THRESHOLD

    产出事件:
    - {"type": "stage", "stage": "rewrite|intent|retrieve|generate", "state": "running|done",
      "title", "tool", "detail", "text", "elapsedMs", "meta": [{k, v}]}
      前端按 stage 归并"工具调用卡片": 同一步骤先 running(运行中) 再 done(带耗时与明细)
    - {"type": "delta", "text": 本次新增的文本片段}
    - {"type": "done", "answer", "hit", "sources", "intent", "retrievalTotal", "fallback",
      "fallbackReason", "elapsedMs", "contextApplied", "rewrittenQuestion", "contextFallback", "contextReason"}
    未命中时只有 rewrite/intent/retrieve 三步卡片 -> done, 不出现 generate 与 delta
    """
    # ---------- 1. 问题校验: 去空白判空 + 超长截断(首次迭代时执行, 路由层已提前校验过一次) ----------
    text = (question or "").strip()  # 纯空白视为未输入
    if not text:  # 空问题无法识别与检索, 与同步链路同一句提示
        raise ApiError("问答问题不能为空")
    text = text[:_MAX_QUESTION_CHARS]  # 截断而非报错: 长文本仍可正常问答

    # ---------- 2. 计时起点: 覆盖追问改写 + 意图识别 + 召回 + 生成全流程 ----------
    start = time.perf_counter()
    # 单个步骤的计时起点: 每步结束后重置, 卡片上的耗时由此算出
    mark = start

    # ---------- 3. 追问改写: 先发 running, 前端立刻点亮第一张卡片 ----------
    yield _step("rewrite", "running", "追问改写", "query_rewrite", "分析上下文与指代…")

    # 清洗只调用 context_service.normalize_history 一处实现, 改写短路与降级都在统一入口内完成;
    # searchQuestion 是最终用于意图识别、检索与生成的文本, 未改写或降级时等于原问题
    cleaned_history = normalize_history(history)
    rewrite = rewrite_with_fallback(cleaned_history, text)
    search_question = rewrite["searchQuestion"]

    # 改写摘要三态: 真的改写了 / 模型不可用降级 / 单轮无指代无需改写
    if rewrite["contextApplied"]:
        rewrite_detail = f"已改写为「{search_question}」"
    elif rewrite["contextFallback"]:
        rewrite_detail = "改写服务不可用，已用原问题检索"
    else:
        rewrite_detail = "单轮问题，无需改写"
    yield _step(
        "rewrite", "done", "追问改写", "query_rewrite", rewrite_detail,
        elapsed_ms=(time.perf_counter() - mark) * 1000,
        meta=[
            {"k": "原始问题", "v": text},
            {"k": "检索问题", "v": search_question},
            {"k": "上下文改写", "v": "是" if rewrite["contextApplied"] else "否"},
            {"k": "改写说明", "v": rewrite["contextReason"]},
        ],
    )
    mark = time.perf_counter()

    # ---------- 4. 意图识别: 独立一次模型调用, 必须单独成卡片, 否则会长时间停在"检索" ----------
    yield _step("intent", "running", "意图识别", "intent_recognize", "匹配意图、情绪与紧急度…")

    # 意图结果既作响应元数据, 也作后续提示词的辅助上下文; 意图为 unknown 不阻断回答
    intent = recognize_with_fallback(db, search_question, cleaned_history)
    confidence = float(intent.get("confidence") or 0)
    intent_detail = f"{intent.get('intentName') or '未知意图'} · 置信度 {round(confidence * 100)}%"
    if intent.get("fallback"):
        intent_detail += "（关键词降级）"
    yield _step(
        "intent", "done", "意图识别", "intent_recognize", intent_detail,
        elapsed_ms=(time.perf_counter() - mark) * 1000,
        meta=[
            {"k": "意图编码", "v": intent.get("intentCode")},
            {"k": "意图名称", "v": intent.get("intentName")},
            {"k": "置信度", "v": f"{round(confidence * 100)}%"},
            {"k": "情绪", "v": _EMOTION_LABELS.get(str(intent.get("emotion")), intent.get("emotion"))},
            {"k": "紧急度", "v": _URGENCY_LABELS.get(str(intent.get("urgency")), intent.get("urgency"))},
            {"k": "识别方式", "v": "关键词降级" if intent.get("fallback") else "模型识别"},
            # reason 在正常路径是识别说明, 仅降级时才是失败原因, 键名随之切换
            {"k": "降级原因" if intent.get("fallback") else "识别说明", "v": intent.get("reason")},
        ],
    )
    mark = time.perf_counter()

    # ---------- 5. 知识召回: 向量检索单独一张卡片, 运行中直接展示实际检索词 ----------
    yield _step("retrieve", "running", "知识检索", "kb_search", f"检索「{search_question}」…")

    # 召回内部保证索引就绪(缺集合/语料指纹变化时自动重建), 空库或全部低于阈值返回空列表
    hits = retrieve(db, search_question, top_k, score_threshold)

    # 命中摘要: 只取前 3 条给"来源名 · 相似度", 不放正文, 避免单条 SSE 事件过大
    hit_meta = [{"k": "检索词", "v": search_question}]
    for rank, item in enumerate(hits[:3], start=1):
        if item.get("sourceType") == "faq":
            label = f"{item.get('categoryName') or '未分类'} · {item.get('question') or '相关知识'}"
        else:
            label = f"{item.get('docName') or '未知文档'} 第 {item.get('chunkIndex') or 0} 块"
        hit_meta.append({"k": f"TOP{rank}", "v": f"{label} · {round(float(item.get('score') or 0) * 100)}%"})
    yield _step(
        "retrieve", "done", "知识检索", "kb_search",
        f"命中 {len(hits)} 条相关知识" if hits else "未命中任何知识",
        elapsed_ms=(time.perf_counter() - mark) * 1000,
        meta=hit_meta,
    )
    mark = time.perf_counter()

    # ---------- 6. 未命中短路: 不调生成模型, 直接发 done, 避免无依据编造 ----------
    if not hits:  # 知识库为空 / 全部低于阈值
        yield {
            "type": "done",
            "answer": NO_HIT_ANSWER,  # 固定话术(与提示词第 2 条同源)
            "hit": False,  # 未命中标记, 前端据此展示兜底话术
            "sources": [],  # 无来源
            "intent": intent,  # 意图元数据照常返回, 便于前端展示与统计
            "retrievalTotal": 0,  # 召回条数
            "fallback": False,  # 未调用生成模型, 不属于生成降级
            "fallbackReason": "",  # 无降级原因
            "elapsedMs": int((time.perf_counter() - start) * 1000),  # 改写 + 意图 + 召回总耗时
            "contextApplied": rewrite["contextApplied"],  # 是否真的发生改写
            "rewrittenQuestion": search_question if rewrite["contextApplied"] else "",  # 未改写给空串
            "contextFallback": rewrite["contextFallback"],  # 改写模型不可用并已降级
            "contextReason": str(rewrite["contextReason"] or "").strip()[:_MAX_CONTEXT_REASON_CHARS],  # 改写说明或降级原因
        }
        return

    # ---------- 8. 来源编号: 按相似度降序从 1 编号, rank 与提示词里的 [编号] 一一对应 ----------
    # 保留原 rank 不回炉重排: 模型只引用部分资料时, sources 里仍是 [2]、[4] 这样的原始编号
    sources = [{"rank": rank, **item} for rank, item in enumerate(hits, start=1)]

    # ---------- 7. 生成阶段: 纯文本提示词 + 流式模型, 每段增量原样转发并累加全文 ----------
    yield _step(
        "generate", "running", "回答生成", "llm_answer",
        f"基于 {len(sources)} 条资料生成回答…",
    )
    chunks: list[str] = []  # 已生成的增量片段, 按顺序拼接即全文
    fallback = False  # 生成降级标记: 模型不可用时为 True
    fallback_reason = ""  # 降级原因, 最多 200 字
    first_token_ms = None  # 首字延迟(毫秒): 体感最关键的一次等待, 单独作为卡片明细展示
    try:
        # chat_stream 惰性执行: 首次迭代才建立连接, Key 未配置/超时/断流都在迭代中抛 ApiError;
        # build_stream_messages 的参考资料编号与 sources 的 rank 同源, 模型输出的 [n] 可按下标回查
        for piece in chat_stream(build_stream_messages(search_question, intent, sources)):
            if piece and first_token_ms is None:  # 只记第一段非空增量
                first_token_ms = int((time.perf_counter() - mark) * 1000)
            chunks.append(piece)  # 先累加再转发: 即使转发侧中断, 全文仍然完整
            yield {"type": "delta", "text": piece}
    except ApiError as exc:
        # ---------- 8. 生成降级: 只处理模型侧故障, 编程性异常照常抛出 ----------
        # 触发场景: 未配置 Key、超时、连接失败、上游报错、中途断流;
        # 流式不做重试(重发会产生重复/错乱文本), 降级策略按"是否已发出增量"分两种
        fallback = True
        fallback_reason = str(exc.msg)[:_MAX_FALLBACK_REASON_CHARS]
        if not chunks:  # 尚未发出任何增量: 用 top1 命中原文作答(与同步链路降级一致)
            # FAQ 取标准答案, 文档块取块内容; strip 后截断, 与正常路径的答案上限一致
            raw_answer = str(sources[0].get("answer") or sources[0].get("content") or "").strip()[:_MAX_ANSWER_CHARS]
            if raw_answer:  # 原文为空(极端情况)不补发, 交给下方归一化按未命中处理
                chunks.append(raw_answer)
                yield {"type": "delta", "text": raw_answer}
        # 已发出部分增量: 保留已生成文本, 不覆盖、不清空, 只记录中断原因

    # ---------- 9. 答案归一化: 拼接全文、去空白、截断; hit 用"非空且不是未命中话术"判定 ----------
    answer = "".join(chunks).strip()[:_MAX_ANSWER_CHARS]
    # 固定话术与提示词第 2 条取自同一个常量, 模型按规则输出该句时即视为资料不足;
    # 若模型输出近似但不同的文本, 按命中处理并展示来源(与方案约定一致)
    hit = bool(answer) and answer != NO_HIT_ANSWER
    if hit:  # 命中: 按答案中的 [n] 回查来源
        numbers: list[int] = []  # 合法引用编号(去重后, 保持出现顺序)
        for value in _CITATION_PATTERN.findall(answer):
            number = int(value)
            # 编号必须在 1..len(sources) 内(越界编号说明模型编造了不存在的资料), 重复编号只保留一次
            if 1 <= number <= len(sources) and number not in numbers:
                numbers.append(number)
        numbers = sorted(numbers)[:_MAX_SOURCE_COUNT]  # 升序排列并限制条数
        if not numbers:  # 模型忘记写引用编号: 回落 top1, 保证答案至少有出处可查
            numbers = [1]
        cited_sources = [sources[number - 1] for number in numbers]  # rank 保留原编号, 不回炉重排
    else:  # 未命中: 统一固定话术并清空来源, 交前端兜底
        answer, cited_sources = NO_HIT_ANSWER, []

    # ---------- 10. 生成卡片收尾: 必须在最终 done 之前发出, 前端收到 done 会立即断流 ----------
    if fallback and not answer:  # 模型不可用且没有可抽取的原文
        generate_detail = "模型不可用，且无可用原文"
    elif fallback:  # 降级: 可能是 top1 原文, 也可能是中断前已生成的部分文本
        generate_detail = f"模型不可用，已降级作答（{len(answer)} 字）"
    else:
        generate_detail = f"已生成 {len(answer)} 字"
    yield _step(
        "generate", "done", "回答生成", "llm_answer", generate_detail,
        elapsed_ms=(time.perf_counter() - mark) * 1000,
        meta=[
            {"k": "首字延迟", "v": f"{first_token_ms} ms" if first_token_ms is not None else ""},
            {"k": "引用资料", "v": f"{len(cited_sources)} 条"},
            {"k": "生成降级", "v": "是" if fallback else "否"},
            {"k": "降级原因", "v": fallback_reason},
        ],
    )

    # ---------- 11. 最终事件: 字段与 /ai/chat 的 data 对齐, 供 Java 侧组装落库对象 ----------
    yield {
        "type": "done",
        "answer": answer,  # 模型生成答案 / 抽取式降级答案 / 未命中话术
        "hit": hit,  # 是否命中: 全文非空且不是固定话术
        "sources": cited_sources,  # 被引用的来源, rank 与答案中的 [编号] 一一对应
        "intent": intent,  # 意图元数据(含意图级 fallback)
        "retrievalTotal": len(hits),  # 召回条数
        "fallback": fallback,  # 生成降级标记
        "fallbackReason": fallback_reason,  # 降级原因, 最多 200 字
        "elapsedMs": int((time.perf_counter() - start) * 1000),  # 全流程总耗时
        "contextApplied": rewrite["contextApplied"],  # 是否真的发生改写
        "rewrittenQuestion": search_question if rewrite["contextApplied"] else "",  # 未改写给空串
        "contextFallback": rewrite["contextFallback"],  # 改写模型不可用并已降级
        "contextReason": str(rewrite["contextReason"] or "").strip()[:_MAX_CONTEXT_REASON_CHARS],  # 改写说明或降级原因
    }
