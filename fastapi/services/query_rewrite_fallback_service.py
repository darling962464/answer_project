"""
追问改写降级与触发短路服务

职责:
- rewrite_with_fallback: 追问改写统一入口, 先按规则判断"要不要改写", 需要时调用模型改写,
  模型不可用时降级为原问题继续问答
- 返回 {searchQuestion, contextApplied, contextFallback, contextReason}: searchQuestion 是最终用于
  意图识别、检索与生成的文本, 三个 context* 字段直接并入问答响应, 供前端提示与排查使用

设计要点:
1. 短路放在最前: 无历史、寒暄确认、独立问题都不调用改写模型, 单轮问答零额外耗时,
   行为与未接入多轮上下文时完全一致
2. 判定规则复用 context_service.need_rewrite, 改写复用 query_rewrite_service.rewrite_question:
   本文件只做"进不进改写、失败怎么办"的流程决策, 不重复实现清洗、判定与提示词组装
3. 降级用原问题继续问答: 改写只是让检索更准的增强手段, 模型不可用时退回原问题仍能检索作答;
   原始错误截断后放进 contextReason, 与意图识别、答案生成的降级思路保持一致
4. 空问题不在此报错: 判定函数对空文本返回 False, 交由问答服务按既有规则提示,
   保证空问题行为与未接入多轮上下文时一致

边界:
- 只做流程决策: 不查库、不写库、不记日志
- 只捕获 ApiError(未配置 Key/超时/空内容/非法 JSON/上游报错), 编程性异常照常抛出, 不掩盖真实缺陷
- 不做澄清追问, 也不把历史拼进答案提示词, 这里只负责补全指代与省略
"""
from core.exceptions import ApiError  # 项目内: 业务异常(模型不可用时降级)
from services.context_service import need_rewrite  # 项目内: 追问判定(纯规则, 不调模型)
from services.query_rewrite_service import rewrite_question  # 项目内: 结合历史改写追问(调模型)

# 问题长度上限(字符): 与改写服务、问答服务的问题上限一致
# 取值依据: 短路返回与降级返回的 searchQuestion 会直接用于后续检索与生成, 口径必须与改写服务相同;
# 这里先统一截断, 保证未改写路径与改写路径看到的是同一段文本
_MAX_QUESTION_CHARS = 500

# 降级原因截断长度(字符): 与改写说明、答案生成降级的上限一致
# 取值依据: 原始错误可能带长提示, 截断到 200 字既能说明原因, 又不会撑大响应体
_MAX_REASON_CHARS = 200


def rewrite_with_fallback(history: list[dict] | None, question: str) -> dict:
    """追问改写统一入口: 规则短路优先, 需要时调模型, 失败用原问题降级(不查库、不写库)

    参数:
    - history: 已清洗的历史消息(normalize_history 的返回值), 允许为 None
    - question: 客户本轮问题; 空问题不在此报错, 交问答服务按既有规则提示

    返回: {searchQuestion, contextApplied, contextFallback, contextReason}
    - searchQuestion: 最终用于意图识别、检索与生成的文本; 未改写或降级时等于原问题
    - contextApplied: 是否真的发生改写
    - contextFallback: 改写模型是否不可用并已降级
    - contextReason: 改写说明或降级原因, 最多 200 字

    异常: 不向上抛 ApiError; 编程性异常照常抛出
    """
    # ---------- 1. 文本归一: 去空白 + 截断, 与改写服务的处理口径一致 ----------
    # 短路返回与降级返回都使用这段文本, 保证"用原问题继续问答"时与其他服务看到的是同一段文本
    text = str(question or "").strip()[:_MAX_QUESTION_CHARS]

    # ---------- 2. 触发短路: 不需要改写时不调用模型, 零额外耗时 ----------
    # 覆盖: 无历史(首轮)、纯寒暄/确认、无指代且不超过 15 字的独立问题;
    # 判定为纯规则, 因此单轮问答与未接入多轮上下文时的行为完全一致
    if not need_rewrite(history, text):
        return {
            "searchQuestion": text,  # 未改写: 原问题直接进入后续问答
            "contextApplied": False,  # 未发生改写
            "contextFallback": False,  # 未调用模型, 不属于降级
            "contextReason": "",  # 无说明
        }

    # ---------- 3. 改写调用: 复用模型改写, 失败统一走降级 ----------
    try:
        result = rewrite_question(history, text)  # 结合最近几轮对话补全指代与省略
    except ApiError as exc:
        # ---------- 4. 降级: 模型不可用时用原问题继续问答, 不阻断主链路 ----------
        # 触发场景: 未配置 Key、超时、返回空内容、非法 JSON、上游报错;
        # 改写只是增强手段, 退回原问题仍能检索作答, 因此不抛异常、不二次调用模型
        return {
            "searchQuestion": text,  # 降级: 原问题继续问答
            "contextApplied": False,  # 未改写成功
            "contextFallback": True,  # 降级标记, 供响应体提示改写不可用
            "contextReason": str(exc.msg)[:_MAX_REASON_CHARS],  # 原始错误(中文), 截断 200 字
        }

    # ---------- 5. 正常返回: 改写结果与标记原样透出 ----------
    # changed 为 False 时 searchQuestion 已被改写服务回落为原问题, 这里无需再判一次
    return {
        "searchQuestion": result["searchQuestion"],  # 改写后的检索文本, 未改写时等于原问题
        "contextApplied": result["changed"],  # 是否真的发生改写
        "contextFallback": False,  # 模型正常返回, 不属于降级
        "contextReason": result["reason"],  # 改写说明, 最多 200 字
    }
