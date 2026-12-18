"""
追问改写服务(多轮上下文补全)

职责:
- rewrite_question: 结合最近几轮对话, 把客户本轮追问中的指代(它/这个/那个)与省略(多久到账?)
  补全成一个独立、可检索的问题, 供步骤四 qa_context_service 编排调用
- 返回 {searchQuestion, changed, reason}: searchQuestion 是最终用于意图识别、检索与生成的文本,
  changed 表示是否真的发生改写, reason 是模型给出的改写说明(供步骤四 contextReason 复用)

设计要点:
1. 历史裁剪比步骤一(context_service.normalize_history)更紧: 只取最近 8 条、单条 300 字、总量 2000 字。
   改写只看近几轮语境, 而意图识别与答案链路仍使用步骤一清洗后的完整历史; 两边上限不同,
   是各自按用途取舍的结果, 不共用一份裁剪规则
2. 改写只做"补全"不做"重写": 模型返回的 question 必须 changed=true 且与原问题不同才算改写成功,
   否则一律回落原问题, 防止模型把客户的诉求改走样
3. 提示词走 JSON 模式: 规则内出现 json 字样并给出目标示例, 输出 {question, changed, reason};
   reason 只作说明, 归一化时截断 200 字, 与步骤四 contextReason 的上限一致
4. 本文件不判断"要不要改写": 空历史、寒暄、need_rewrite=false 的短路集中在步骤三的编排层完成,
   这样"单轮问答零额外耗时"的策略只写一处, 本文件也能独立验证

边界:
- 只组装提示词与调用模型: 不查库、不写库、不记日志
- 模型调用失败(未配置 Key/超时/空内容/非法 JSON/上游报错)统一抛 ApiError, 由步骤三降级为
  用原问题继续问答; 降级决策不放在本文件, 避免同类逻辑散落在多个服务里
- 不做澄清追问(属于 8.5 多 Agent 编排职责), 这里只补全指代与省略
"""
from services.llm_service import chat_json  # 项目内: 对话模型客户端(JSON 模式, 失败抛 ApiError)

# ---------- 历史裁剪常量 ----------

# 历史消息保留条数: 只留最近 8 条(约 4 轮问答)
# 取值依据: 改写发生在每轮问答之前, 是问答链路上新增的一次模型调用, 输入越紧凑越好;
# 指代与省略的补全只需要最近几轮语境, 更早的话题对当前追问没有参考价值
_HISTORY_MAX_ITEMS = 8

# 单条历史内容最大字符数: 超长截断而非整条丢弃
# 取值依据: 历史在这里只作语境, 不需要完整还原 AI 回答的长篇内容;
# 300 字足以判断"上一轮在聊退款还是物流", 同时避免一条超长回答挤掉其它轮次
_HISTORY_MAX_CHARS = 300

# 历史总量预算(字符): 超出后从最早的消息开始丢弃
# 取值依据: 8 条 x 300 字 = 2400 字, 极端情况(每条都很长)会超出预算;
# 越近的对话对补全指代越关键, 因此从最新往回累加, 最近一条必须保留
_HISTORY_MAX_TOTAL_CHARS = 2000

# 问题长度上限(字符): 原问题与改写结果共用
# 取值依据: 与 qa_service / routers/chat.py 的问题上限 500 字一致;
# 改写结果也要截断, 防止模型返回超长文本撑大后续意图与答案提示词
_MAX_QUESTION_CHARS = 500

# 改写说明截断上限(字符): 硬兜底
# 取值依据: 提示词已要求 reason 100 字以内, 这里放宽到 200 字再截断,
# 与步骤四 contextReason 的上限完全一致, 响应体不会被超长说明撑大
_MAX_REASON_CHARS = 200

# 允许的历史角色: 只保留用户与助手发言
# 取值依据: 与 context_service 的白名单保持一致; system 等角色由服务端拼接,
# 前端历史里出现即视为脏数据, 放行会让外部输入有机会改写系统提示词
_ALLOWED_ROLES = ("user", "assistant")

