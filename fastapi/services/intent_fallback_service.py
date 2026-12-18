"""
意图识别关键词降级服务

职责:
- fallback_recognize: 模型不可用时的兜底识别, 纯规则打分, 不依赖任何外部服务
- recognize_with_fallback: 意图识别统一入口, 先走模型识别, 失败自动降级(步骤五接口层调用本函数)

降级触发(均为 recognize_intent 抛 ApiError 的场景):
未配置 LLM_API_KEY、请求超时、返回内容空白、返回非法 JSON、上游报错(401/402/429/500/503 等)

意图打分规则:
- 客户问题包含某意图的任一关键词或意图名称时计分: score = 命中关键词数 + 名称命中 1 分
- 取最高分意图; 并列取 intent_id 较小者(load_intents 已按 intent_id 升序, 遍历用严格大于即可保序)
- 置信度 = 命中关键词数 / 该意图关键词总数, 封顶 0.6(规则打分只作兜底, 不给高置信度)
- 关键词为空但名称命中时给 0.3; 全部未命中返回 unknown

情绪词典: 负向优先, 其次正向, 其余中性(正负同时命中按负向)
紧急度词典: 高优先, 其次低, 其余中

只读约束: 只调用 load_intents 读 intent 表, 不写库、不记日志;
降级结果 fallback=True, reason 注明"模型不可用, 已按关键词降级", 接口层仍返回 200, 不阻断后续问答。
"""
from sqlalchemy.orm import Session  # 第三方: 会话类型标注(由 FastAPI 依赖注入)

from core.exceptions import ApiError  # 项目内: 业务异常(模型不可用时由 recognize_intent 抛出)
from services.intent_recognition_service import recognize_intent  # 项目内: 步骤三的模型结构化识别入口
from services.intent_service import load_intents  # 项目内: 意图候选清单(只读)

# 情绪词典: 负向词优先于正向词(同一句话正负同时命中按负向, 避免差评被误判为好评)
_NEGATIVE_WORDS = (
    "投诉", "差评", "生气", "骗", "退钱", "太差", "垃圾", "恶心",
    "愤怒", "无语", "失望", "坑人", "敷衍", "不满", "态度差",
)
# 情绪词典: 正向词(谢谢/满意等), 未命中任何词典按中性
_POSITIVE_WORDS = ("谢谢", "满意", "感谢", "点赞", "好评", "很棒", "不错", "喜欢", "支持")
# 紧急度词典: 高(立即/马上/急等), 优先于低词典判断
_URGENT_WORDS = ("立即", "马上", "急", "催", "尽快", "今天必须", "赶紧", "加急", "快点")
# 紧急度词典: 低(不急/有空再等), 未命中高/低词典按中
_LOW_WORDS = ("不急", "有空再", "咨询一下", "随便问问", "了解一下")


