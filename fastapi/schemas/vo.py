"""
视图对象（登录用户身份、用户信息快照与接口请求体）

字段名直接使用 camelCase, 与前端交互的 JSON 键保持一致。
createTime 为 'yyyy-MM-dd HH:mm:ss' 字符串。
可空写法: X | None 只表示值可为 null, 必须再配 = None 才能让字段整体省略。
"""

from pydantic import BaseModel, ConfigDict, Field  # 第三方: 模型基类/模型配置/字段声明


class UserSnapshot(BaseModel):
    """用户信息快照: 存放在 token 的 user_key 声明中"""
    model_config = ConfigDict(extra="ignore")  # 忽略多余字段(保证旧 token 兼容)

    userId: int | None = None  # 用户ID
    userName: str | None = None  # 用户名
    sex: int | None = None  # 性别
    avatar: str | None = None  # 头像 URL
    createTime: str | None = None  # 创建时间('yyyy-MM-dd HH:mm:ss' 字符串)
    roleId: int | None = None  # 角色 ID
    roleName: str | None = None  # 角色名称


class LoginUser(BaseModel):
    """登录用户身份, extra=ignore 忽略声明中的多余字段"""
    model_config = ConfigDict(extra="ignore")  # 忽略声明中多余字段(保证旧 token 兼容)

    userId: int | None = None  # 用户ID
    loginTime: int | None = None  # 登录时间(毫秒时间戳, 签发 token 时写入)
    expireTime: int | None = None  # 过期时间(毫秒时间戳, 签发 token 时写入)
    user: UserSnapshot | None = None  # 用户信息快照


class KnowledgeSearchRequest(BaseModel):
    """知识检索请求体: POST /ai/knowledge/search"""
    model_config = ConfigDict(extra="ignore")  # 忽略未声明字段(前端多传不影响)

    question: str = Field(..., description="检索问题(必填)")  # 必填; 去空白后为空由 retrieve 报错
    topK: int | None = Field(None, description="返回条数, 不传取 RETRIEVAL_TOP_K, 有效范围 1~50")  # 越界值由 retrieve 裁剪
    scoreThreshold: float | None = Field(None, description="相似度阈值, 不传取 RETRIEVAL_SCORE_THRESHOLD, 范围 0~1")  # 同上
    sourceType: str | None = Field(None, description="来源类型: faq / chunk, 不传表示全部")  # 可选过滤


class IntentRecognizeRequest(BaseModel):
    """意图识别请求体: POST /ai/intent/recognize"""
    model_config = ConfigDict(extra="ignore")  # 忽略未声明字段(前端多传不影响)

    question: str = Field(..., description="客户问题(必填)")  # 必填; 去空白后为空由接口报错
    history: list[dict] | None = Field(None, description="多轮上下文(为后续多轮会话预留), 每条只取 role/content, 不传视为空列表")  # 可选
    threshold: float | None = Field(None, description="置信度阈值, 不传取 INTENT_CONFIDENCE_THRESHOLD, 越界值由识别服务裁剪到 0~1")  # 可选


class ChatRequest(BaseModel):
    """知识库问答请求体: POST /ai/chat"""
    model_config = ConfigDict(extra="ignore")  # 忽略未声明字段(前端多传不影响)

    question: str = Field(..., description="客户问题(必填)")  # 必填; 去空白后为空由问答服务报错
    history: list[dict] | None = Field(None, description="多轮上下文(为后续多轮会话预留), 每条只取 role/content, 不传视为空列表")  # 可选; 清洗在接口层完成
    topK: int | None = Field(None, description="返回条数, 不传取 RETRIEVAL_TOP_K, 越界值由 retrieve 裁剪")  # 可选
    scoreThreshold: float | None = Field(None, description="相似度阈值, 不传取 RETRIEVAL_SCORE_THRESHOLD, 越界值由 retrieve 裁剪")  # 可选
