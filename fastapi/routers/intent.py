"""
意图识别接口

POST /ai/intent/recognize
- 接收 JSON 请求体(question/history/threshold), 需登录
- 复用 intent_fallback_service.recognize_with_fallback(): 模型结构化识别优先, 失败自动关键词降级
- 返回意图编码/名称/置信度/情绪/紧急度/判断依据/降级标记与耗时;
  不写任何业务表, 不记日志(检索日志与意图落库由阶段三 Java 编排负责)
"""
import time  # 标准库: 识别耗时统计(elapsedMs)

from fastapi import APIRouter  # FastAPI: 路由器

from core.deps import DbDep, LoginUserDep  # 项目内: 登录校验 + 请求级数据库会话依赖
from core.exceptions import ApiError  # 项目内: 业务异常(问题为空)
from core.response import ajax_success_data  # 项目内: 统一成功响应(带 data)
from schemas.vo import IntentRecognizeRequest  # 项目内: 意图识别请求体模型
from services.intent_fallback_service import recognize_with_fallback  # 项目内: 模型识别 + 关键词降级统一入口

router = APIRouter(prefix="/ai/intent", tags=["intent"])  # 模块路由器(意图识别)

_HISTORY_MAX_ITEMS = 10  # 历史消息最多保留条数(超出只留最近 10 条, 控制提示词长度)
_HISTORY_MAX_CHARS = 500  # 单条历史内容最大字符数(超长截断, 防止撑大提示词)


@router.post("/recognize")  # 完整路径 /ai/intent/recognize(需登录)
def recognize_intent_api(
    login_user: LoginUserDep,  # 登录校验(依赖注入只为拦截未登录, 业务不使用)
    db: DbDep,  # 请求级数据库会话(供意图清单只读加载与降级打分)
    payload: IntentRecognizeRequest,  # 请求体: question 必填, history/threshold 可选
):
    """识别客户问题的意图、情绪与紧急程度(模型不可用时自动关键词降级, 仍返回 200)"""
    # ---------- 1. 问题校验: 去空白后不能为空 ----------
    question = (payload.question or "").strip()  # 去首尾空白
    if not question:  # 纯空白问题没有识别价值, 直接报业务错误
        raise ApiError("识别问题不能为空")

    # ---------- 2. 历史清洗: 只取 role/content 并截断超长内容 ----------
    # 前端不传 history(默认空列表), 多轮上下文直接复用本参数;
    # role 白名单与空内容过滤在识别服务内还会再做一次, 此处先降体积
    history: list[dict] = []  # 清洗后的历史对话
    for item in payload.history or []:  # history 允许为 None
        if not isinstance(item, dict):  # 防御: 非字典元素(如纯字符串)直接跳过
            continue
        content = str(item.get("content") or "").strip()  # 只取 content
        if not content:  # 空内容不保留: 空 assistant 轮次会让模型误以为上一轮没有回答
            continue
        history.append({"role": item.get("role"), "content": content[:_HISTORY_MAX_CHARS]})  # 单条截断 500 字
    history = history[-_HISTORY_MAX_ITEMS:]  # 只保留最近 10 条, 控制提示词长度

    # ---------- 3. 识别: 模型优先, 失败自动关键词降级 ----------
    start = time.perf_counter()  # 计时起点: 含模型调用与可能的降级打分
    # recognize_with_fallback 不向上抛 ApiError: 未配置 Key/超时/空内容/非法 JSON/上游报错均降级,
    # 接口仍返回 200, 降级只体现在 fallback 与 reason 字段, 不阻断后续问答
    result = recognize_with_fallback(db, question, history, payload.threshold)
    elapsed_ms = int((time.perf_counter() - start) * 1000)  # 识别总耗时(毫秒)

    # ---------- 4. 响应: 规划约定的 8 个字段 ----------
    return ajax_success_data(  # 响应: {code, msg, data:{intentCode, ..., fallback, elapsedMs}}
        {
            "intentCode": result["intentCode"],  # 意图编码, unknown 表示未识别
            "intentName": result["intentName"],  # 意图名称, 展示用
            "confidence": result["confidence"],  # 置信度 0~1
            "emotion": result["emotion"],  # 情绪: positive/neutral/negative
            "urgency": result["urgency"],  # 紧急度: high/medium/low
            "reason": result["reason"],  # 判断依据或降级说明, 最多 200 字
            "fallback": result["fallback"],  # 是否走了关键词降级
            "elapsedMs": elapsed_ms,  # 识别耗时(含降级打分)
        },
        msg="识别成功",
    )
