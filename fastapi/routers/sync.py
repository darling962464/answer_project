"""
知识同步接口

GET /ai/knowledge/sync/status
- 查询本地向量索引状态(built/itemCount/fingerprint), 需登录
- 只读: 不触发构建、不连数据库、不写任何表

POST /ai/knowledge/sync/rebuild
- 强制全量重建知识索引(重新向量化全部候选), 需登录
- 复用 vector_index_service.build_index(force=True): 语料加载 -> 分批向量化 -> 写入 Chroma
- 空库不抛错, 返回 itemCount=0, 由 Java 侧提示"知识库暂无可同步内容"
- 向量服务不可达/API Key 无效等失败场景抛 ApiError, 由全局异常处理器统一返回 500
"""
from fastapi import APIRouter  # FastAPI: 路由器

from core.deps import DbDep, LoginUserDep  # 项目内: 登录校验 + 请求级数据库会话依赖
from core.response import ajax_success_data  # 项目内: 统一成功响应(带 data)
from services.sync_service import index_status  # 项目内: 索引状态查询(只读)
from services.vector_index_service import build_index  # 项目内: 索引构建/重建

router = APIRouter(prefix="/ai/knowledge", tags=["knowledge-sync"])  # 模块路由器(知识同步)


@router.get("/sync/status")  # 完整路径 /ai/knowledge/sync/status(需登录)
def sync_status_api(
    login_user: LoginUserDep,  # 登录校验(依赖注入只为拦截未登录, 业务不使用)
):
    """查询索引状态: 原样返回 {built, itemCount, fingerprint}, 不触发构建"""
    return ajax_success_data(index_status(), msg="查询索引状态成功")


@router.post("/sync/rebuild")  # 完整路径 /ai/knowledge/sync/rebuild(需登录)
def rebuild_index_api(
    login_user: LoginUserDep,  # 登录校验(依赖注入只为拦截未登录, 业务不使用)
    db: DbDep,  # 请求级数据库会话(供语料只读加载)
):
    """强制重建知识索引: 返回 {rebuilt, itemCount, faqCount, chunkCount, elapsedMs}"""
    # force=True: 跳过指纹比对, 无条件全量重新向量化(知识同步页"重建"入口复用)
    # 空库: 集合照常创建并落指纹, itemCount=0 不算失败, 由 Java 侧给出"暂无可同步内容"提示
    result = build_index(db, force=True)  # 向量服务异常时抛 ApiError, 全局处理器统一返回 500
    return ajax_success_data(result, msg="索引重建完成")
