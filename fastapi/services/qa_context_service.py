"""
多轮问答编排服务

职责:
- answer_with_context: 多轮问答统一入口, 按"历史清洗 -> 追问判定与改写 -> 复用问答生成 -> 追加上下文标记"编排
- 改写后的问题直接作为本轮问题交给问答生成服务, 因此改写文本天然贯穿意图识别、向量召回与答案提示词三段,
  问答侧无需任何改动

设计要点:
1. 历史清洗只调用 context_service.normalize_history 一处实现: 改写与问答共用同一份清洗结果,
   避免接口层、服务层各写一套规则导致行为漂移
2. "要不要改写"的判定与失败降级全部由 rewrite_with_fallback 完成: 本文件只按顺序调用,
   不再重复判断历史是否为空、是否寒暄, 短路策略只保留一处
3. 清洗后的历史原样透传给问答生成服务, 供意图识别在提示词内看到历史消息;
   历史只用于补全追问, 不拼进答案提示词, 避免上一轮 AI 回答被当作知识依据引用
4. 答案生成、来源归一化与生成降级不复制: 直接复用问答生成服务, 本文件只做多轮前置处理与结果扩展

边界:
- 只读 MySQL 与 Chroma, 不写库、不记日志; 会话消息与检索日志由 Java 编排负责落库
- 空问题由问答生成服务抛出业务异常, 本文件不重复校验, 与单轮问答的行为保持一致
- 除空问题外不向上抛 ApiError: 改写模型不可用时已降级为原问题继续问答
"""
import time  # 标准库: 全流程耗时统计(elapsedMs)

from sqlalchemy.orm import Session  # 第三方: 数据库会话类型标注(由 FastAPI 依赖注入)

from services.context_service import normalize_history  # 项目内: 历史清洗(只留 role/content, 截断与条数裁剪)
from services.qa_answer_service import answer_with_llm  # 项目内: 问答最终服务(意图 + 召回 + 生成 + 来源归一化 + 降级)
from services.query_rewrite_fallback_service import rewrite_with_fallback  # 项目内: 追问改写统一入口(短路 + 改写 + 降级)

# 上下文说明截断长度(字符): 改写说明与降级原因共用
# 取值依据: 与改写服务、意图识别 reason、答案生成降级原因的 200 字上限一致,
# 响应体不会被超长说明撑大, 排查看原因时 200 字也足够定位
_MAX_CONTEXT_REASON_CHARS = 200


def answer_with_context(
    db: Session,
    question: str,
    history: list[dict] | None = None,
    top_k: int | None = None,
    score_threshold: float | None = None,
) -> dict:
    """多轮问答统一入口: 历史清洗 + 追问改写 + 复用问答生成 + 追加上下文标记(只读, 不写库)

    参数:
    - question: 客户本轮问题, 空问题由问答生成服务抛 ApiError
    - history: 前端上传的历史对话, 允许为 None; 本函数内部清洗, 调用方无需预处理
    - top_k / score_threshold: 不传时由检索服务取 .env 的 RETRIEVAL_TOP_K / RETRIEVAL_SCORE_THRESHOLD

    返回: {answer, hit, sources, intent, retrievalTotal, fallback, fallbackReason, elapsedMs,
          contextApplied, rewrittenQuestion, contextFallback, contextReason}
    - contextApplied=True: 本轮按追问改写过, rewrittenQuestion 为改写后的问题
    - contextFallback=True: 改写模型不可用, 已用原问题继续问答, contextReason 为原始错误
    - 其余 8 个字段为问答生成服务的原样透传, elapsedMs 覆盖改写与问答的总耗时

    异常: 空问题抛 ApiError("问答问题不能为空"); 编程性异常照常抛出
    """
    # ---------- 1. 计时起点: 覆盖追问改写 + 意图识别 + 知识召回 + 答案生成全流程 ----------
    start = time.perf_counter()

    # ---------- 2. 历史清洗: 只留 role/content, 单条截断 500 字, 只留最近 10 条 ----------
    # 清洗规则只保留这一份实现, 改写与问答复用同一结果, 各环节看到的上下文完全相同
    cleaned_history = normalize_history(history)

    # ---------- 3. 追问判定与改写: 短路与降级都在统一入口内完成 ----------
    # 覆盖: 无历史/纯寒暄/独立问题直接返回原问题(零额外模型调用);
    # 需要改写时调模型补全指代与省略, 模型不可用降级为原问题, 不阻断主链路
    rewrite = rewrite_with_fallback(cleaned_history, question)

    # ---------- 4. 复用问答生成: 改写后的问题直接作为本轮问题 ----------
    # 该文本会用于意图识别、向量召回与答案提示词, 改写因此贯穿问答全流程;
    # 清洗后的历史一并透传, 供意图识别看到上下文; 未命中短路与生成降级均沿用现有实现
    result = answer_with_llm(db, rewrite["searchQuestion"], cleaned_history, top_k, score_threshold)

    # ---------- 5. 返回组装: 问答字段原样透传, 追加多轮标记, 耗时覆盖全流程 ----------
    return {
        "answer": result["answer"],  # 答案: 命中为模型生成或抽取式降级, 未命中为固定话术
        "hit": result["hit"],  # 是否命中: false 时展示兜底话术与建单入口
        "sources": result["sources"],  # 被引用的来源, rank 与答案中的 [编号] 一一对应
        "intent": result["intent"],  # 意图元数据(含意图级 fallback)
        "retrievalTotal": result["retrievalTotal"],  # 召回条数(未命中为 0)
        "fallback": result["fallback"],  # 生成降级标记: 模型不可用时为 true
        "fallbackReason": result["fallbackReason"],  # 生成降级原因, 最多 200 字
        "elapsedMs": int((time.perf_counter() - start) * 1000),  # 覆盖为改写 + 问答的总耗时
        "contextApplied": rewrite["contextApplied"],  # 是否真的发生改写
        "rewrittenQuestion": rewrite["searchQuestion"] if rewrite["contextApplied"] else "",  # 未改写给空串
        "contextFallback": rewrite["contextFallback"],  # 改写模型不可用并已降级
        "contextReason": str(rewrite["contextReason"] or "").strip()[:_MAX_CONTEXT_REASON_CHARS],  # 改写说明或降级原因
    }
