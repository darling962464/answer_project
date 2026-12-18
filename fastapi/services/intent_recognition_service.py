"""
意图结构化识别服务

职责:
- 复用 intent_service.load_intents 读取意图候选清单(只读, 每请求实时生效)
- 组装系统提示词与用户消息, 调 llm_service.chat_json 输出结构化识别结果
- 对意图编码、置信度、情绪、紧急度做容错归一化

流程(单入口 recognize_intent, 逻辑内联):
1. 候选加载: 读 intent 表得到候选清单; 空表直接返回 unknown, 不发起模型请求
2. 阈值处理: threshold 缺省取 .env 的 INTENT_CONFIDENCE_THRESHOLD, 并裁剪到 0~1
3. 清单展开: 每条意图按"编码/名称/说明/示例问法/关键词"拼成一行文本
4. 消息组装: system(分类规则) + history(多轮上下文预留) + user(清单 + 客户问题)
5. 模型调用: chat_json 走 JSON 模式, 空内容重试与 { } 截取重试已在其内部完成
6. 结果归一化: 编码必须命中清单; 置信度转 float 裁剪保留两位并按阈值判 unknown;
   emotion/urgency 非法值回落; reason 截断 200 字

返回结构:
{intentCode, intentName, confidence, emotion, urgency, reason}
- intentCode=unknown 表示未识别: 模型返回清单外编码、置信度低于阈值、意图表为空
- fallback 标记(是否走了关键词降级)由步骤四在降级分支追加, 本文件不产生

边界:
- 只识别不生成答案、不写库、不记日志; 每次调用都实时读表, 阶段二增删改即时生效
- 模型调用失败(未配置 Key/超时/空内容/非法 JSON/上游报错)统一抛 ApiError,
  由步骤四统一降级为关键词规则; 本文件不做关键词兜底
"""
from sqlalchemy.orm import Session  # 第三方: 会话类型标注(由 FastAPI 依赖注入)

from core.config import settings  # 项目内: 意图置信度默认阈值
from services.intent_service import load_intents  # 项目内: 意图候选清单(只读)
from services.llm_service import chat_json  # 项目内: 对话模型客户端(JSON 模式)

# 系统提示词: 客服意图分类器(每次请求固定不变, 放模块级常量避免重复拼接)
# - 提示词必须出现 "json" 字样并给出目标 JSON 示例: 这是对话模型 JSON 模式的硬性要求,
#   缺少时模型可能照常输出普通文本, 导致 chat_json 解析失败并白白走一次重试
# - 明确"只能从清单选择": 不写死约束模型就会编造 intentCode, 归一化阶段只能判 unknown
# - 把 confidence/emotion/urgency 的取值范围写进规则: 从源头减少非法值(归一化仍会兜底)
# - 提示词要求 reason 100 字以内, 归一化按 200 字截断: 前者是引导, 后者是硬兜底
_SYSTEM_PROMPT = """你是一名客服意图分类器, 需要根据客户问题判断意图、情绪与紧急程度。

判断规则:
1. 只能从"意图清单"给出的编码中选择, 严禁编造清单外的编码或名称。
2. 无法判断或问题与所有意图都不相关时, intentCode 填 unknown, intentName 填 未知意图, confidence 给 0.1 以下的低值。
3. confidence 为 0 到 1 之间的小数, 表示判断的把握程度。
4. emotion 只能取 positive(正向)、neutral(中性)、negative(负向) 之一。
5. urgency 只能取 high(紧急)、medium(一般)、low(不急) 之一。
6. reason 用一句不超过 100 字的中文说明判断依据。
7. 只输出 json 对象, 不要输出解释文字、代码块标记或多余字段。

输出 json 示例:
{"intentCode": "refund", "intentName": "退款", "confidence": 0.92, "emotion": "negative", "urgency": "high", "reason": "客户明确要求退款, 语气急促"}
"""


