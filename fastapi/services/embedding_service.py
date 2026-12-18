"""
向量化服务(百炼 Embedding)

把文本交给百炼 OpenAI 兼容接口换取向量, 供索引构建与知识检索共用:
- embed_texts: 批量向量化, 按 EMBEDDING_BATCH_SIZE 分批请求, 返回顺序与输入一致
- embed_texts_with_usage: 同上, 额外返回 token 用量(自测与成本观测)
- embed_query: 单条问题向量化(检索入口), 复用批量实现

只做 HTTP 调用与结果校验, 不读写数据库; 维度由模型决定(默认 1024),
同一 Chroma collection 内维度必须一致, 换模型或改维度需重建索引。
任何失败统一抛 ApiError(中文提示), 由全局异常处理器返回 500。
"""
import httpx  # 第三方: 调用百炼 OpenAI 兼容接口

from core.config import settings  # 项目内: 配置(服务地址/Key/模型/批量大小)
from core.exceptions import ApiError  # 项目内: 业务异常

# 单次请求超时(秒): 向量接口通常 1-2 秒返回, 30 秒兜底网络抖动
_TIMEOUT = 30.0


def embed_texts(texts: list[str]) -> list[list[float]]:
    """批量文本向量化, 返回与输入顺序一致的向量列表"""
    vectors, _ = embed_texts_with_usage(texts)  # 复用带用量的实现, 对外不透出 usage
    return vectors


def embed_query(text: str) -> list[float]:
    """单条问题向量化(检索时取问题向量), 复用批量实现"""
    vectors = embed_texts([text])  # 单条即一批
    if not vectors:  # 空文本已被 embed_texts 拦截, 此处仅防御
        raise ApiError("检索问题不能为空")
    return vectors[0]


def embed_texts_with_usage(texts: list[str]) -> tuple[list[list[float]], dict]:
    """批量文本向量化, 返回 (向量列表, token 用量汇总)

    usage: {"promptTokens": 输入 token 合计, "totalTokens": 总 token 合计}。
    空列表返回 ([], 零用量); 存在空白文本或未配置 Key 时抛 ApiError。
    """
    if not texts:  # 无文本无需请求
        return [], {"promptTokens": 0, "totalTokens": 0}

    cleaned = [text.strip() for text in texts]  # 去首尾空白(百炼不接受纯空白文本)
    if any(not text for text in cleaned):  # 空串/纯空白直接拦截
        raise ApiError("待向量化文本不能为空")

    api_key = settings.embedding_api_key.strip()  # Key 只从 .env 读取
    if not api_key:  # 未配置 Key 时给出明确指引, 避免发一个注定 401 的请求
        raise ApiError("未配置 EMBEDDING_API_KEY, 请在 fastapi/.env 中填入百炼 API Key 后重启服务")

    batch_size = max(1, settings.embedding_batch_size)  # 批次大小下限 1(防止非法配置)
    vectors: list[list[float]] = []  # 全部向量(按输入顺序)
    dimension = 0  # 向量维度: 首批确定, 后续批次必须一致
    prompt_tokens = 0  # 输入 token 合计
    total_tokens = 0  # 总 token 合计

    with httpx.Client(timeout=_TIMEOUT) as client:  # 复用连接, 减少多次分批的握手开销
        for start in range(0, len(cleaned), batch_size):  # 逐批请求
            batch = cleaned[start:start + batch_size]
            batch_vectors, batch_usage = _request_embeddings(client, batch, api_key)

            batch_dimension = len(batch_vectors[0])  # 批内已校验等长, 取首条即可
            if not dimension:  # 首批确定维度
                dimension = batch_dimension
            elif batch_dimension != dimension:  # 跨批维度漂移(换模型/代理返回异常)
                raise ApiError(
                    f"向量维度不一致(首批 {dimension} 维, 本批 {batch_dimension} 维), "
                    "请确认未切换 EMBEDDING_MODEL, 切换后需重建索引"
                )

            vectors.extend(batch_vectors)
            prompt_tokens += int(batch_usage.get("prompt_tokens") or 0)  # 兼容上游缺省
            total_tokens += int(batch_usage.get("total_tokens") or 0)

    return vectors, {"promptTokens": prompt_tokens, "totalTokens": total_tokens}


