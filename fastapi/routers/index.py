"""首页"""
from fastapi import APIRouter  # FastAPI: 路由器

from core.response import ajax_success  # 项目内: 统一成功响应

router = APIRouter(tags=["index"])  # 模块路由器(无前缀)


@router.get("/")  # 根路径(公开接口, 用于探活)
def home():
    """服务探活: 验证后端已启动"""
    return ajax_success("恭喜你, 成功启动了FastAPI后端~")  # {code:200, msg}
