"""
知识语料加载服务

职责: 把知识库中可参与检索的内容整理成统一候选, 供索引构建使用。
数据来源(只读 MySQL, 不写任何业务表):
- FAQ: knowledge_faq 左连接 knowledge_category 取分类名;
  每条 FAQ 拆出「问题 + 每条相似问法 + 每个关键词」多份候选, 让短问法和关键词也能被召回
- 文档块: knowledge_document_chunk 内连接 knowledge_document(取文档名)、
  左连接 knowledge_category(取分类名), 只取所属文档 parse_status=2(解析成功) 的块;
  待解析/解析中/解析失败的文档不进入索引, 避免召回半成品内容

候选结构(步骤四直接消费, 字段名固定):
{sourceType(faq/chunk), sourceId, text, question, answer, categoryName, docId, docName, chunkIndex}

语料指纹: 条数 + FAQ/切分块的最大 update_time + chunk_id 最大值,
语料不变时指纹不变, 步骤四据此判断"是否需要重建索引"(无需每轮全量比对文本)。

只读约束: 只 execute 查询, 不 commit / 不 insert / 不 update / 不 delete;
空库返回空候选列表与全 0 指纹, 不抛异常。
"""
import json  # 标准库: json.loads 解析相似问法(数据库里存的是 JSON 数组字符串)

from sqlalchemy import text  # 第三方: text() 包装原生 SQL, 用参数化执行防注入
from sqlalchemy.orm import Session  # 第三方: 会话类型标注(由 FastAPI 依赖注入)

from core.common import fmt_dt  # 项目内: 日期统一格式化为 yyyy-MM-dd HH:mm:ss

# FAQ 候选来源 SQL
# - LEFT JOIN 分类: 分类被删/缺失时 FAQ 仍参与检索, category_name 为 None, 后续统一转空串
# - ORDER BY faq_id: 固定顺序, 保证候选列表与索引 ID 规则(步骤四)每次构建都一致
_FAQ_SQL = """
SELECT f.faq_id, f.question, f.answer, f.similar_questions, f.keywords,
       f.update_time, c.category_name
FROM knowledge_faq f
LEFT JOIN knowledge_category c ON c.category_id = f.category_id
ORDER BY f.faq_id
"""

# 文档块候选来源 SQL
# - INNER JOIN 文档: 取 doc_name 作为来源展示, 同时用文档的 parse_status 过滤未解析成功的块
# - parse_status = 2: 仅"解析成功"; 0待解析 / 1解析中 / 3解析失败 的块一律不进入索引
# - ORDER BY chunk_id: 固定顺序, 保证索引构建结果可复现
_CHUNK_SQL = """
SELECT k.chunk_id, k.doc_id, k.chunk_index, k.content, k.update_time,
       d.doc_name, c.category_name
FROM knowledge_document_chunk k
JOIN knowledge_document d ON d.doc_id = k.doc_id
LEFT JOIN knowledge_category c ON c.category_id = d.category_id
WHERE d.parse_status = 2
ORDER BY k.chunk_id
"""


