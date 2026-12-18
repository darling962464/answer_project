"""
知识文档解析切分接口

POST /ai/knowledge/document/parse
- 接收 multipart 上传(file + 表单 docName/fileType), 需登录(Java 调用时透传 Authorization)
- 内部串联文档解析(parse_document)与文本切分(split_text), 返回块列表供 Java 落库
- 纯解析不写库; 解析失败抛 ApiError, 由全局异常处理器统一返回 500
"""
import time  # 标准库: 耗时统计(parseTimeMs)
from pathlib import Path  # 标准库: 文件名后缀解析

from fastapi import APIRouter, File, Form, UploadFile  # FastAPI: 路由器/multipart 参数

from core.deps import LoginUserDep  # 项目内: 登录校验依赖
from core.exceptions import ApiError  # 项目内: 业务异常
from core.response import ajax_success_data  # 项目内: 统一成功响应(带 data)
from services.chunk_service import split_text  # 项目内: 文本切分
from services.document_service import parse_document  # 项目内: 文档解析

router = APIRouter(prefix="/ai/knowledge", tags=["knowledge"])  # 模块路由器(知识库 AI 能力)


@router.post("/document/parse")  # 完整路径 /ai/knowledge/document/parse(需登录)
def parse_document_api(
    login_user: LoginUserDep,  # 登录校验(依赖注入只为拦截未登录, 业务不使用)
    file: UploadFile = File(..., description="待解析的文档(pdf/docx/txt/md)"),  # 文件本体
    docName: str = Form(..., description="文档名称"),  # 文档名称(回退文件名/错误提示)
    fileType: str = Form(..., description="文件扩展名(pdf/docx/txt/md, 可带点)"),  # 解析方式依据
):
    """解析上传文档并切分, 返回块列表(不落库)"""
    start = time.perf_counter()  # 计时起点: 覆盖解析 + 切分全流程
    content = file.file.read()  # 读取上传字节(纯内存, 不落临时文件)
    if not content:  # 空文件直接拒绝
        raise ApiError("上传文件为空")

    # 解析派发只看后缀: 表单 fileType 优先, 未传时回退到上传文件名的后缀
    suffix = fileType.strip().lower().lstrip(".")  # 容忍 ".PDF" / "pdf" 等写法
    if not suffix and file.filename:  # 表单未给类型 -> 尝试取文件名后缀
        suffix = Path(file.filename).suffix.lower().lstrip(".")
    file_name = f"{docName}.{suffix}" if suffix else (file.filename or docName)  # 供 parse_document 取后缀分发

    text = parse_document(content, file_name)  # 步骤四: 按后缀解析为纯文本
    chunks = split_text(text)  # 步骤五: 段落聚合 + 句末标点 + 硬切兜底
    if not chunks:  # parse_document 已保证文本非空, 此处仅防御性兜底
        raise ApiError("文档未能产出切分块")

    parse_time_ms = int((time.perf_counter() - start) * 1000)  # 解析切分总耗时(毫秒)
    return ajax_success_data(  # 响应: {code, msg, data:{chunkCount, chunks, parseTimeMs}}
        {"chunkCount": len(chunks), "chunks": chunks, "parseTimeMs": parse_time_ms},
        msg="文档解析切分成功",
    )
