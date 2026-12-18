"""
RAG 答案提示词组装服务

职责:
- build_answer_messages: 把检索召回的知识整理成带编号的"参考资料", 与系统提示词一起组成答案消息,
  供步骤三 chat_json 直接生成答案; 本文件只组装文本, 不调模型、不查库、不写库
- 编号: 命中已按相似度降序, 从 1 开始逐条编号; 编号与 qa_service.answer_question 中 sources 的 rank
  同源(同一份 hits 顺序), 模型回答里的 [编号] 可直接回查来源列表, 无需再做文本匹配
- 双预算:
  1) 单条资料(FAQ 标准答案 / 文档块内容)截断到 800 字: 文档切分默认 CHUNK_SIZE=500,
     800 字能容下一个完整块并留余量; 个别超长块不会一条就吃掉大半个上下文
  2) 参考资料总量超过 6000 字时停止追加: 默认 RETRIEVAL_TOP_K=5, 理论最多约 4000 字, 正常不触发;
     检索接口允许把 topK 调到 50, 不设上限会把整个知识库拼进提示词, 既浪费 token 也容易分散模型注意力
- 兜底边界: 至少保留相似度最高的一条, 保证"有命中就一定有参考资料", 不会出现空参考资料仍要求模型作答
- 系统提示词走 JSON 模式: 规则内出现 json 字样并给出目标示例, 输出 {answer, usedSourceNumbers, hit}

与 qa_service 的分工:
- qa_service 负责编排(问题校验/意图识别/知识召回/未命中短路)与来源归一化; 本文件只负责"提示词长什么样"
- 召回为空时 qa_service 直接短路返回未命中话术, 不会进入本函数; 本函数对空 hits 也能正常产出空参考资料
- 步骤三接入方式: chat_json(build_answer_messages(text, intent, hits)) 得到 {answer, usedSourceNumbers, hit},
  再按 usedSourceNumbers 过滤 sources; 生成失败时用 hits[0] 原文降级, 不再调用本函数

边界: 只读入参, 不写 MySQL、不记日志; history 不在此拼入(本阶段只把 history 透传给意图识别,
多轮上下文后续在答案提示词中扩展, 届时在本函数追加历史消息即可, 返回结构不变)。
"""
# ---------- 预算常量 ----------

# 单条参考资料截断上限(字符):
# - 文档切分的 CHUNK_SIZE 默认 500, 一个块的正文通常在 500 字上下, 800 字足以完整容纳并留余量
# - FAQ 标准答案由管理员手工维护, 个别会写得很长; 不截断会挤占其它命中的展示机会
_MAX_SOURCE_CHARS = 800

# 参考资料总量预算(字符):
# - 默认 RETRIEVAL_TOP_K=5, 5 条 x 800 字 = 4000 字, 正常流程不会触发
# - 检索接口允许 topK 调到 50, 超预算时丢弃尾部低分条目: 命中已降序, 高分内容优先进入提示词
_MAX_CONTEXT_CHARS = 6000

# ---------- 系统提示词 ----------
# 客服知识库问答助手(每次请求固定不变, 放模块级常量避免重复拼接)
# 设计要点:
# - 必须出现 "json" 字样并给出目标 JSON 示例: 这是对话模型 JSON 模式的硬性要求, 缺少时模型可能
#   照常输出普通文本, 导致 chat_json 解析失败并白白走一次重试
# - "只能使用参考资料" + "资料不足时 hit=false 且 answer 留空": 从源头约束模型不编造,
#   事后归一化只能兜住结构化字段, 兜不住"看起来很像真的"的编造内容
# - 明确禁止编造政策/时效/金额/联系方式: 电商售后场景最容易被模型编造的就是这几类细节
# - 300 字 + [编号] 引用: 与前端聊天气泡的展示长度、以及 sources 列表按编号回查的方式对齐
# - usedSourceNumbers 只允许填资料中出现过的编号: 步骤三据此过滤 sources, 越界编号会被直接丢弃
# - 固定句式的"输出 json 示例"同时充当少样本示例, 比只写规则更能稳定输出结构
_SYSTEM_PROMPT = """你是一名客服知识库问答助手, 需要只依据"参考资料"回答客户问题。

回答规则:
1. 只能使用"参考资料"中的信息作答, 不得使用资料外的常识, 也不得自行推测。
2. 参考资料不足以回答, 或与客户问题无关时, hit 填 false, answer 填空字符串。
3. 严禁编造政策、时效、金额、联系方式等资料中未提及的细节。
4. 回答用中文, 不超过 300 字, 引用处用 [编号] 标注来源, 例如 [1] 或 [1][3]。
5. usedSourceNumbers 填实际引用的编号数组, 只能填参考资料中出现过的编号。
6. 只输出 json 对象, 不要输出解释文字、代码块标记或多余字段。

输出 json 示例:
{"answer": "商品签收后 7 天内可申请无理由退款 [1]。", "usedSourceNumbers": [1], "hit": true}
"""


def build_answer_messages(question: str, intent: dict, hits: list[dict]) -> list[dict]:
    """组装 RAG 答案提示词: 参考资料编号 + 双预算截断 + 意图辅助上下文

    参数:
    - question: 客户本轮问题(调用方已去空白并截断到 500 字, 本函数不再重复处理)
    - intent: recognize_with_fallback 的结果, 只取意图名称与置信度作辅助上下文,
      其余字段(情绪/紧急度/判断依据)属于意图识别结果, 不进入答案提示词
    - hits: retrieve 的召回列表(已按相似度降序), 编号与 sources 的 rank 同源

    返回: [{"role": "system", "content": 规则}, {"role": "user", "content": 意图 + 问题 + 参考资料}]
    - 步骤三直接 chat_json(本函数返回值) 即可, 无需再拼提示词
    - history 不在本函数拼入: 本阶段只透传给意图识别, 答案提示词的多轮上下文后续再扩展
    - 消息顺序固定为 system -> user: 意图、问题、参考资料放在同一轮, 模型才能按同一顺序对齐编号
    """
    # ---------- 1. 参考资料: 按相似度降序从 1 编号, 与 sources 的 rank 一一对应 ----------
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
            # 用 | 分隔字段、用全角冒号标注字段名: 与规划约定的行格式一致, 模型更容易分清问题与答案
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
    # 只返回两条消息, 不额外塞 assistant 轮次: 当前答案生成是单轮, 多轮上下文后续再扩展
    return [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