def _request_embeddings(client: httpx.Client, batch: list[str], api_key: str) -> tuple[list[list[float]], dict]:
    """请求单批向量, 返回 (按输入顺序还原的向量, usage)"""
    url = f"{settings.embedding_base_url.rstrip('/')}/embeddings"  # 兼容 base_url 末尾带斜杠
    payload = {  # 请求体: 不传 dimensions, 用模型默认维度
        "model": settings.embedding_model,
        "input": batch,
        "encoding_format": "float",  # 显式要求浮点数组(部分兼容服务默认返回 base64)
    }
    headers = {"Authorization": f"Bearer {api_key}"}  # 百炼鉴权: Bearer + API Key

    try:
        response = client.post(url, json=payload, headers=headers)
    except httpx.TimeoutException:  # 超时与连接失败分开提示, 便于定位网络/服务问题
        raise ApiError(f"向量服务响应超时({int(_TIMEOUT)} 秒), 请稍后重试")
    except httpx.RequestError:  # 域名解析失败/拒绝连接等
        raise ApiError(f"无法连接向量服务, 请检查网络或 EMBEDDING_BASE_URL(当前: {settings.embedding_base_url})")

    if response.status_code >= 400:  # 统一解析上游错误并翻译为中文
        raise ApiError(_error_message(response))

    try:
        body = response.json()
    except ValueError:  # 代理返回 HTML 等非 JSON 内容
        raise ApiError(f"向量服务返回非 JSON 内容(HTTP {response.status_code})")

    vectors = _ordered_vectors(body, len(batch))  # 按 index 还原输入顺序并校验
    usage = body.get("usage") if isinstance(body, dict) else None  # 上游可能不给 usage
    return vectors, usage if isinstance(usage, dict) else {}


def _ordered_vectors(body, expected: int) -> list[list[float]]:
    """按 data[].index 还原输入顺序, 并校验条数与维度"""
    items = body.get("data") if isinstance(body, dict) else None  # 兼容式取 data
    if not isinstance(items, list) or len(items) != expected:  # 条数不符说明响应不完整
        raise ApiError(f"向量服务返回条数与请求不一致(请求 {expected} 条)")

    ordered: list[list[float] | None] = [None] * expected  # 下标即输入位置
    for item in items:
        index = item.get("index") if isinstance(item, dict) else None
        embedding = item.get("embedding") if isinstance(item, dict) else None
        if not isinstance(index, int) or not 0 <= index < expected or ordered[index] is not None:  # 缺失/越界/重复
            raise ApiError("向量服务返回的 index 非法")
        if not isinstance(embedding, list) or not embedding:  # 空向量无法参与相似度计算
            raise ApiError("向量服务返回了空向量")
        ordered[index] = embedding

    vectors = [v for v in ordered if v is not None]  # index 校验已覆盖全部位置
    lengths = {len(v) for v in vectors}  # 批内维度集合
    if len(lengths) != 1:  # 批内维度不一致
        raise ApiError(f"向量服务返回的向量维度不一致({sorted(lengths)}), 请确认 EMBEDDING_MODEL 是否稳定")
    return vectors


def _error_message(response: httpx.Response) -> str:
    """把上游错误响应翻译为中文提示(尽量带上游 message 便于排查)"""
    code, message = _upstream_error(response)  # 百炼常见结构: {"error": {"code", "message"}}

    if response.status_code in (401, 403):  # Key 无效/无权限
        return "向量服务鉴权失败, 请检查 EMBEDDING_API_KEY 是否正确且有效"
    if response.status_code == 404:  # 地址或模型名不对
        return "向量服务地址或模型不存在, 请检查 EMBEDDING_BASE_URL 与 EMBEDDING_MODEL"
    if response.status_code == 429 or code.lower() in ("arrearage", "insufficient_quota", "throttling"):  # 欠费/限流
        return "向量服务额度不足或调用频率超限, 请检查百炼账户余额与限流"

    detail = f": {message}" if message else ""  # 上游原文附加在末尾, 无则省略
    return f"向量服务调用失败(HTTP {response.status_code}){detail}"


def _upstream_error(response: httpx.Response) -> tuple[str, str]:
    """解析上游错误体, 兼容 {"error": {code, message}} 与 {"code", "message"} 两种结构"""
    try:
        body = response.json()
    except ValueError:
        return "", ""  # 非 JSON 错误体(网关 HTML 等)交给状态码兜底
    if not isinstance(body, dict):
        return "", ""
    error = body.get("error")
    if isinstance(error, dict):  # OpenAI / 百炼兼容格式
        return str(error.get("code") or ""), str(error.get("message") or "")
    return str(body.get("code") or ""), str(body.get("message") or "")
