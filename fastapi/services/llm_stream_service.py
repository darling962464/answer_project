"""
对话模型流式客户端(DeepSeek OpenAI 兼容接口)

- chat_stream: 发一轮消息, 逐段 yield 增量文本(stream=true), 由调用方拼接全文
- 流式走纯文本, 不传 response_format(与 llm_service.chat_json 的 JSON 模式相反)
- 关闭思考模式降低生成延迟; 失败统一抛 ApiError(中文提示), 由调用方决定降级
"""
import json  # 标准库: 解析每个 SSE 分片的 JSON
from typing import Iterator  # 标准库: 生成器返回类型标注

import httpx  # 第三方: 流式调用 DeepSeek OpenAI 兼容接口

from core.config import settings  # 项目内: 配置(服务地址/Key/模型)
from core.exceptions import ApiError  # 项目内: 业务异常

# 单次请求超时(秒): 与 llm_service._TIMEOUT 同源, 修改需两处同步
_TIMEOUT = 30.0

# DeepSeek 官方错误码 -> 中文提示: 与 llm_service._ERRORS 同源, 修改需两处同步
_ERRORS = {
    400: "对话模型请求格式错误",
    401: "对话模型认证失败, 请检查 LLM_API_KEY 是否正确且有效",
    402: "对话模型账户余额不足, 请前往 DeepSeek 开放平台充值",
    422: "对话模型请求参数错误",
    429: "对话模型请求速率超限, 请稍后重试",
    500: "对话模型服务器故障, 请稍后重试",
    503: "对话模型服务器繁忙, 请稍后重试",
}


def chat_stream(messages: list[dict]) -> Iterator[str]:
    """发一轮对话, 逐段 yield 增量文本; 失败抛 ApiError 交调用方降级

    messages 为 OpenAI 格式([{"role": "system", "content": "..."}, ...]),
    流式只支持纯文本输出, 不要传 response_format(否则增量里会先出现 JSON 结构字符)。
    生成器惰性执行: 首次迭代才建立连接, 异常在迭代过程中抛出;
    yield 的每段只是本次新增片段, 完整回答由调用方按顺序拼接得到。
    流式中途失败不做重试(重发会产生重复/错乱文本), 由调用方决定降级方案。
    """
    # Key 校验: Key 只从 .env 读取, 为空时直接给出可操作的提示
    api_key = settings.llm_api_key.strip()  # 去掉首尾空白, 避免看起来配了实际是空串
    if not api_key:  # 未配置 Key 时直接提示, 避免发一个注定 401 的请求
        raise ApiError("未配置 LLM_API_KEY, 请在 fastapi/.env 中填入 DeepSeek API Key 后重启服务")

    # 组装请求地址与请求体(OpenAI 兼容格式)
    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"  # 兼容 base_url 末尾带斜杠
    payload = {  # 流式不传 response_format, 模型直接输出回答正文
        "model": settings.llm_model,  # 对话模型名称, 与同步客户端共用同一项配置
        "messages": messages,  # 完整上下文(系统提示词/历史/当前问题均由调用方组装)
        "stream": True,  # 逐段返回增量
        "thinking": {"type": "disabled"},  # 关闭思考模式, 降低生成延迟
    }

    # 建立流式连接并逐行解析 SSE, 底层异常统一在下方转换为 ApiError
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:  # 整轮共用一个客户端, 流式期间长连接
            with client.stream("POST", url, json=payload, headers={"Authorization": f"Bearer {api_key}"}) as response:
                # 状态码检查: 非 2xx 按官方错误码翻译, 未知码带 HTTP 状态便于排查
                if response.status_code >= 400:  # 按官方错误码翻译中文
                    raise ApiError(_ERRORS.get(response.status_code, f"对话模型调用失败(HTTP {response.status_code})"))
                # 逐行读取 SSE: 每行形如 "data: {json}", 事件之间以空行分隔
                for line in response.iter_lines():  # 逐行读取 SSE 流
                    if not line.startswith("data:"):  # 跳过空行与注释行(: 开头)
                        continue
                    data = line[len("data:"):].strip()  # 去掉 "data:" 前缀
                    if data == "[DONE]":  # 官方结束标记
                        break
                    if not data:  # 空数据行
                        continue
                    # 解析单个分片: 只取 choices[0].delta.content, usage 等其余字段忽略
                    chunk = json.loads(data)  # 单个分片
                    if not chunk["choices"]:  # 末尾可能只有 usage 而没有 choices, 直接跳过
                        continue
                    text = str(chunk["choices"][0]["delta"]["content"] or "")  # delta.content 可能为 None
                    if text:  # 只转发非空增量
                        yield text  # 交给调用方拼接与转发, 本函数不保存全文
    # 异常统一转换(文案与 llm_service 保持一致), 由调用方决定降级
    except httpx.TimeoutException:  # 超时与连接失败分开提示, 便于定位网络/服务问题
        raise ApiError(f"对话模型响应超时({int(_TIMEOUT)} 秒), 请稍后重试")  # 转业务异常, 不泄漏 httpx 细节
    except httpx.RequestError:  # 域名解析失败/拒绝连接等
        raise ApiError(f"无法连接对话模型服务, 请检查网络或 LLM_BASE_URL(当前: {settings.llm_base_url})")
    except (KeyError, IndexError, TypeError, ValueError):  # 响应结构异常或分片不是 JSON
        raise ApiError("对话模型返回结构异常, 请稍后重试")  # ValueError 含 json 解析失败
