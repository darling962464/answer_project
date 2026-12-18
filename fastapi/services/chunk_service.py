"""
文本切分服务

把文档解析后的纯文本切成知识块, 供索引构建与知识检索使用:
- 先按空行拆段落, 段落累计接近 CHUNK_SIZE 时成块
- 单段超长按句号/问号/感叹号等句末标点切句, 句子仍超长按字符窗口硬切
- 相邻块保留 CHUNK_OVERLAP 个字符重叠, 块序号从 1 开始

纯内存操作, 不读写数据库; 块长不超过 CHUNK_SIZE(仅极端边界会压缩重叠长度)。
切分与文档解析相互独立, 由调用方按 parse_document -> split_text 串联。
"""
import re  # 标准库: 正则(空行拆段落/句末标点切句)

from core.config import settings  # 项目内: 配置(CHUNK_SIZE / CHUNK_OVERLAP)

# 句末标点: 中文句号/问号/感叹号/分号 + 英文对应符号(在其后切开, 标点保留在句尾)
_SENTENCE_BOUNDARY = re.compile(r"(?<=[。！？；!?;])")


def split_text(text: str) -> list[dict]:
    """把文本切成知识块

    返回 [{chunkIndex, content, charCount}]: 块序号从 1 开始, charCount 为块字符数。
    空文本/全空白返回空列表, 空块不产出。
    """
    size = max(1, settings.chunk_size)  # 切分块目标长度(下限 1, 防止非法配置)
    overlap = min(max(settings.chunk_overlap, 0), size - 1)  # 重叠量限制在 [0, 块长-1](否则块无法递进)
    units = _split_units(text, size)  # 先拆成连续、不重叠、长度不超过 size 的片段

    contents: list[str] = []  # 切分结果(尚未编号)
    current = ""  # 当前正在拼装的块
    for unit in units:
        if current and len(current) + len(unit) > size:  # 装入后超长 -> 当前块先定稿
            contents.append(current)
            current = current[-overlap:] if overlap else ""  # 新块以上一块末尾作为重叠开头
            if current and len(current) + len(unit) > size:  # 重叠后仍装不下(片段接近整块长)
                current = current[len(current) + len(unit) - size:]  # 截短重叠, 保证块长不超 size
        current += unit  # 片段拼入当前块
    if current:  # 收尾: 最后一块
        contents.append(current)

    return [  # 统一编号; 空白块过滤掉
        {"chunkIndex": index, "content": content, "charCount": len(content)}
        for index, content in enumerate((c for c in contents if c.strip()), start=1)
    ]


def _split_units(text: str, size: int) -> list[str]:
    """把文本拆成连续、不重叠、长度不超过 size 的片段

    优先按空行拆段落; 段落超长按句末标点拆句; 句子仍超长按字符窗口硬切。
    空白片段全部丢弃。
    """
    units: list[str] = []  # 片段结果
    for paragraph in re.split(r"\n\s*\n", text):  # 空行(含纯空白行)为段落分隔
        paragraph = paragraph.strip()  # 去掉首尾空白
        if not paragraph:  # 空段落跳过
            continue
        if len(paragraph) <= size:  # 未超长: 整段作为一个片段
            units.append(paragraph)
            continue
        for sentence in _split_sentences(paragraph):  # 超长段落: 先按句末标点拆句
            if len(sentence) <= size:  # 单句未超长
                units.append(sentence)
            else:  # 单句仍超长: 字符窗口硬切兜底
                units.extend(_hard_split(sentence, size))
    return units


def _split_sentences(paragraph: str) -> list[str]:
    """按句末标点切分段落, 标点保留在句尾, 空句跳过"""
    sentences: list[str] = []  # 句子结果
    for part in _SENTENCE_BOUNDARY.split(paragraph):  # 在句末标点之后切开
        part = part.strip()  # 去掉换行/空格等首尾空白
        if part:  # 连续标点产生的空句跳过
            sentences.append(part)
    return sentences


def _hard_split(sentence: str, size: int) -> list[str]:
    """按字符窗口硬切超长句子(整句没有可切分的标点时兜底)"""
    return [sentence[i:i + size] for i in range(0, len(sentence), size)]  # 每 size 个字符切一片
