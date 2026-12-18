"""
意图候选加载服务(只读 intent 表)

职责: 读取阶段二维护的意图配置, 整理成结构化清单, 供意图识别使用:
- 步骤三: 把清单(编码/名称/说明/示例问法/关键词)拼进系统提示词
- 步骤四: 模型不可用时按关键词规则打分降级、并列时取 intent_id 较小者

数据来源: intent 表(intent_code、intent_name、description、example_questions、keywords),
按 intent_id 升序, 保证提示词清单与降级打分的顺序稳定。

解析规则:
- example_questions 存 JSON 数组字符串(如 ["怎么退款","退款流程"]), 手工改库写坏时
  按换行/中英文逗号兜底拆分; 空值统一成空列表
- keywords 按中英文逗号拆分并去空白, 空串不保留

只读约束: 只 execute 查询, 不写库; 每次请求实时读取, 阶段二增删改即时生效;
意图表为空返回空列表(由步骤四降级为 unknown), 不抛异常。
"""
import json  # 标准库: json.loads 解析示例问法(数据库里存的是 JSON 数组字符串)

from sqlalchemy import text  # 第三方: text() 包装原生 SQL, 参数化执行防注入
from sqlalchemy.orm import Session  # 第三方: 会话类型标注(由 FastAPI 依赖注入)

# 意图候选来源 SQL
# - ORDER BY intent_id: 固定顺序, 提示词内清单与降级打分(并列取较小者)都依赖该顺序
_INTENT_SQL = """
SELECT intent_id, intent_code, intent_name, description, example_questions, keywords
FROM intent
ORDER BY intent_id
"""


def load_intents(db: Session) -> list[dict]:
    """加载全部意图配置, 返回按 intent_id 升序的结构化清单(空表返回空列表)

    结构: {intentId, intentCode, intentName, description, exampleQuestions, keywords}
    """
    rows = db.execute(text(_INTENT_SQL)).mappings().all()  # 只读查询, 每行一个意图

    intents: list[dict] = []  # 意图清单
    for row in rows:  # 逐行解析为结构化字段
        # ---------- 1. 示例问法: JSON 数组字符串 -> 字符串列表 ----------
        raw_examples = row["example_questions"] or ""  # 空值按空串处理
        try:
            examples = json.loads(raw_examples or "[]")  # 标准 JSON 数组字符串直接解析
        except (TypeError, ValueError):  # 非法 JSON 不中断整体加载, 走下面的兜底拆分
            examples = []
        if not isinstance(examples, list):  # 只认数组结构, dict/数字等按兜底拆分处理
            examples = raw_examples.replace("，", ",").replace("\r", "").replace("\n", ",").split(",")
        # 逐项去空白并过滤空串(留空行、多输逗号都在这被过滤)
        examples = [item.strip() for item in examples if isinstance(item, str) and item.strip()]

        # ---------- 2. 关键词: 中英文逗号拆分并去空白 ----------
        keywords = [item.strip() for item in (row["keywords"] or "").replace("，", ",").split(",") if item.strip()]

        intents.append({
            "intentId": row["intent_id"],  # 意图ID: 降级打分并列时取较小者
            "intentCode": row["intent_code"],  # 意图编码: 模型只能从中选择, 不在清单内视为 unknown
            "intentName": row["intent_name"],  # 意图名称: 关键词命中与展示
            "description": (row["description"] or "").strip(),  # 意图说明: 帮模型理解意图边界
            "exampleQuestions": examples,  # 示例问法列表(进入提示词)
            "keywords": keywords,  # 关键词列表(降级打分用)
        })
    return intents