# ---------- 系统提示词 ----------
# 客服对话理解助手(每次请求固定不变, 放模块级常量避免重复拼接)
# 设计要点:
# - 必须出现 "json" 字样并给出目标 JSON 示例: 这是对话模型 JSON 模式的硬性要求, 缺少时模型可能
#   照常输出普通文本, 导致 chat_json 解析失败并白白走一次重试
# - "只补全指代与省略" + "不得改变原意": 改写结果会直接用于检索与生成, 改走样等于答非所问
# - 明确禁止引入历史中不存在的金额/时效/订单号: 这几类是电商售后场景中最容易被模型顺手编造的细节
# - "可独立理解时 changed=false 并原样返回": 由模型先给出判断, 归一化再用"文本是否变化"二次校验,
#   两道关都过才认可改写, 宁可退回原问题也不接受语义漂移
# - 固定句式的"输出 json 示例"同时充当少样本示例, 比只写规则更能稳定输出结构
_SYSTEM_PROMPT = """你是一名客服对话理解助手, 需要结合最近的对话记录, 把客户本轮追问中的指代与省略补全成一个独立、可检索的问题。

改写规则:
1. 只补全指代(它/这个/那个)与省略的主语、宾语, 不得改变客户原意, 不得增加客户没有提出的诉求。
2. 严禁引入对话记录中不存在的信息, 例如金额、时效、订单号、日期、商品名称。
3. 本轮问题已经可以独立理解时, changed 填 false, question 原样返回客户本轮问题。
4. 改写后的问题用中文, 不超过 100 字, 不要保留"那""这个"等指代词。
5. reason 用一句不超过 100 字的中文说明改写依据。
6. 只输出 json 对象, 不要输出解释文字、代码块标记或多余字段。

输出 json 示例:
{"question": "退款多久能到账?", "changed": true, "reason": "结合上一轮的退款问题, 补全了省略的退款主题"}
"""


