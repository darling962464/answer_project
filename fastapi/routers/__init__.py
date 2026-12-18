"""
路由聚合注册

新增业务模块(如 student)时: 在 routers/ 下新建模块文件, 然后只在下方 ALL_ROUTERS
列表中追加一行 import 与一项注册即可, main.py 无需改动。
"""
from routers import chat, chat_stream, index, intent, knowledge, retrieval, sync  # 项目内: 各模块路由

# 全部模块路由器(按注册顺序排列; 新增模块在此追加)
ALL_ROUTERS = [
    index.router,  # 首页(公开)
    knowledge.router,  # 知识文档解析切分(需登录)
    retrieval.router,  # 知识检索(需登录)
    sync.router,  # 知识同步(需登录)
    intent.router,  # 意图识别(需登录)
    chat.router,  # 知识库问答(需登录)
    chat_stream.router,  # 知识库问答流式(需登录)
]
