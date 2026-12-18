"""
知识检索接口

POST /ai/knowledge/search
- 接收 JSON 请求体(question/topK/scoreThreshold/sourceType), 需登录
- 复用检索服务 retrieve(): 索引就绪检查(必要时重建) -> 问题向量化 -> Chroma 召回 -> 阈值过滤与聚合
- 返回带 rank 的命中列表与耗时; 未命中返回空数组; 不写任何业务表, 不记检索日志
"""
import time  # 标准库: 检索耗时统计(elapsedMs)

from fastapi import APIRouter  # FastAPI: 路由器

from core.deps import DbDep, LoginUserDep  # 项目内: 登录校验 + 请求级数据库会话依赖
from core.response import ajax_success_data  # 项目内: 统一成功响应(带 data)
from schemas.vo import KnowledgeSearchRequest  # 项目内: 检索请求体模型
from services.retrieval_service import retrieve  # 项目内: 检索(召回与相似度打分)

router = APIRouter(prefix="/ai/knowledge", tags=["retrieval"])  # 模块路由器(知识检索)


@router.post("/search")  # 完整路径 /ai/knowledge/search(需登录)
def search_knowledge_api(
    login_user: LoginUserDep,  # 登录校验(依赖注入只为拦截未登录, 业务不使用)
    db: DbDep,  # 请求级数据库会话(供索引就绪检查与必要重建)
    payload: KnowledgeSearchRequest,  # 请求体: question 必填, topK/阈值/来源类型可选
):
    """检索知识: 返回按相似度降序的命中列表(未命中返回空数组)"""
    start = time.perf_counter()  # 计时起点: 含索引就绪检查与语料变化时的重建
    # sourceType 空串/纯空白视为不过滤: 前端"全部"选项可能以空串提交, 不当作非法类型
    source_type = (payload.sourceType or "").strip() or None
    # 空问题、非法来源类型、越界 topK/阈值均由 retrieve 内部校验或裁剪; 未命中返回空列表
    results = retrieve(db, payload.question, payload.topK, payload.scoreThreshold, source_type)
    elapsed_ms = int((time.perf_counter() - start) * 1000)  # 检索总耗时(毫秒)

    ranked = [{"rank": rank, **item} for rank, item in enumerate(results, start=1)]  # rank 从 1 递增
    return ajax_success_data(  # 响应: {code, msg, data:{question, elapsedMs, total, results}}
        {
            "question": payload.question.strip(),  # 回显去空白后的问题
            "elapsedMs": elapsed_ms,  # 检索耗时(含必要的索引重建)
            "total": len(ranked),  # 命中条数
            "results": ranked,  # 每条含 rank/sourceType/sourceId/score/.../matchedText
        },
        msg="检索成功",
    )