def fallback_recognize(db: Session, question: str, error_msg: str = "") -> dict:
    """按关键词规则降级识别意图/情绪/紧急度(不调模型、不抛异常)

    参数:
    - question: 客户本轮问题, 由接口层保证去空白后非空
    - error_msg: 触发降级的原始错误信息, 附进 reason 便于排查(如"对话模型响应超时")

    返回: {intentCode, intentName, confidence, emotion, urgency, reason, fallback=True}
    """
    # ---------- 1. 意图打分: 关键词与意图名称命中计分 ----------
    text = (question or "").strip()  # 去首尾空白; 纯空白问题文本为空, 下文全部未命中
    lowered = text.lower()  # 统一小写: 英文关键词(如 refund)不区分大小写
    intents = load_intents(db)  # 只读加载意图清单, 已按 intent_id 升序

    best: dict | None = None  # 当前最高分命中: {score, intentCode, intentName, hits, keywords}
    for item in intents:  # intent_id 升序: 严格大于比较即可保证并列取较小者
        keywords = item["keywords"]  # 该意图的关键词列表(可能为空)
        hits = [word for word in keywords if word and word.lower() in lowered]  # 命中的关键词
        name_hit = bool(item["intentName"]) and item["intentName"].lower() in lowered  # 意图名称命中计 1 分
        score = len(hits) + (1 if name_hit else 0)  # 命中关键词数 + 名称命中
        if score == 0:  # 完全未命中: 不参与比较
            continue
        if best is None or score > best["score"]:  # 严格大于: 并列时保留先出现的(intent_id 较小)
            best = {
                "score": score,
                "intentCode": item["intentCode"],
                "intentName": item["intentName"],
                "hits": hits,
                "keywords": keywords,
            }

    # ---------- 2. 值组装: 命中意图或 unknown ----------
    if best is None:  # 全部未命中: 返回 unknown, 不阻断后续问答
        intent_code, intent_name, confidence = "unknown", "未知意图", 0.0
    else:
        intent_code, intent_name = best["intentCode"], best["intentName"]
        if best["keywords"]:  # 置信度 = 命中关键词数 / 关键词总数, 封顶 0.6
            # 封顶原因: 规则只按字面命中, 无法理解语义, 给高置信度会误导下游"已解决"的判断
            confidence = round(min(len(best["hits"]) / len(best["keywords"]), 0.6), 2)
        else:  # 未配置关键词、仅名称命中: 依据单薄, 固定给低置信度
            confidence = 0.3

    # ---------- 3. 情绪: 负向优先, 其次正向, 其余中性 ----------
    # 正负同时命中按负向: "服务太差, 谢谢回复"这类客诉场景判负向更稳妥
    if any(word in text for word in _NEGATIVE_WORDS):
        emotion = "negative"
    elif any(word in text for word in _POSITIVE_WORDS):
        emotion = "positive"
    else:
        emotion = "neutral"

    # ---------- 4. 紧急度: 高优先, 其次低, 其余中 ----------
    # 冲突处理: 低词"不急"包含高词"急", 高命中词若只是低词的一部分(如"急"在"不急"内),
    # 说明它是"不急"的片段而非催办, 不计为高; "马上处理但不急"这类真高词命中仍按高处理
    low_words = [word for word in _LOW_WORDS if word in text]  # 文本中出现的低词典词
    urgent_hit = any(
        not any(word in low for low in low_words) for word in _URGENT_WORDS if word in text
    )  # 至少有一个高词不被低词包含才算真的催办
    if urgent_hit:  # 高优先于低: 避免漏掉催办
        urgency = "high"
    elif low_words:  # 仅低词典命中
        urgency = "low"
    else:
        urgency = "medium"

    # ---------- 5. 降级说明: 固定文案 + 原始错误(截断 200 字) ----------
    reason = "模型不可用, 已按关键词降级"
    if error_msg:  # 附原始错误便于排查(如认证失败/超时/非法 JSON)
        reason = f"{reason}({error_msg})"
    reason = reason[:200]  # 与 recognize_intent 的截断长度保持一致, 防止撑大响应体

    return {
        "intentCode": intent_code,  # 意图编码, unknown 表示规则也未命中
        "intentName": intent_name,  # 意图名称, 展示用
        "confidence": confidence,  # 置信度 0~1, 规则打分封顶 0.6
        "emotion": emotion,  # 情绪: positive/neutral/negative
        "urgency": urgency,  # 紧急度: high/medium/low
        "reason": reason,  # 降级说明, 最多 200 字
        "fallback": True,  # 降级标记: 接口层据此提示"已按关键词降级"
    }


def recognize_with_fallback(
    db: Session,
    question: str,
    history: list[dict] | None = None,
    threshold: float | None = None,
) -> dict:
    """意图识别统一入口(模型优先, 失败自动关键词降级; 步骤五接口层调用本函数)

    参数与 recognize_intent 完全一致:
    - question: 客户本轮问题
    - history: 多轮上下文, 本阶段传空, 后续直接复用
    - threshold: 置信度阈值, 不传取 .env 的 INTENT_CONFIDENCE_THRESHOLD

    返回: {intentCode, intentName, confidence, emotion, urgency, reason, fallback}
    - fallback=False: 模型识别成功(含意图清单为空时 recognize_intent 的提前返回, 属配置问题)
    - fallback=True: 模型不可用, 结果为关键词规则降级

    异常: 不向上抛 ApiError; 接口层仍返回 200, 降级只体现在 fallback 与 reason 字段。
    """
    try:
        result = recognize_intent(db, question, history, threshold)  # 步骤三: 模型结构化识别
    except ApiError as exc:  # 未配置 Key/超时/空内容/非法 JSON/上游报错: 统一降级
        return fallback_recognize(db, question, exc.msg)
    result["fallback"] = False  # 正常路径补标记, 与降级返回结构对齐
    return result
