"""
知识库问答答案生成服务

职责:
- answer_with_llm: 问答最终入口, 在 qa_service.answer_question 的编排结果之上完成
  "提示词组装 -> 模型生成 -> 来源归一化 -> 答案归一化 -> 生成降级"
- 未命中(召回为空)直接沿用 answer_question 的短路结果, 不发起生成调用

与相邻服务的分工:
- qa_service: 问题校验 / 意图识别 / 知识召回 / 未命中短路, 命中路径的临时抽取式答案由本函数覆盖
- rag_prompt_service: 只负责"提示词长什么样"(编号参考资料 + 双预算 + 系统规则), 本函数直接复用其产出
- llm_service: 只负责一次 JSON 模式的对话调用, 失败统一抛 ApiError, 降级决策在本文件

设计要点:
1. 编号同源: answer_question 返回的 sources 就是从 1 升序的全量召回, 与提示词里的 [编号] 一一对应,
   模型回答中的引用编号可按下标直接回查来源, 无需再做文本匹配
2. rank 保留原编号: 模型只引用部分资料时, sources 只保留被引用的编号(如 [2][4]),
   不回炉重排成 1、2, 保证与答案中的 [编号] 一一对应
3. usedSourceNumbers 为空时回落 top1: 模型偶尔会忘记填引用编号, 但答案一定基于资料,
   至少保留最高分命中作为出处
4. hit 双条件: 模型 hit 为真且答案非空才算命中; 否则统一未命中话术并清空来源,
   交建单入口兜底, 从数据上保证"展示的回答必有出处"
5. 生成降级: 模型不可用时用 top1 命中原文作答(抽取式), fallback=True 并记录原因,
   接口仍返回 200, 与意图识别的降级思路一致

边界:
- 只读 MySQL, 不写库、不记日志; 检索日志、命中次数、消息落库由阶段四 Java 编排负责
- 降级不重新检索、不二次调用模型; 来源只来自本次召回列表, 不采用模型自行编造的出处
- qa_service 未改动: 本文件通过包装 answer_question 接入, 保持原有代码稳定
"""
import time  # 标准库: 全流程耗时统计(elapsedMs)

from sqlalchemy.orm import Session  # 第三方: 数据库会话类型标注(由 FastAPI 依赖注入)

from core.exceptions import ApiError  # 项目内: 业务异常(生成失败时捕获并降级)
from services.llm_service import chat_json  # 项目内: 对话模型客户端(JSON 模式)
from services.qa_service import answer_question  # 项目内: 问答编排(问题校验/意图/召回/未命中短路)
from services.rag_prompt_service import build_answer_messages  # 项目内: RAG 提示词组装(参考资料编号)

# 问题长度上限: 与 qa_service 的截断保持一致, 保证拼提示词的文本与内部处理完全相同
_MAX_QUESTION_CHARS = 500
# 答案长度上限: 提示词要求 300 字以内, 这里放宽到 2000 字兜底截断, 防止模型超长输出撑大响应体
_MAX_ANSWER_CHARS = 2000
# 来源条数上限: 与默认 RETRIEVAL_TOP_K=5 一致; 模型错误填写更多编号时只保留 5 条
_MAX_SOURCE_COUNT = 5
# 降级原因截断长度: 与意图识别 reason 的 200 字保持一致, 防止异常堆栈撑大响应体
_MAX_FALLBACK_REASON_CHARS = 200
# 未命中固定话术: 与 qa_service 的未命中话术保持一致, 前端据此展示兜底话术与建单入口
_NO_HIT_ANSWER = "抱歉, 暂未找到与该问题相关的知识。"


