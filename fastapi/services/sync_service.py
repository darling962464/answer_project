"""
知识同步服务(索引状态查询)

职责: 只读查询本地 Chroma 索引的构建状态, 供两处复用:
- 知识同步页: 展示"已同步/待同步/失败"的原始依据(是否构建、条数、语料指纹)
- Java 侧: 把索引指纹与 MySQL 语料指纹逐键比对, 判断索引是否落后于知识库

设计约束:
- 不触发构建: 只读取集合元数据, 索引缺失时如实返回 built=False, 由调用方决定是否重建
- 不写任何数据: 既不写 MySQL 业务表, 也不修改 Chroma 集合
- 存在性判定看"集合是否存在"而非 count>0: 空库成功构建后 metadata 指纹已落库,
  需要能表达"空知识库也已同步"; 反之中途失败留下的集合没有指纹(fingerprint={}),
  Java 侧比对必然不一致, 自然落到"待同步"

与 vector_index_service 的关系: 复用其 get_collection() 公开函数取集合,
不改动索引构建逻辑, 保持本文件职责单一。
"""
from services.vector_index_service import get_collection  # 项目内: 取已建集合(不存在返回 None)


def index_status() -> dict:
    """返回索引状态 {built, itemCount, fingerprint}(只读, 不触发构建)

    - built: 集合是否存在; 空库构建成功同样为 True
    - itemCount: 集合内累计向量条数
    - fingerprint: 上次构建成功落库的语料指纹; 集合刚创建未完成写入时为空字典
    """
    collection = get_collection()  # 集合从未构建过时为 None
    if collection is None:  # 索引尚未构建
        return {
            "built": False,  # 明确告知调用方"没有索引", 由调用方决定是否重建
            "itemCount": 0,  # 无索引即 0 条
            "fingerprint": {},  # 无指纹可比对
        }
    return {
        "built": True,  # 集合存在(哪怕为空)即视为构建过, 空库也要能表达"已同步"
        "itemCount": collection.count(),  # 集合内向量条数(空库为 0)
        "fingerprint": collection.metadata or {},  # 指纹未落库(构建中途失败)时给空字典
    }
