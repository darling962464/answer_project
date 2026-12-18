"""
知识检索服务(召回与相似度打分)

职责: 把用户问题变成一次"知识召回", 供三处复用:
- 检索测试: 输入问题返回命中知识
- RAG 问答(阶段三): 生成答案前先取相关知识与来源
- 知识同步: 重建索引后可用同一入口验证召回效果

流程(单入口 retrieve, 逻辑内联):
1. 参数校验与缺省值: 问题去空白、来源类型、返回条数、相似度阈值
2. 索引就绪: 交给步骤四 build_index 幂等保证(集合缺失/为空/语料指纹变化时自动重建),
   本文件不实现建库与写入逻辑; 集合仍为空(知识库无候选)时返回空列表
3. 召回: 问题经百炼 embed_query 取向量, Chroma 按 cosine 距离查询,
   候选数取 max(topK*3, 20), 给"FAQ 多候选聚合 + 阈值过滤"留余量
4. 打分与聚合: 相似度 = 1 - cosine distance, 低于阈值丢弃;
   同一 FAQ 的多份候选(问题/每条相似问法/每个关键词)按 sourceId 聚合只留最高分,
   matchedText 记录实际命中的那条候选原文
5. 排序截断: 分数降序取前 topK

返回结构(不含 rank, 由路由层编号):
{sourceType, sourceId, score, question, answer, content, categoryName, docName, chunkIndex, matchedText}
- FAQ: question/answer 有值, content 为标准答案, matchedText 为命中的问法/关键词, docName/chunkIndex 为 None
- 文档块: content 为块内容, matchedText 为块内容, question/answer 为 None, docName/chunkIndex 有值

只读约束: 不写 MySQL, 不在本文件建库/写索引; 空库、未命中、全部低于阈值都返回空列表, 不抛异常。
"""
from sqlalchemy.orm import Session  # 第三方: 数据库会话类型标注(由 FastAPI 依赖注入)

from core.config import settings  # 项目内: 检索默认条数与相似度阈值
from core.exceptions import ApiError  # 项目内: 业务异常(问题为空/来源类型非法)
from services.embedding_service import embed_query  # 项目内: 问题向量化(百炼)
from services.vector_index_service import build_index, get_collection  # 项目内: 索引就绪与集合获取

_SOURCE_TYPES = ("faq", "chunk")  # 允许的来源类型: FAQ 与文档块
_MAX_TOP_K = 50  # 返回条数上限: 防止 topK 传超大值一次拉爆内存与响应体


