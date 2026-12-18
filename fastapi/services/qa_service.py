"""
知识库问答服务(骨架与问题理解)

职责:
- 单入口 answer_question, 按"问题校验 -> 意图理解 -> 知识召回 -> 上下文组装 -> 答案生成 -> 来源归一化"编排
- 意图理解复用 recognize_with_fallback(模型识别 + 关键词降级), 结果既作响应元数据
  也作后续提示词的辅助上下文; 意图为 unknown 不阻断回答
- 知识召回复用 retrieve(向量化 + 余弦相似度 + FAQ 聚合 + 阈值过滤), 本文件不另写检索逻辑
- 召回为空时短路返回未命中话术, 不调用生成模型, 从源头避免无依据编造

本步骤的实现边界(供后续步骤接管):
- 步骤二(RAG 上下文组装与提示词)将替换"接口命中路径"里的临时抽取式答案
- 步骤三(答案生成、来源归一化与生成降级)将接入 llm_service.chat_json,
  并按模型返回的 usedSourceNumbers 过滤 sources, 本步骤先用全部召回作为来源
- 边界: 只读 MySQL, 不写库、不记日志; 检索日志与消息落库由阶段四 Java 编排负责
"""
import time  # 标准库: 耗时统计(elapsedMs)

from sqlalchemy.orm import Session  # 第三方: 数据库会话类型标注(由 FastAPI 依赖注入)

from core.exceptions import ApiError  # 项目内: 业务异常(问题为空)
from services.intent_fallback_service import recognize_with_fallback  # 项目内: 意图识别统一入口(含关键词降级)
from services.retrieval_service import retrieve  # 项目内: 知识召回与相似度打分

_MAX_QUESTION_CHARS = 500  # 问题长度上限: 超长截断, 防止撑大提示词与响应体
_MAX_ANSWER_CHARS = 2000  # 答案长度上限: 与步骤三的 answer 归一化保持一致
_NO_HIT_ANSWER = "抱歉, 暂未找到与该问题相关的知识。"  # 未命中固定话术, 供建单入口承接


def answer_question(
    db: Session,
    question: str,
    history: list[dict] | None = None,
    top_k: int | None = None,
    score_threshold: float | None = None,
) -> dict:
    """理解问题并基于知识库作答(只读, 不写库、不记日志)

    参数:
    - question: 客户本轮问题, 纯空白抛 ApiError, 超长截断到 500 字
    - history: 多轮上下文, 本步骤只透传给意图识别; 后续在答案提示词中扩展
    - top_k / score_threshold: 不传时由 retrieve 取 .env 的 RETRIEVAL_TOP_K / RETRIEVAL_SCORE_THRESHOLD

    返回: {answer, hit, sources, intent, retrievalTotal, fallback, fallbackReason, elapsedMs}
    - hit=false: 知识未命中, answer 为固定话术, sources 为空, 交建单入口兜底
    - fallback: 生成降级标记, 本步骤尚无生成调用, 固定为 False
    - intent: recognize_with_fallback 的完整结果(含意图级 fallback 标记)
    """
    # ---------- 1. 问题校验: 去空白判空 + 超长截断 ----------
    text = (question or "").strip()  # 纯空白视为未输入
    if not text:  # 空问题无法识别与检索, 给出明确提示
        raise ApiError("问答问题不能为空")
    text = text[:_MAX_QUESTION_CHARS]  # 截断而非报错: 长文本仍可正常问答

    # ---------- 2. 计时起点: 覆盖意图识别 + 知识召回全流程 ----------
    start = time.perf_counter()

    # ---------- 3. 问题理解: 复用意图识别统一入口, 失败自动关键词降级 ----------
    # 返回 {intentCode, intentName, confidence, emotion, urgency, reason, fallback}
    # 意图为 unknown 不阻断回答: 部分无明确意图的问题仍可能命中知识
    intent = recognize_with_fallback(db, text, history)

    # ---------- 4. 知识召回: 复用检索服务, topK 与阈值裁剪由 retrieve 负责 ----------
    # 内部会先保证索引就绪(缺集合/语料指纹变化时自动重建), 本文件不重复该逻辑
    hits = retrieve(db, text, top_k, score_threshold)

    # ---------- 5. 未命中短路: 不调生成模型, 避免无依据编造 ----------
    if not hits:  # 知识库为空 / 全部低于阈值
        return {
            "answer": _NO_HIT_ANSWER,  # 固定话术
            "hit": False,  # 未命中标记, 供前端展示兜底话术与建单入口
            "sources": [],  # 无来源
            "intent": intent,  # 意图元数据照常返回, 便于前端展示与统计
            "retrievalTotal": 0,  # 召回条数
            "fallback": False,  # 未调用生成模型, 不属于生成降级
            "fallbackReason": "",  # 无降级原因
            "elapsedMs": int((time.perf_counter() - start) * 1000),  # 意图识别 + 召回总耗时
        }

    # ---------- 6. 来源归一化: 按相似度降序编号, rank 从 1 开始 ----------
    # 字段与检索接口一致, 编号即步骤三中模型 [编号] 引用与来源列表的对应关系
    sources = [{"rank": rank, **item} for rank, item in enumerate(hits, start=1)]

    # ---------- 7. 答案组装(本步骤临时实现, 步骤二/三接管) ----------
    # 临时策略: 以最高分命中原文作答(FAQ 取标准答案, 文档块取块内容)
    # 步骤二替换为 RAG 提示词组装, 步骤三替换为 chat_json 生成 + 生成降级
    top = hits[0]  # 最高分命中(retrieve 已按相似度降序)
    answer = str(top.get("answer") or top.get("content") or "").strip()[:_MAX_ANSWER_CHARS]

    # ---------- 8. 返回固定结构(字段与步骤四接口契约一致) ----------
    return {
        "answer": answer,  # 命中原文作答(临时)
        "hit": True,  # 命中标记
        "sources": sources,  # 全部召回, 带 rank
        "intent": intent,  # 意图元数据(含 fallback)
        "retrievalTotal": len(hits),  # 召回条数
        "fallback": False,  # 尚无生成调用, 非生成降级
        "fallbackReason": "",  # 无降级原因
        "elapsedMs": int((time.perf_counter() - start) * 1000),  # 意图识别 + 召回总耗时
    }
