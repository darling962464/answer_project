"""
RAG 流式答案提示词组装服务

职责:
- build_stream_messages: 把检索召回的知识整理成带编号的"参考资料", 与纯文本系统提示词一起组成答案消息,
  供步骤三的流式编排直接交给 chat_stream 逐段生成; 本文件只组装文本, 不调模型、不查库、不写库
- 参考资料组装规则与 rag_prompt_service.build_answer_messages 保持一致(编号方式/双预算/行格式/三段式),
  为保证同步链路稳定, 本文件独立实现, 不复用、不改动 rag_prompt_service
- 编号: 命中已按相似度降序, 从 1 开始逐条编号; 编号与召回列表下标一一对应,
  模型回答里的 [编号] 可按下标直接回查来源, 无需再做文本匹配
- 双预算:
  1) 单条资料(FAQ 标准答案 / 文档块内容)截断到 800 字, 与 rag_prompt_service._MAX_SOURCE_CHARS 同源
  2) 参考资料总量超过 6000 字时停止追加, 与 rag_prompt_service._MAX_CONTEXT_CHARS 同源
- 兜底边界: 至少保留相似度最高的一条, 保证"有命中就一定有参考资料"

与同步链路的差异(流式的关键):
- 系统提示词为纯文本版: 不要求 JSON、不出现 usedSourceNumbers, 模型直接输出回答正文,
  增量文本才能原样展示; 未命中改为"只输出固定话术", 由编排层按全文比对判定 hit
- NO_HIT_ANSWER 公开导出: 提示词第 2 条与步骤三的命中判定共用同一份文案, 避免两处各写一遍导致不一致

与 qa_stream_service(步骤三) 的分工:
- 编排层负责问题校验/历史清洗/追问改写/意图识别/知识召回/未命中短路/引用回查/生成降级
- 本文件只负责"提示词长什么样"; 召回为空时编排层直接短路, 不会进入本函数;
  本函数对空 hits 也能正常产出空参考资料, 不抛异常

边界: 只读入参, 不写 MySQL、不记日志; history 不在此拼入(编排层完成追问改写后,
把实际检索用的问题作为 question 传入), 返回结构固定为 system -> user 两条消息。
"""
# ---------- 预算常量 ----------

# 单条参考资料截断上限(字符): 与 rag_prompt_service._MAX_SOURCE_CHARS 同源, 修改需两处同步
# - 文档切分的 CHUNK_SIZE 默认 500, 一个块的正文通常在 500 字上下, 800 字足以完整容纳并留余量
# - FAQ 标准答案由管理员手工维护, 个别会写得很长; 不截断会挤占其它命中的展示机会
_MAX_SOURCE_CHARS = 800

# 参考资料总量预算(字符): 与 rag_prompt_service._MAX_CONTEXT_CHARS 同源, 修改需两处同步
# - 默认 RETRIEVAL_TOP_K=5, 5 条 x 800 字 = 4000 字, 正常流程不会触发
# - 检索接口允许 topK 调到 50, 超预算时丢弃尾部低分条目: 命中已降序, 高分内容优先进入提示词
_MAX_CONTEXT_CHARS = 6000

# ---------- 未命中固定话术 ----------
# 与 qa_answer_service._NO_HIT_ANSWER 完全一致(含标点), 三处文案改动需同步:
# 1) 本常量同时插入系统提示词第 2 条, 是模型"资料不足时唯一允许输出的句子"
# 2) 步骤三按"全文 == 本常量"判定 hit=false, 近似但不同的文本会按命中处理并展示来源
# 3) 前端未命中提示依赖该文案展示兜底话术, 不可随手改字或标点
NO_HIT_ANSWER = "抱歉, 暂未找到与该问题相关的知识。"

# ---------- 系统提示词 ----------
# 流式纯文本版客服知识库问答助手(每次请求固定不变, 放模块级常量避免重复拼接)
# 设计要点:
# - 与同步版的 rag_prompt_service._SYSTEM_PROMPT 规则一一对应, 但去掉 JSON 与 usedSourceNumbers:
#   流式增量里不能出现结构字符, 否则前端会先看到 {"answer": " 这类无法展示的内容
# - "只能使用参考资料" + "资料不足只输出固定话术": 从源头约束模型不编造,
#   事后归一化只能兜住引用与来源字段, 兜不住"看起来很像真的"的编造内容
# - 第 2 条用 f-string 插入 NO_HIT_ANSWER: 提示词话术与命中判定永远取自同一份文案
# - 明确禁止编造政策/时效/金额/联系方式: 电商售后场景最容易被模型编造的就是这几类细节
# - 300 字 + [编号] 引用: 与前端聊天气泡的展示长度、以及 sources 列表按编号回查的方式对齐
# - 明确禁止 JSON/解释文字/标题/代码块: 保证每个增量都是可直接展示的回答正文
_SYSTEM_PROMPT = f"""你是一名客服知识库问答助手, 需要只依据"参考资料"回答客户问题。

回答规则:
1. 只能使用"参考资料"中的信息作答, 不得使用资料外的常识, 也不得自行推测。
2. 参考资料不足以回答, 或与客户问题无关时, 只输出这句话: {NO_HIT_ANSWER}
3. 严禁编造政策、时效、金额、联系方式等资料中未提及的细节。
4. 回答用中文, 不超过 300 字, 引用处用 [编号] 标注来源, 例如 [1] 或 [1][3]。
5. 直接输出回答正文, 不要输出 JSON、解释文字、标题或代码块标记。
"""