def rewrite_question(history: list[dict] | None, question: str) -> dict:
    """结合最近对话把追问改写为独立可检索的问题(不查库、不写库)

    参数:
    - history: 清洗后的历史消息(normalize_history 的返回值), 允许为 None;
      本函数再按改写场景收紧到最近 8 条 / 单条 300 字 / 总量 2000 字
    - question: 客户本轮问题; 空问题由问答服务报错, 这里只做防御性原样返回

    返回: {searchQuestion, changed, reason}
    - searchQuestion: 最终用于意图识别、检索与生成的问题; 未改写时等于原问题
    - changed: 是否真的发生改写; False 时 searchQuestion 一定等于原问题
    - reason: 模型的改写说明(最多 200 字), 未调用模型时为空, 供步骤四 contextReason 使用

    异常:
    - 模型调用失败抛 ApiError(未配置 Key/超时/空内容/非法 JSON/上游报错), 由步骤三统一降级为
      用原问题继续问答; 空内容重试与首个 { 到末尾 } 截取已由 chat_json 实现, 本函数不重复
    """
    # ---------- 1. 前置守卫: 无历史或空问题都没有改写价值 ----------
    # 步骤三的编排层已经先做了短路, 这里再判一次属于直调防御:
    # 本函数被单独调用(如临时脚本验证)时, 不会为一个注定原样返回的问题白发一次模型请求
    text = str(question or "").strip()[:_MAX_QUESTION_CHARS]  # 去空白 + 截断, 与其他服务口径一致
    if not history or not text:
        return {"searchQuestion": text, "changed": False, "reason": ""}

    # ---------- 2. 历史裁剪(一): 角色/内容过滤 + 单条截断 ----------
    # 先过滤后裁条数, 与 context_service 的顺序一致: 先裁条数再过滤的话,
    # 尾部一旦有脏数据, 实际可用的历史就会少于 8 条
    items: list[dict] = []  # 参与改写的有效历史(保持原始先后顺序)
    for item in history:  # history 已由调用方保证非空列表
        if not isinstance(item, dict):  # 防御: 非字典元素(如纯字符串)直接跳过
            continue
        # 角色归一后再比对白名单: 兼容 "USER"/"Assistant" 这类大小写变体
        role = str(item.get("role") or "").strip().lower()
        if role not in _ALLOWED_ROLES:  # 白名单外的角色(system/tool 等)丢弃
            continue
        content = str(item.get("content") or "").strip()[:_HISTORY_MAX_CHARS]  # 单条截断 300 字
        if not content:  # 空内容不保留: 空轮次会让模型误以为上一轮没有回答
            continue
        items.append({"role": role, "content": content})  # 只留 role/content, 丢弃多余字段

    # ---------- 3. 历史裁剪(二): 只留最近 8 条 ----------
    recent = items[-_HISTORY_MAX_ITEMS:]  # 保持时间顺序: 最早的在前, 最新的在后

    # ---------- 4. 历史裁剪(三): 总量预算, 超出从最早丢弃 ----------
    # 从最新往回累加: 越近的对话对补全指代越关键, 预算不够时先丢最早的;
    # "kept 非空才比较预算" 保证最近一条无论多长都会被保留, 改写不会失去当前语境
    kept: list[dict] = []  # 预算内保留的历史(倒序收集)
    used = 0  # 已占用的字符数, 与 len(content) 对齐累加
    for item in reversed(recent):  # 从最新一条开始往回走
        if kept and used + len(item["content"]) > _HISTORY_MAX_TOTAL_CHARS:
            break  # 超出预算: 当前这条及其更早的消息全部丢弃
        kept.append(item)
        used += len(item["content"])
    history_messages = kept[::-1]  # 翻转回正常时间顺序, 供消息列表直接使用

    # ---------- 5. 消息组装: system + 历史对话 + 本轮问题 ----------
    # 历史按原角色逐条放入, 不拼成一段文本: 模型能直接区分"客户说过什么"和"客服答过什么",
    # 判断指代指向时比读一段转述更准确(意图识别也采用同样的放法)
    messages = [{"role": "system", "content": _SYSTEM_PROMPT}]  # 系统消息: 改写规则 + 固定输出格式
    messages.extend(history_messages)  # 历史对话紧跟 system, 保持时间顺序
    # 本轮问题单独作为最后一条 user 消息: 【】标题与提示词里的"客户本轮问题"用词保持一致
    messages.append({"role": "user", "content": f"【客户本轮问题】\n{text}"})

    # ---------- 6. 调对话模型: 失败直接抛 ApiError, 由步骤三降级 ----------
    # chat_json 已处理: JSON 模式、空内容重试一次、首个 { 到末尾 } 截取、错误码中文翻译
    # 这里不捕获异常: 未配置 Key/超时/上游报错都按"模型不可用"交给调用方统一降级
    result = chat_json(messages)

    # ---------- 7. 归一化(一): 改写文本 ----------
    # 去空白并截断 500 字; 缺字段/None 归一为空串, 后续按"未改写"处理
    rewritten = str(result.get("question") or "").strip()[:_MAX_QUESTION_CHARS]

    # ---------- 8. 归一化(二): 是否改写成功 ----------
    # 三个条件缺一不可: 模型自称 changed、改写文本非空、改写文本与原问题不同
    # 第三个条件是关键兜底: 模型照抄原问题或只改了标点时, 不视为改写,
    # 避免步骤四把 contextApplied 标成 True 却与实际检索文本一致, 干扰排查
    changed = bool(result.get("changed")) and bool(rewritten) and rewritten != text
    if not changed:  # 未改写: searchQuestion 必须回落原问题, 保证只补全不改变诉求
        rewritten = text

    # ---------- 9. 归一化(三): 改写说明 ----------
    # 提示词要求 100 字以内, 这里放宽到 200 字兜底截断; 未改写时模型可能给空串, 不做额外填充
    reason = str(result.get("reason") or "").strip()[:_MAX_REASON_CHARS]

    # ---------- 10. 返回固定结构(字段与步骤四编排约定一致) ----------
    return {
        "searchQuestion": rewritten,  # 最终用于意图识别、检索与生成的问题
        "changed": changed,  # 是否真的发生改写
        "reason": reason,  # 改写说明, 最多 200 字
    }