def load_knowledge_items(db: Session) -> tuple[list[dict], dict]:
    """加载全部可检索语料, 返回 (候选列表, 语料指纹)

    候选: FAQ 问题/相似问法/关键词 + 已解析文档块, 空白文本不产出
          (向量接口不接受空串, 这里提前过滤, 避免步骤四批量向量化整体失败)
    指纹: 条数与最大更新时间, 语料不变时指纹不变(步骤四据此跳过重建)
    """
    # ---------- 1. 只读查询两类语料 ----------
    faq_rows = db.execute(text(_FAQ_SQL)).mappings().all()  # FAQ + 分类名(每行一条 FAQ)
    chunk_rows = db.execute(text(_CHUNK_SQL)).mappings().all()  # 解析成功文档的切分块(每行一块)

    # ---------- 2. FAQ 展开为多份候选 ----------
    items: list[dict] = []  # 候选总量: FAQ 多份 + 文档块每块一份
    for row in faq_rows:  # 逐条 FAQ 展开
        # 相似问法列存的是 JSON 数组字符串(如 ["怎么退款","退款流程"]), 手工改库可能写坏
        try:
            similar = json.loads(row["similar_questions"] or "[]")  # 空值按空数组处理
        except (TypeError, ValueError):  # 非法 JSON 不中断整体加载, 只是少了这几条问法
            similar = []
        if not isinstance(similar, list):  # 只认数组结构(dict/纯字符串等一律忽略)
            similar = []

        # 候选文本 = 问题 + 每条相似问法 + 每个关键词; 关键词兼容中文逗号
        texts = [
            row["question"],  # 问题本身一份
            *(item.strip() for item in similar if isinstance(item, str)),  # 数组内的字符串问法各一份
            *((row["keywords"] or "").replace("，", ",").split(",")),  # 逗号分隔的关键词逐个各一份
        ]
        # FAQ 候选的公共字段: 同一 FAQ 的多份候选共享问题/答案/分类, 只有 text 不同
        base = {
            "sourceType": "faq",  # 来源类型: FAQ
            "sourceId": row["faq_id"],  # 来源 ID: FAQ 主键(步骤四聚合、检索结果回查用)
            "question": (row["question"] or "").strip(),  # 标准问题(前端展示)
            "answer": row["answer"],  # 标准答案(命中后直接回给前端)
            "categoryName": row["category_name"] or "",  # 分类名, 缺失时给空串保持结构稳定
            "docId": None,  # FAQ 无文档维度, 固定 null
            "docName": None,  # 同上
            "chunkIndex": None,  # 同上
        }
        for raw in texts:  # 逐个候选文本落成一条候选
            stripped = raw.strip() if raw else ""  # 去首尾空白(空白文本会让向量化报错)
            if stripped:  # 空文本不产出(关键词多输逗号、问法留空行都在这被过滤)
                items.append({**base, "text": stripped})

    # ---------- 3. 文档块每块一份候选 ----------
    for row in chunk_rows:  # 逐块转换
        content = (row["content"] or "").strip()  # 去首尾空白
        if not content:  # 空白块无法向量化, 直接跳过
            continue
        items.append({
            "sourceType": "chunk",  # 来源类型: 文档块
            "sourceId": row["chunk_id"],  # 来源 ID: 切分块主键
            "text": content,  # 块内容即候选文本
            "question": None,  # 文档块无问答字段, 固定 null
            "answer": None,  # 同上
            "categoryName": row["category_name"] or "",  # 分类名经文档的 category_id 关联取得
            "docId": row["doc_id"],  # 所属文档 ID(前端展示来源)
            "docName": row["doc_name"],  # 所属文档名(前端展示来源)
            "chunkIndex": row["chunk_index"],  # 块序号(前端展示"第几块")
        })

    # ---------- 4. 语料指纹(步骤四判断是否需要重建) ----------
    # 只取有值的 update_time: 空表或历史脏数据不影响 max()
    faq_times = [row["update_time"] for row in faq_rows if row["update_time"]]
    chunk_times = [row["update_time"] for row in chunk_rows if row["update_time"]]
    fingerprint = {  # 全为字符串/整数, 可原样写入 Chroma collection metadata
        "itemCount": len(items),  # 候选总数(FAQ 多份 + 文档块)
        "faqCount": len(faq_rows),  # FAQ 条数(增删 FAQ 会变化)
        "chunkCount": len(chunk_rows),  # 已解析文档的块数(增删块、改解析状态会变化)
        "faqMaxUpdateTime": fmt_dt(max(faq_times)) if faq_times else "",  # 空表给空串
        "chunkMaxUpdateTime": fmt_dt(max(chunk_times)) if chunk_times else "",  # 块编辑会刷新
        "maxChunkId": max((row["chunk_id"] for row in chunk_rows), default=0),  # 新块追加必然变化
    }
    return items, fingerprint
