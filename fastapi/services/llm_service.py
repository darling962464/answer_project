"""
对话模型客户端(DeepSeek OpenAI 兼容接口)

- chat_json: 发一轮消息并要求返回 JSON 对象, 返回解析后的 dict
- 关闭思考模式降低识别延迟; 非思考模式 temperature 恒为 1.0 且传入被忽略, 不传 temperature 与 max_tokens
- 内容为空(JSON 模式失败时非 JSON 内容会被替换为空格)重试一次, 仍为空抛 ApiError
- 失败统一抛 ApiError(中文提示), 由调用方决定降级, 或由全局异常处理器返回 500
"""
import json  # 标准库: 解析模型返回的 JSON 字符串

import httpx  # 第三方: 调用 DeepSeek OpenAI 兼容接口

from core.config import settings  # 项目内: 配置(服务地址/Key/模型)
from core.exceptions import ApiError  # 项目内: 业务异常

# 单次请求超时(秒): 与向量化服务保持一致
_TIMEOUT = 30.0

# DeepSeek 官方错误码 -> 中文提示
_ERRORS = {
    400: "对话模型请求格式错误",
    401: "对话模型认证失败, 请检查 LLM_API_KEY 是否正确且有效",
    402: "对话模型账户余额不足, 请前往 DeepSeek 开放平台充值",
    422: "对话模型请求参数错误",
    429: "对话模型请求速率超限, 请稍后重试",
    500: "对话模型服务器故障, 请稍后重试",
    503: "对话模型服务器繁忙, 请稍后重试",
}


def chat_json(messages: list[dict]) -> dict:
    """发一轮对话并要求返回 JSON 对象; 空内容重试一次, 失败抛 ApiError 交调用方降级

    messages 为 OpenAI 格式([{"role": "system", "content": "..."}, ...]),
    系统提示词内需出现 json 字样并给出目标结构示例(官方 JSON 模式要求)。
    """
    api_key = settings.llm_api_key.strip()  # Key 只从 .env 读取
    if not api_key:  # 未配置 Key 时直接提示, 避免发一个注定 401 的请求
        raise ApiError("未配置 LLM_API_KEY, 请在 fastapi/.env 中填入 DeepSeek API Key 后重启服务")

    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"  # 兼容 base_url 末尾带斜杠
    payload = {  # 非思考模式下 temperature 恒为 1.0 且传入被忽略, 因此不传
        "model": settings.llm_model,
        "messages": messages,
        "response_format": {"type": "json_object"},  # 官方 JSON 模式: 只输出 JSON 对象
        "thinking": {"type": "disabled"},  # 关闭思考模式, 降低识别延迟
    }
    content = ""  # 模型返回的回答原文

    try:
        with httpx.Client(timeout=_TIMEOUT) as client:  # 复用连接, 重试无需重新握手
            for _ in range(2):  # 最多两次: 首次 + 空内容重试
                response = client.post(url, json=payload, headers={"Authorization": f"Bearer {api_key}"})
                if response.status_code >= 400:  # 按官方错误码翻译中文
                    raise ApiError(_ERRORS.get(response.status_code, f"对话模型调用失败(HTTP {response.status_code})"))
                content = str(response.json()["choices"][0]["message"]["content"] or "")
                if content.strip():  # 拿到非空内容即结束重试
                    break
    except httpx.TimeoutException:  # 超时与连接失败分开提示, 便于定位网络/服务问题
        raise ApiError(f"对话模型响应超时({int(_TIMEOUT)} 秒), 请稍后重试")
    except httpx.RequestError:  # 域名解析失败/拒绝连接等
        raise ApiError(f"无法连接对话模型服务, 请检查网络或 LLM_BASE_URL(当前: {settings.llm_base_url})")
    except (KeyError, IndexError, TypeError, ValueError):  # 响应结构异常或非 JSON 内容
        raise ApiError("对话模型返回结构异常, 请稍后重试")

    if not content.strip():  # 重试后仍为空, 交给调用方降级
        raise ApiError("对话模型返回内容为空, 请稍后重试")

    start, end = content.find("{"), content.rfind("}")  # 兼容模型在 JSON 前后附带说明文字
    text = content[start:end + 1] if start != -1 and end > start else content
    try:
        result = json.loads(text)  # 不裸调: 解析失败转业务异常
    except ValueError:
        raise ApiError("对话模型返回内容不是合法 JSON")
    if not isinstance(result, dict):  # 数组/数字都不满足结构化输出约定
        raise ApiError("对话模型返回内容不是 JSON 对象")
    return result