def answer_with_llm(
    db: Session,
    question: str,
    history: list[dict] | None = None,
    top_k: int | None = None,
    score_threshold: float | None = None,
) -> dict:
    """知识库问答最终入口: 意图 + 召回 + 模型生成 + 来源归一化 + 生成降级(只读, 不写库)

    参数与 answer_question 完全一致:
    - question: 客户本轮问题, 空问题由 answer_question 抛 ApiError
    - history: 多轮上下文, 本阶段只透传给意图识别; 后续在答案提示词中扩展
    - top_k / score_threshold: 不传时由 retrieve 取 .env 的 RETRIEVAL_TOP_K / RETRIEVAL_SCORE_THRESHOLD

    返回: {answer, hit, sources, intent, retrievalTotal, fallback, fallbackReason, elapsedMs}
    - hit=false: 召回为空或模型判定资料不足, answer 为未命中话术, sources 为空, 交建单入口兜底
    - fallback=true: 生成模型不可用, 用 top1 命中原文作答, fallbackReason 记录原因
    """
    # ---------- 1. 计时起点: 覆盖意图识别 + 知识召回 + 答案生成全流程 ----------
    start = time.perf_counter()

    # ---------- 2. 复用编排: 意图识别 + 知识召回 + 未命中短路(命中路径的临时答案下面覆盖) ----------
    # 空问题在 answer_question 内部抛 ApiError, 本函数不重复校验, 异常直接透传给全局异常处理器
    base = answer_question(db, question, history, top_k, score_threshold)

    # ---------- 3. 未命中短路: 沿用 qa_service 的结果, 不发起生成调用 ----------
    # 召回为空时 base 已是最终结果: answer 为未命中话术、sources 为空、retrievalTotal=0,
    # 只把耗时更新为含包装层的总耗时(意图识别 + 召回), 其余字段原样返回
    if not base["hit"]:
        base["elapsedMs"] = int((time.perf_counter() - start) * 1000)
        return base

    # ---------- 4. 问题文本规范化: 与 qa_service 内部处理一致, 供提示词拼装 ----------
    # 此处保证非空: 空问题在上一步已由 answer_question 抛 ApiError
    text = str(question or "").strip()[:_MAX_QUESTION_CHARS]

    # ---------- 5. 模型生成: 编号参考资料提示词 -> JSON 模式 -> {answer, usedSourceNumbers, hit} ----------
    # base["sources"] 即从 1 升序的全量召回, 其 rank 与提示词编号同源, 多一个 rank 字段对提示词无影响
    # chat_json 已处理: 空内容重试一次、首个 { 到末尾 } 截取、错误码中文翻译; 失败统一抛 ApiError
    try:
        result = chat_json(build_answer_messages(text, base["intent"], base["sources"]))
    except ApiError as exc:
        # ---------- 6. 生成降级: 模型不可用时用 top1 命中原文作答 ----------
        # 触发场景均为 chat_json 抛 ApiError: 未配置 Key、超时、空内容、非法 JSON、上游报错
        # 降级不重新检索、不二次调用模型, 抽取式作答保证"有命中就一定有答案"
        top = base["sources"][0]  # 最高分命中(已按相似度降序), rank 恒为 1
        # FAQ 取标准答案, 文档块取块内容; strip 后截断, 与正常路径的答案上限一致
        raw_answer = str(top.get("answer") or top.get("content") or "").strip()[:_MAX_ANSWER_CHARS]
        # 原文为空(极端情况)时按未命中处理: 没有可展示的答案, 交建单入口兜底
        return {
            "answer": raw_answer or _NO_HIT_ANSWER,  # 有原文用原文, 否则未命中话术
            "hit": bool(raw_answer),  # 有原文视为命中(抽取式)
            "sources": [top] if raw_answer else [],  # 来源只保留答案出处 top1, 与答案一一对应
            "intent": base["intent"],  # 意图元数据照常返回(含意图级 fallback)
            "retrievalTotal": base["retrievalTotal"],  # 召回条数不变
            "fallback": True,  # 生成降级标记, 与意图降级字段语义对齐
            "fallbackReason": str(exc.msg)[:_MAX_FALLBACK_REASON_CHARS],  # 原始错误(中文), 截断 200 字
            "elapsedMs": int((time.perf_counter() - start) * 1000),  # 含失败调用的总耗时
        }

    # ---------- 7. 来源编号归一化: 过滤非数字、去重升序、越界丢弃、最多 5 条 ----------
    raw_numbers = result.get("usedSourceNumbers")  # 模型填写的引用编号, 可能是数组/单值/缺失
    if not isinstance(raw_numbers, (list, tuple)):  # 单值(如 2)或 None 统一包成列表
        raw_numbers = [raw_numbers] if raw_numbers is not None else []
    numbers: list[int] = []  # 合法编号(过滤 + 去重后)
    total = len(base["sources"])  # 本次召回条数, 也是合法编号上界
    for value in raw_numbers:
        # 只接受 int 且排除 bool: bool 是 int 的子类(True 等于 1), 模型不会用布尔值表达编号;
        # 编号必须在 1..total 内(越界编号说明模型编造了不存在的资料), 重复编号只保留一次
        if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= total and value not in numbers:
            numbers.append(value)
    numbers = sorted(numbers)[:_MAX_SOURCE_COUNT]  # 升序排列并限制条数
    if not numbers:  # 模型忘记填引用编号: 回落 top1, 保证答案至少有出处可查
        numbers = [1]
    # 按编号从召回列表取来源: rank 保留原编号(不回炉重排), 与答案中的 [编号] 一一对应;
    # base["sources"] 中每条已自带 rank 且等于下标+1, 直接取用即可
    sources: list[dict] = [base["sources"][number - 1] for number in numbers]

    # ---------- 8. 答案归一化: 去空白截断, hit = 模型 hit 为真 且 答案非空 ----------
    answer = str(result.get("answer") or "").strip()[:_MAX_ANSWER_CHARS]  # 答案去空白并截断
    hit = bool(result.get("hit")) and bool(answer)  # 双条件: 缺一都按未命中, 防止空回答显示出处
    if not hit:  # 模型判定资料不足: 统一未命中话术并清空来源, 交建单入口兜底
        answer, sources = _NO_HIT_ANSWER, []

    # ---------- 9. 返回固定结构(字段与步骤四接口契约一致) ----------
    return {
        "answer": answer,  # 模型生成答案或未命中话术
        "hit": hit,  # 是否命中: 模型命中且答案非空
        "sources": sources,  # 被引用的来源, rank 保留原编号
        "intent": base["intent"],  # 意图元数据(含意图级 fallback)
        "retrievalTotal": base["retrievalTotal"],  # 召回条数
        "fallback": False,  # 正常生成, 不属于降级
        "fallbackReason": "",  # 无降级原因
        "elapsedMs": int((time.perf_counter() - start) * 1000),  # 全流程总耗时
    }
