"""
文档解析服务

按文件后缀分发解析, 统一返回归一化后的纯文本:
- PDF: pypdf 逐页提取文本后合并
- DOCX: python-docx 读取段落与表格文本
- TXT/MD: 依次尝试 utf-8 / gb18030 解码

纯内存操作, 只解析不落库; 解析结果供后续文本切分与索引构建使用。
无文本可提取或解析失败时抛 ApiError, 由全局异常处理器统一返回 500。
"""
import io  # 标准库: 内存字节流(把上传内容直接交给解析库, 免落临时文件)
from pathlib import Path  # 标准库: 文件名后缀解析

from docx import Document as DocxDocument  # 第三方: Word 文档读取
from pypdf import PasswordType, PdfReader  # 第三方: PDF 文本提取/解密状态

from core.exceptions import ApiError  # 项目内: 业务异常

# 支持解析的文件后缀(不支持旧版 .doc)
SUPPORTED_EXTS = {".pdf", ".docx", ".txt", ".md"}

# 文本类文件依次尝试的编码: 先 utf-8(兼容性最好), 失败再 gb18030(覆盖 GBK/GB2312 中文文件)
_TEXT_ENCODINGS = ("utf-8", "gb18030")


def parse_document(content: bytes, file_name: str) -> str:
    """按文件后缀解析文档, 返回归一化后的纯文本

    content: 文件原始字节; file_name: 原始文件名(仅用于取后缀)。
    不支持的后缀、解析失败、无文本可提取时抛 ApiError。
    """
    suffix = Path(file_name).suffix.lower()  # 统一小写, 兼容 .PDF/.Docx 等大小写混写
    try:
        if suffix == ".pdf":  # PDF: 逐页抽取文本
            text = _parse_pdf(content)
        elif suffix == ".docx":  # Word: 段落 + 表格
            text = _parse_docx(content)
        elif suffix in (".txt", ".md"):  # 纯文本: 按编码依次尝试解码
            text = _parse_text(content)
        else:  # 不支持的类型(含旧版 .doc)直接拒绝
            raise ApiError(f"不支持的文件类型: {suffix or '未知'}")
    except ApiError:  # 业务异常原样上抛(全局处理器统一返回 500)
        raise
    except Exception as e:  # 解析库底层异常(文件损坏/格式非法等)转业务异常
        raise ApiError(f"文档解析失败: {e}")

    text = _normalize_blank(text)  # 空白归一化: 去多余空行与行首尾空白
    if not text:  # 扫描件 PDF/空文件等提取不到文本的情况
        raise ApiError("文档未提取到文本, 可能为扫描件或空文件")
    return text


def _parse_pdf(content: bytes) -> str:
    """逐页提取 PDF 文本并合并"""
    reader = PdfReader(io.BytesIO(content))  # 从内存字节流读取, 不落临时文件
    if reader.is_encrypted:  # 加密 PDF: 先尝试空密码(常见"仅限制编辑"的文档)
        if reader.decrypt("") == PasswordType.NOT_DECRYPTED:  # 空密码解密失败
            raise ApiError("PDF 已加密, 无法解析")
    pages = [page.extract_text() or "" for page in reader.pages]  # 空页按空串处理, 避免 None
    return "\n".join(pages)  # 页与页之间用换行分隔


def _parse_docx(content: bytes) -> str:
    """读取 Word 文档的段落与表格文本"""
    document = DocxDocument(io.BytesIO(content))  # 从内存字节流打开
    parts = [p.text for p in document.paragraphs]  # 段落文本(含标题)
    for table in document.tables:  # 表格: 逐行拼接单元格
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]  # 逐个单元格去首尾空白
            if any(cells):  # 整行为空的跳过
                parts.append(" ".join(cells))  # 一行表格输出为一行文本, 单元格用空格分隔
    return "\n".join(parts)


def _parse_text(content: bytes) -> str:
    """按 utf-8 -> gb18030 依次尝试解码文本文件"""
    for encoding in _TEXT_ENCODINGS:
        try:
            return content.decode(encoding)  # 命中编码立即返回
        except UnicodeDecodeError:
            continue  # 当前编码不匹配, 尝试下一个
    raise ApiError("文本文件解码失败, 请确认文件编码")


def _normalize_blank(text: str) -> str:
    """空白归一化

    统一换行符 -> 逐行去掉首尾空白 -> 连续空行合并为一个 -> 去掉首尾空行。
    保留段落间的单个空行, 供后续按段落聚合切分。
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")  # 统一换行符后按行拆分
    normalized: list[str] = []  # 归一化后的行
    for line in lines:
        line = line.strip()  # 去掉行首尾空白(空格/制表符等)
        if not line and (not normalized or normalized[-1] == ""):  # 空行且前一行为空(或列表为空)则跳过
            continue
        normalized.append(line)  # 有效行或段落间首个空行写入
    while normalized and normalized[-1] == "":  # 去掉末尾空行
        normalized.pop()
    return "\n".join(normalized)  # 行间用换行符重连
