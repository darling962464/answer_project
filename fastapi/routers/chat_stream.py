"""
多轮知识库问答流式接口(SSE)

POST /ai/chat/stream
- 请求体复用 ChatRequest(question/history/topK/scoreThreshold), 需登录
- 事件以 `data: {json}\n\n` 逐条下发, type 区分 stage(工具调用步骤) / delta(增量文本) / done(最终结果);
  stage 取 rewrite / intent / retrieve / generate, 同一步骤先 state=running 再 state=done(带耗时与明细),
  done 字段与 /ai/chat 的 data 对齐
- 编排复用 qa_stream_service.stream_answer(), 本文件只做依赖校验、事件序列化与流内异常兜底

边界:
- 不使用 DbDep: 生成器在独立线程中逐次迭代, 请求级 Session 会跨线程与跨响应生命周期;
  改为在生成器内部 SessionLocal() 创建, finally 中关闭, 与请求生命周期解耦
- 空问题在路由层提前校验: stream_answer 是惰性生成器, 首次迭代时响应头已发出,
  届时抛 ApiError 只能变成 error 事件, 无法返回验收要求的 HTTP 500 + {code:500, msg}
- 本接口只读 MySQL 与 Chroma, 不写库; 会话消息与检索日志由 Java 编排负责落库
"""
import json  # 标准库: 事件序列化(ensure_ascii=False 保证中文不转义)

from fastapi import APIRouter  # FastAPI: 路由器
from fastapi.responses import StreamingResponse  # FastAPI: 流式响应(SSE)

from core.database import SessionLocal  # 项目内: 生成器内部自建 Session(不依赖请求级依赖)
from core.deps import LoginUserDep  # 项目内: 登录校验依赖别名
from core.exceptions import ApiError  # 项目内: 业务异常(空问题在响应头发出前返回 HTTP 500)
from schemas.vo import ChatRequest  # 项目内: 问答请求体模型
from services.qa_stream_service import stream_answer  # 项目内: 流式问答编排(逐事件产出)

router = APIRouter(prefix="/ai", tags=["chat"])  # 模块路由器(流式知识库问答)


@router.post("/chat/stream")  # 完整路径 /ai/chat/stream(需登录)
def chat_stream_api(
    login_user: LoginUserDep,  # 登录校验(依赖注入只为拦截未登录, 业务不使用)
    payload: ChatRequest,  # 请求体: question 必填, history/topK/scoreThreshold 可选
):
    """流式问答: 返回 text/event-stream, 逐条推送 stage/delta/done 事件"""
    # ---------- 1. 空问题前置校验: 必须在响应头发出前完成 ----------
    # stream_answer 是生成器, 函数体要等首次 next 才执行, 那时 200 响应头已发送;
    # 这里先做一次同文案校验, 交给全局异常处理器返回 HTTP 500, 与 /ai/chat 的体验一致
    text = (payload.question or "").strip()
    if not text:
        raise ApiError("问答问题不能为空")

    def event_generator():
        """流式事件生成器: 自建 Session -> 逐事件序列化 -> 流内异常包成 error -> 关闭 Session"""
        db = SessionLocal()  # 迭代期间独占一个数据库会话, 不占用请求依赖的生命周期
        try:
            # stream_answer 惰性执行: 每个 next 依次完成改写/意图/召回/生成并产出一个事件;
            # 事件里的中文用 ensure_ascii=False 原样输出, 前端无需再反转义
            for event in stream_answer(db, text, payload.history, payload.topK, payload.scoreThreshold):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as exc:  # 生成器内部未捕获的错误: 包成 error 事件后结束, 避免前端连接悬挂
            # 注意不捕获 GeneratorExit(客户端断开时由框架抛出), 该场景直接结束生成器;
            # msg 为空时给兜底文案, 保证前端总能拿到可展示的错误原因
            yield f"data: {json.dumps({'type': 'error', 'msg': str(exc) or '问答失败, 请稍后重试'}, ensure_ascii=False)}\n\n"
        finally:
            db.close()  # 无论正常结束/异常/客户端断开, 都归还连接池

    # ---------- 2. 流式响应: SSE 媒体类型, 禁用缓存与反向代理缓冲 ----------
    # X-Accel-Buffering: no 让 Nginx 等代理不攒包, 保证增量实时到达前端
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