def recognize_intent(
    db: Session,
    question: str,
    history: list[dict] | None = None,
    threshold: float | None = None,
) -> dict:
    """识别客户问题的意图、情绪与紧急程度(只识别, 不生成答案、不写库)

    参数:
    - question: 客户本轮问题, 由接口层保证去空白后非空
    - history: 多轮上下文, 每条只取 role/content; 本阶段传空, 后续直接复用本参数
    - threshold: 置信度阈值; 不传时取 INTENT_CONFIDENCE_THRESHOLD, 低于阈值的结果归为 unknown

    异常:
    - 模型调用失败抛 ApiError(未配置 Key/超时/空内容/非法 JSON/上游报错), 由步骤四统一降级;
      JSON 截取重试与空内容重试已由 chat_json 实现, 本函数不重复处理

    返回: {intentCode, intentName, confidence, emotion, urgency, reason}
    """
    # ---------- 1. 意图候选: 只读加载, 空清单不发请求 ----------
    intents = load_intents(db)  # 每次调用实时读 intent 表, 阶段二增删改立即生效
    if not intents:  # 清单为空时模型没有任何候选可选, 调模型只会浪费一次请求
        # 直接返回 unknown: 不阻断后续问答流程, 由问答流程澄清追问或兜底建单
        return {
            "intentCode": "unknown",  # 未识别
            "intentName": "未知意图",  # 固定展示文案
            "confidence": 0.0,  # 没有任何判断依据, 置信度为 0
            "emotion": "neutral",  # 情绪词典在步骤四, 此处默认中性
            "urgency": "medium",  # 紧急度词典同上, 默认一般
            "reason": "意图清单为空, 无法识别",  # 说明原因, 便于排查意图配置
        }

    # ---------- 2. 置信度阈值: 缺省取配置, 越界裁剪 ----------
    # 未传 threshold(接口未指定)时取 .env 的 INTENT_CONFIDENCE_THRESHOLD(默认 0.5)
    limit = settings.intent_confidence_threshold if threshold is None else float(threshold)
    # 阈值与置信度同量纲(0~1): 调用方传入 1.5 / -1 之类的越界值也能安全工作
    limit = min(max(limit, 0.0), 1.0)

    # ---------- 3. 清单展开: 每条意图一行文本 ----------
    # 把模型选择所需的信息全部摊开:
    # - 编码: 模型只能原样返回该值, 归一化时用它与候选清单比对
    # - 名称/说明: 帮模型理解意图边界(如"退款"与"售后"的区别)
    # - 示例问法/关键词: 给模型提供语义锚点, 提高相近问法的识别率
    intent_lines = []  # 意图清单的文本行
    for index, item in enumerate(intents, start=1):  # 序号从 1 开始, 方便模型按行对齐
        examples = "、".join(item["exampleQuestions"]) or "无"  # 未配置示例问法时写"无", 避免出现空字段
        keywords = "、".join(item["keywords"]) or "无"  # 未配置关键词时同样写"无"
        intent_lines.append(
            f"{index}. 编码: {item['intentCode']}, 名称: {item['intentName']}, "
            f"说明: {item['description'] or '无'}, 示例问法: {examples}, 关键词: {keywords}"
        )
    intent_text = "\n".join(intent_lines)  # 多行清单(每条意图一行), 便于模型逐行比对

    # ---------- 4. 消息组装: system + 历史对话 + 本轮消息 ----------
    # 多轮上下文: 本阶段调用方传空列表, 后续直接复用本参数, 无需改动函数签名
    # 角色白名单只放 user/assistant: system 由本函数固定, tool 等角色对话模型不接受
    # 内容为空的消息会被过滤: 空 assistant 轮次会让模型误以为上一轮没有回答
    history_messages = [
        {"role": item["role"], "content": item["content"]}  # 只保留 role/content, 丢弃前端多传的字段
        for item in (history or [])  # history 允许为 None
        if isinstance(item, dict)  # 防御: 非字典元素(如纯字符串)直接跳过
        and item.get("role") in ("user", "assistant")  # 角色白名单
        and str(item.get("content") or "").strip()  # 内容去空白后非空才保留
    ]

    messages = [{"role": "system", "content": _SYSTEM_PROMPT}]  # 系统消息: 分类规则 + 固定输出格式
    messages.extend(history_messages)  # 历史对话放在 system 之后、本轮问题之前, 保持时间顺序
    # 本轮消息: 清单在前、问题在后, 模型先看到候选范围再判断, 减少编造编码
    messages.append({"role": "user", "content": f"【意图清单】\n{intent_text}\n\n【客户问题】\n{question.strip()}"})

    # ---------- 5. 调对话模型: 失败直接抛 ApiError, 由步骤四降级 ----------
    # chat_json 已处理: JSON 模式、空内容重试一次、首个 { 到末尾 } 截取重试、错误码中文翻译
    # 这里不捕获异常: 未配置 Key/超时/上游报错都按"模型不可用"交给调用方统一降级
    result = chat_json(messages)

    # ---------- 6. 归一化 1: 意图编码必须命中候选清单 ----------
    # 用库中数据建"编码 -> 名称"映射: 名称以库为准, 不采用模型返回的 intentName
    codes = {item["intentCode"]: item["intentName"] for item in intents}
    intent_code = str(result.get("intentCode") or "").strip()  # 去空白; 缺字段/None 归一为空串
    if intent_code not in codes:  # 模型编造编码、返回空串或直接返回 unknown 都视为未识别
        intent_code = "unknown"
    intent_name = codes.get(intent_code, "未知意图")  # 命中取库中名称; unknown 用固定文案

    # ---------- 7. 归一化 2: 置信度 ----------
    # float(None) 抛 TypeError, float("高") 抛 ValueError, 两种非法输入都按 0 处理
    try:
        confidence = round(min(max(float(result.get("confidence")), 0.0), 1.0), 2)  # 裁剪 0~1, 保留两位
    except (TypeError, ValueError):  # 缺字段或非数字
        confidence = 0.0
    # 低于阈值(默认 0.5)说明模型没把握: 归为 unknown, 供问答流程澄清追问或兜底建单
    # 用严格小于判断: 置信度恰好等于阈值视为达标
    if confidence < limit:
        intent_code, intent_name = "unknown", "未知意图"

    # ---------- 8. 归一化 3: 情绪与紧急度 ----------
    # 模型偶尔输出大写(Positive)或近义词, 统一小写后只认白名单
    emotion = str(result.get("emotion") or "").strip().lower()
    if emotion not in ("positive", "neutral", "negative"):  # 非法值按中性处理, 保证下游三分类稳定
        emotion = "neutral"
    # 紧急度同理: 白名单外一律按一般处理, 避免下游按 high 误触发优先处理
    urgency = str(result.get("urgency") or "").strip().lower()
    if urgency not in ("high", "medium", "low"):
        urgency = "medium"

    # ---------- 9. 归一化 4: 判断依据 ----------
    # 提示词要求 100 字以内, 这里放宽到 200 字兜底截断: 防止模型超长输出撑大响应体
    reason = str(result.get("reason") or "").strip()[:200]

    # ---------- 10. 返回固定结构(字段与接口层约定的 JSON 键一致) ----------
    return {
        "intentCode": intent_code,  # 意图编码, unknown 表示未识别
        "intentName": intent_name,  # 意图名称, 展示用
        "confidence": confidence,  # 置信度 0~1, 保留两位小数
        "emotion": emotion,  # 情绪: positive/neutral/negative
        "urgency": urgency,  # 紧急度: high/medium/low
        "reason": reason,  # 判断依据, 最多 200 字
    }