def build_stream_messages(question: str, intent: dict, hits: list[dict]) -> list[dict]:
    """组装流式答案提示词: 参考资料编号 + 双预算截断 + 意图辅助上下文(纯文本输出)

    参数:
    - question: 客户本轮问题(调用方已完成追问改写、去空白并截断到 500 字, 本函数不再重复处理);
      多轮上下文由编排层改写进这个问题里, 本函数不接收 history
    - intent: recognize_with_fallback 的结果, 只取意图名称与置信度作辅助上下文,
      其余字段(情绪/紧急度/判断依据)属于意图识别结果, 不进入答案提示词; 允许为 None
    - hits: retrieve 的召回列表(已按相似度降序), 编号与来源列表的 rank 同源

    返回: [{"role": "system", "content": 规则}, {"role": "user", "content": 意图 + 问题 + 参考资料}]
    - 步骤三直接 chat_stream(本函数返回值) 即可, 每段增量都是回答正文, 由编排层拼接全文
    - 空 hits 也能正常返回: 参考资料段落为空, 是否作答由系统提示词约束, 本函数不抛异常
    - 消息顺序固定为 system -> user: 意图、问题、参考资料放在同一轮, 模型才能按同一顺序对齐编号
    """
    # ---------- 1. 参考资料: 按相似度降序从 1 编号, 与来源列表的 rank 一一对应 ----------
    lines: list[str] = []  # 参考资料文本行(每条命中渲染成一行, 行首即 [编号])
    used = 0  # 已占用的字符数, 与 len(line) 对齐累加, 用于总量预算判断
    for number, item in enumerate(hits, start=1):  # 编号从 1 开始, 就是答案里引用的 [编号]
        # 取知识正文: FAQ 用标准答案, 文档块用块内容; 两者都为空时给空串, 后续仍保留编号占位
        # 先 strip 再截断: 去掉块首尾换行, 避免拼接后出现连续空行
        content = str(item.get("answer") or item.get("content") or "").strip()[:_MAX_SOURCE_CHARS]

        if item.get("sourceType") == "chunk":  # 文档块: 展示文档名与块序号, 便于模型按块引用
            doc_name = item.get("docName") or "未知文档"  # 文档名缺失时给占位, 避免出现"文档： 第 N 块"这种空字段
            # 块序号取 chunkIndex(从 1 开始), 缺失或为 0 时写 0, 保证格式完整可解析
            line = f"[{number}] 文档：{doc_name} 第 {item.get('chunkIndex') or 0} 块 | 内容：{content}"
        else:  # FAQ: 展示分类、标准问题与标准答案
            category = item.get("categoryName") or "未分类"  # 分类被删或缺失时给占位, 不出现空字段
            question_text = str(item.get("question") or "").strip()  # 标准问题, 未配置时留空
            # 用 | 分隔字段、用全角冒号标注字段名: 与同步链路的行格式一致, 模型更容易分清问题与答案
            line = f"[{number}] 分类：{category} | 问题：{question_text} | 标准答案：{content}"

        # 总量预算: 至少保留最高分一条, 之后超限即停止追加
        # - 用 "lines 非空" 判断已保留最高分: 首条无论多长都要放进来, 否则会出现空参考资料
        # - hits 已降序, break 丢掉的一定是尾部低分条目, 保留的编号仍从 1 连续, 不会出现断号
        if lines and used + len(line) > _MAX_CONTEXT_CHARS:
            break
        lines.append(line)  # 保留该条
        used += len(line)  # 累加已占用字符(不含行间换行, 预算留了少量余量, 不影响判断)

    # ---------- 2. 用户消息: 意图名称与置信度作辅助上下文, 后接客户问题与参考资料 ----------
    # 意图只作辅助提示: 即便识别为 unknown 也照常写入, 是否作答由参考资料决定, 不由意图决定
    intent_name = (intent or {}).get("intentName") or "未知意图"  # intent 允许为 None, 防御性取值
    confidence = (intent or {}).get("confidence") or 0.0  # 置信度只作参考信息, 不参与任何判断分支
    # 三段式拼接: 意图 -> 问题 -> 参考资料, 与系统提示词里提到的"参考资料"用词保持一致
    # 每段用【】包裹标题: 模型能稳定区分"客户问的是什么"和"能参考什么", 避免把资料当成问题
    user_content = (
        f"【识别意图】{intent_name} (置信度 {confidence})\n"
        f"【客户问题】{question}\n"
        "【参考资料】\n" + "\n".join(lines)  # 每条命中一行, 行首编号即引用编号
    )

    # ---------- 3. 消息列表: system 规则 + 单条 user(规则与资料同轮, 便于模型对齐编号) ----------
    # 只返回两条消息, 不额外塞 assistant 轮次: 流式生成是单轮, 多轮上下文已由编排层改写进 question
    return [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
