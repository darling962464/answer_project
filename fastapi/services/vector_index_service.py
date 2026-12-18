"""
Chroma 本地向量库服务(索引构建)

职责: 把 knowledge_source_service 的检索候选写入本地 Chroma 向量库, 供三处复用:
- 检索测试: get_collection 取集合作相似度查询
- 知识同步: build_index(force=True) 作为"手动重建"入口
- RAG 问答(阶段三): 检索底层同样消费该集合

关键约定:
- 持久化: chromadb.PersistentClient(path=CHROMA_PATH), 索引文件放 fastapi/.chroma(已入 .gitignore);
  uvicorn 按单进程单 worker 启动, 多进程同时读写本地索引会争用文件锁
- 向量来源: 全部由百炼 embedding 接口显式生成后传入; 创建集合时 embedding_function=None,
  禁止 Chroma 下载默认本地模型(首次使用需联网下载, 离线环境直接失败)
- 距离度量: cosine; 检索侧相似度 = 1 - distance(步骤五)
- id 规则: FAQ 的多份候选(问题/相似问法/关键词)为 faq_{faqId}_{序号}, 文档块为 chunk_{chunkId};
  候选顺序由 SQL 的 ORDER BY 固定, 每次构建的 id 完全可复现
- metadata 只放标量(Chroma 约束): sourceType/sourceId/categoryName/docName/docId/chunkIndex/question/answer,
  空值统一转空串、缺省整数转 0; 检索侧据此展示来源并做 where 过滤
- 重建判断: 集合不存在/为空/collection.metadata 与当前语料指纹不一致时整体重建;
  指纹在全部写入成功后才落 metadata, 中途失败留下的半成品索引会在下次调用时自动重建

只读约束: 语料加载走 knowledge_source_service 的只读查询, 本文件不写 MySQL 业务表;
Chroma 的 .chroma 目录只是运行时索引文件, 不属于业务库。
"""
import time  # 标准库: 索引构建耗时统计

import chromadb  # 第三方: 本地持久化向量库
from chromadb.api.client import Client as ChromaClient  # 第三方: 客户端类型标注
from chromadb.api.models.Collection import Collection  # 第三方: 集合类型标注
from chromadb.errors import NotFoundError  # 第三方: 集合不存在的异常
from sqlalchemy.orm import Session  # 第三方: 数据库会话类型标注(由 FastAPI 依赖注入)

from core.config import settings  # 项目内: 向量库路径/批量大小/模型名
from services.embedding_service import embed_texts  # 项目内: 百炼批量向量化
from services.knowledge_source_service import load_knowledge_items  # 项目内: 候选与语料指纹

# 固定集合名: 检索/重建都按此名取集合, 改名会导致旧索引失去关联
_COLLECTION_NAME = "knowledge_items"

# PersistentClient 惰性单例: 首次使用时才创建连接, 避免模块导入期就生成 .chroma 目录
_client = None  # 类型: chromadb.api.client.Client


def get_collection() -> Collection | None:
    """取已建集合(不存在返回 None), 检索侧(步骤五)复用; 本函数不触发构建"""
    try:
        return _get_client().get_collection(_COLLECTION_NAME, embedding_function=None)  # 显式 None, 不加载默认嵌入模型
    except NotFoundError:  # 从未构建过索引
        return None


