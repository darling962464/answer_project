"""
多轮知识库问答接口

POST /ai/chat
- 接收 JSON 请求体(question/history/topK/scoreThreshold), 需登录
- 复用 qa_context_service.answer_with_context(): 历史清洗 -> 追问判定与改写 -> 意图识别
  -> 知识召回 -> RAG 生成 -> 来源归一化 -> 未命中短路与生成降级,
  本文件只做请求解析与统一响应
- 返回 {answer, hit, sources, intent, retrievalTotal, fallback, fallbackReason, elapsedMs,
  contextApplied, rewrittenQuestion, contextFallback, contextReason};
  不写任何业务表, 不记检索日志(检索日志、命中次数、消息落库由阶段四 Java 编排负责)

边界:
- 本接口只读 MySQL 与 Chroma, 不产生任何写操作
- 空问题不在此重复校验: 多轮问答服务转交问答服务首步抛 ApiError("问答问题不能为空"),
  与检索接口"由服务层校验"的写法一致
- history 由服务层统一清洗(只留 role/content、单条截断 500 字、只留最近 10 条),
  接口层不再内联清洗, 规则只保留一份;
  不传 history 时追问判定直接短路, 单轮问答行为与单轮版本完全一致
"""
from fastapi import APIRouter  # FastAPI: 路由器

from core.deps import DbDep, LoginUserDep  # 项目内: 登录校验 + 请求级数据库会话依赖
from core.response import ajax_success_data  # 项目内: 统一成功响应(带 data)
from schemas.vo import ChatRequest  # 项目内: 问答请求体模型
from services.qa_context_service import answer_with_context  # 项目内: 多轮问答统一入口(清洗 + 追问改写 + 问答 + 上下文标记)

router = APIRouter(prefix="/ai", tags=["chat"])  # 模块路由器(多轮知识库问答)


@router.post("/chat")  # 完整路径 /ai/chat(需登录)
def chat_api(
    login_user: LoginUserDep,  # 登录校验(依赖注入只为拦截未登录, 业务不使用)
    db: DbDep,  # 请求级数据库会话(供意图清单只读加载与索引就绪检查)
    payload: ChatRequest,  # 请求体: question 必填, history/topK/scoreThreshold 可选
):
    """多轮知识库问答: 返回答案、来源、意图元数据与上下文改写标记(未命中返回固定话术, 交建单入口兜底)"""
    # ---------- 1. 多轮问答编排: 清洗 -> 追问改写 -> 意图 -> 召回 -> 生成(全部由服务层完成) ----------
    # answer_with_context 内部已处理: 历史清洗(单条 500 字、最近 10 条)、追问判定与改写、
    # 改写失败降级为原问题、空问题抛 ApiError、召回为空短路(不调用生成模型)、
    # 生成失败抽取式降级(fallback=true), 异常统一交全局异常处理器, 本接口不 try/except;
    # history 原样透传即可: 清洗只在服务层做一次, 接口层不再重复实现
    result = answer_with_context(db, payload.question, payload.history, payload.topK, payload.scoreThreshold)

    # ---------- 2. 响应: 原 8 个字段保持不变, 追加 4 个多轮上下文标记(向后兼容) ----------
    return ajax_success_data(  # 响应: {code, msg, data:{answer, hit, sources, intent, ...}}
        {
            "answer": result["answer"],  # 答案: 命中为模型生成或抽取式降级, 未命中为固定话术
            "hit": result["hit"],  # 是否命中: false 时展示兜底话术与建单入口
            "sources": result["sources"],  # 被引用的来源, rank 与答案中的 [编号] 一一对应
            "intent": result["intent"],  # 意图元数据(7 字段, 与意图接口返回一致)
            "retrievalTotal": result["retrievalTotal"],  # 召回条数(未命中为 0)
            "fallback": result["fallback"],  # 生成降级标记: 模型不可用时为 true
            "fallbackReason": result["fallbackReason"],  # 降级原因, 最多 200 字
            "elapsedMs": result["elapsedMs"],  # 全流程耗时(追问改写 + 意图识别 + 召回 + 生成)
            "contextApplied": result["contextApplied"],  # 是否结合历史改写: true 时 rewrittenQuestion 才有值
            "rewrittenQuestion": result["rewrittenQuestion"],  # 改写后的问题, 未改写为空串
            "contextFallback": result["contextFallback"],  # 改写降级标记: 改写模型不可用时为 true
            "contextReason": result["contextReason"],  # 改写说明或降级原因, 最多 200 字
        },
        msg="问答成功",
    )