def retrieve(
    db: Session,
    question: str,
    top_k: int | None = None,
    score_threshold: float | None = None,
    source_type: str | None = None,
) -> list[dict]:
    """检索知识, 返回按相似度降序的命中列表(未命中返回空列表)

    top_k / score_threshold 为 None 时取 .env 中的 RETRIEVAL_TOP_K / RETRIEVAL_SCORE_THRESHOLD;
    source_type 为 None 表示 FAQ 与文档块一起召回。
    """
    # ---------- 1. 参数校验与缺省值 ----------
    question = (question or "").strip()  # 去首尾空白(纯空白视为未输入)
    if not question:  # 空问题无法向量化, 给出明确提示
        raise ApiError("检索问题不能为空")
    if source_type is not None and source_type not in _SOURCE_TYPES:  # 只允许 faq/chunk
        raise ApiError("来源类型仅支持 faq 或 chunk")

    top_k = min(max(1, top_k if top_k is not None else settings.retrieval_top_k), _MAX_TOP_K)  # 缺省取配置, 限制 1~50
    threshold = score_threshold if score_threshold is not None else settings.retrieval_score_threshold  # 缺省取配置
    threshold = min(max(0.0, threshold), 1.0)  # 限制在 0~1(相似度本身也裁剪到该区间)

    # ---------- 2. 索引就绪(幂等, 语料未变时只做只读 SQL 不发向量请求) ----------
    build_index(db)  # 集合缺失/为空/指纹变化时整体重建, 其余情况直接复用现有索引
    collection = get_collection()  # 构建后集合必存在, 此处仅防御性判空
    if collection is None or collection.count() == 0:  # 知识库没有可检索内容
        return []

    # ---------- 3. 召回: 问题向量 + cosine 相似查询 ----------
    vector = embed_query(question)  # 单条问题向量(与索引同一模型, 维度一致)
    where = {"sourceType": source_type} if source_type else None  # 可选按来源类型过滤(metadata 标量)
    result = collection.query(
        query_embeddings=[vector],  # 单条查询向量; 返回结构外层是"每个查询"的列表
        n_results=max(top_k * 3, 20),  # 多取候选, 供 FAQ 多候选聚合与阈值过滤消耗
        where=where,  # None 表示不过滤
        include=["documents", "metadatas", "distances"],  # ids 默认返回, 这里追加原文/元数据/距离
    )

    # ---------- 4. 打分与聚合 ----------
    ids = (result.get("ids") or [[]])[0]  # 第 0 个查询的命中 id 列表
    documents = (result.get("documents") or [[]])[0]  # 命中候选原文(FAQ 为问法/关键词, 文档块为块内容)
    metadatas = (result.get("metadatas") or [[]])[0]  # 命中候选 metadata(来源展示字段)
    distances = (result.get("distances") or [[]])[0]  # cosine 距离升序(越靠前越相似)

    items: dict[tuple, dict] = {}  # (sourceType, sourceId) -> 结果; 插入顺序即召回顺序
    for index, _ in enumerate(ids):  # ids/documents/metadatas/distances 为平行列表, 按下标对应
        distance = distances[index] if index < len(distances) else None
        if distance is None:  # 缺距离无法打分, 跳过
            continue
        score = round(min(max(1.0 - float(distance), 0.0), 1.0), 4)  # 相似度 = 1 - 距离, 裁剪 0~1
        if score < threshold:  # 低于阈值视为不相关, 丢弃
            continue

        meta = metadatas[index] if index < len(metadatas) and metadatas[index] else {}  # metadata 可能缺失
        source_kind = str(meta.get("sourceType") or "")  # faq / chunk
        source_id = int(meta.get("sourceId") or 0)  # FAQ 主键或切分块主键
        key = (source_kind, source_id)  # 聚合键
        if key in items:  # 同一 FAQ 的其它候选: 首条即最高分, 直接跳过
            continue

        text = documents[index] if index < len(documents) and documents[index] else ""  # 命中的候选原文
        if source_kind == "faq":  # FAQ: 展示标准问题与答案
            items[key] = {
                "sourceType": "faq",  # 来源类型
                "sourceId": source_id,  # FAQ 主键
                "score": score,  # 相似度(0~1, 4 位小数)
                "question": meta.get("question") or None,  # 标准问题
                "answer": meta.get("answer") or None,  # 标准答案
                "content": meta.get("answer") or "",  # 知识正文: FAQ 用标准答案
                "categoryName": meta.get("categoryName") or "",  # 分类名, 缺失给空串
                "docName": None,  # FAQ 无文档维度
                "chunkIndex": None,  # FAQ 无块序号
                "matchedText": text,  # 实际命中的问法或关键词
            }
        else:  # 文档块: 展示块内容与所属文档
            items[key] = {
                "sourceType": "chunk",  # 来源类型
                "sourceId": source_id,  # 切分块主键
                "score": score,  # 相似度(0~1, 4 位小数)
                "question": None,  # 文档块无问答字段
                "answer": None,  # 同上
                "content": text,  # 知识正文: 块内容
                "categoryName": meta.get("categoryName") or "",  # 分类名, 缺失给空串
                "docName": meta.get("docName") or None,  # 所属文档名
                "chunkIndex": int(meta.get("chunkIndex") or 0) or None,  # 块序号, 0 视为无
                "matchedText": text,  # 命中的块内容
            }

    # ---------- 5. 排序截断 ----------
    ordered = sorted(items.values(), key=lambda item: item["score"], reverse=True)  # 显式降序兜底
    return ordered[:top_k]  # 截取前 topK 条