def build_index(db: Session, force: bool = False) -> dict:
    """构建/重建知识索引, 返回 {rebuilt, itemCount, faqCount, chunkCount, elapsedMs}

    语料指纹不变且集合非空时直接跳过(不发起任何向量请求); force=True 无条件重建,
    供知识同步页的"重建"按钮复用。
    """
    start = time.perf_counter()  # 计时起点: 覆盖语料加载 + 向量化 + 写入全流程
    items, fingerprint = load_knowledge_items(db)  # 候选列表 + 语料指纹(步骤三产出)
    # 指纹附加向量模型名: 换模型后旧向量与新问题向量的语义/维度都可能不一致, 必须重建
    fingerprint["embeddingModel"] = settings.embedding_model

    client = _get_client()
    collection = get_collection()

    # ---------- 1. 判断索引是否就绪(集合非空 + 指纹逐键一致) ----------
    if not force and collection is not None and collection.count() > 0:
        stored = collection.metadata or {}  # 上次构建成功后落的指纹, 未写入时为空字典
        if all(stored.get(key) == value for key, value in fingerprint.items()):  # 每个指纹键都相等才算一致
            elapsed_ms = int((time.perf_counter() - start) * 1000)  # 仅语料加载的耗时
            return {  # 语料没变化, 直接复用现有索引
                "rebuilt": False,  # 本次未重建
                "itemCount": len(items),  # 索引条数(与指纹 itemCount 一致)
                "faqCount": fingerprint["faqCount"],  # FAQ 条数(未展开)
                "chunkCount": fingerprint["chunkCount"],  # 已解析文档块数
                "elapsedMs": elapsed_ms,  # 总耗时(毫秒)
            }

    # ---------- 2. 需重建: 删除旧集合后新建 ----------
    if collection is not None:  # 旧索引(空集合/指纹过期)整体丢弃, 避免新旧向量混在一起
        try:
            client.delete_collection(_COLLECTION_NAME)
        except NotFoundError:  # 并发删除等极端情况直接忽略, 后续 create 会重建
            pass
    # embedding_function=None: 向量全部显式传入, 不让 Chroma 加载/下载默认嵌入模型
    # cosine: 与步骤五"相似度 = 1 - 距离"的打分口径一致
    # 此处不写 metadata: 指纹要等全部写入成功后才落, 中途失败下次自动重建
    collection = client.create_collection(
        _COLLECTION_NAME,
        configuration={"hnsw": {"space": "cosine"}},
        embedding_function=None,
    )

    # ---------- 3. 组装写入三件套(id/文本/metadata) ----------
    ids: list[str] = []  # 每份候选一个唯一 id
    documents: list[str] = []  # 候选文本(检索命中后作为 matchedText 返回)
    metadatas: list[dict] = []  # 标量元数据(来源展示 + where 过滤)
    faq_seq: dict[int, int] = {}  # 同一 FAQ 多份候选的序号计数(问题/相似问法/关键词依次编号)

    for item in items:  # 候选顺序由 SQL 的 ORDER BY 固定, 每次构建 id 完全可复现
        if item["sourceType"] == "faq":  # FAQ: 同一 faqId 的多份候选靠序号区分
            faq_seq[item["sourceId"]] = faq_seq.get(item["sourceId"], 0) + 1
            ids.append(f"faq_{item['sourceId']}_{faq_seq[item['sourceId']]}")
        else:  # 文档块: chunkId 本身就是唯一键
            ids.append(f"chunk_{item['sourceId']}")
        documents.append(item["text"])
        metadatas.append({
            "sourceType": item["sourceType"],  # faq / chunk(where 过滤与来源标签)
            "sourceId": item["sourceId"],  # FAQ 主键或切分块主键
            "categoryName": item["categoryName"] or "",  # 分类名, 缺失给空串
            "docName": item["docName"] or "",  # 文档名, FAQ 候选为空串
            "docId": item["docId"] or 0,  # 所属文档 ID, FAQ 候选为 0
            "chunkIndex": item["chunkIndex"] or 0,  # 块序号, FAQ 候选为 0
            "question": item["question"] or "",  # FAQ 标准问题, 文档块为空串
            "answer": item["answer"] or "",  # FAQ 标准答案, 文档块为空串
        })

    # ---------- 4. 分批向量化并写入 ----------
    batch_size = max(1, settings.embedding_batch_size)  # 下限 1, 防止非法配置导致死循环
    for begin in range(0, len(ids), batch_size):  # 逐批: 先取向量再写库
        end = begin + batch_size
        batch_texts = documents[begin:end]  # 本批候选文本
        embeddings = embed_texts(batch_texts)  # 百炼批量向量化(失败抛 ApiError 中文提示)
        collection.add(
            ids=ids[begin:end],
            embeddings=embeddings,  # 显式向量, 不依赖集合的 embedding_function
            documents=batch_texts,
            metadatas=metadatas[begin:end],
        )

    # ---------- 5. 全部写入成功后才落指纹 ----------
    collection.modify(metadata=fingerprint)  # 下次构建据此判断"语料是否变化"
    elapsed_ms = int((time.perf_counter() - start) * 1000)  # 含向量化的总耗时
    return {
        "rebuilt": True,  # 本次执行了整体重建
        "itemCount": len(items),  # 写入索引的候选总数
        "faqCount": fingerprint["faqCount"],  # FAQ 条数(未展开)
        "chunkCount": fingerprint["chunkCount"],  # 已解析文档块数
        "elapsedMs": elapsed_ms,  # 总耗时(毫秒)
    }


def _get_client() -> ChromaClient:
    """取 Chroma 持久化客户端(惰性单例), 索引文件落在 CHROMA_PATH 目录"""
    global _client
    if _client is None:  # 首次调用才真正连接, 避免模块导入即生成目录
        _client = chromadb.PersistentClient(path=settings.chroma_path)
    return _client
