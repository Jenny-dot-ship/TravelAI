from pathlib import Path
from io import BytesIO

import pymupdf

from docx import Document


# =====================================================
# 1. 支持的文件类型
# =====================================================

SUPPORTED_EXTENSIONS = {
    ".txt",
    ".md",
    ".pdf",
    ".docx",
}


# =====================================================
# 2. TXT及Markdown解析
# =====================================================

def parse_text(content: bytes) -> list[dict]:

    for encoding in ["utf-8-sig", "gb18030"]:

        try:

            text = content.decode(encoding)

            return [
                {
                    "page_number": None,
                    "content": text,
                }
            ]

        except UnicodeDecodeError:
            continue

    raise ValueError("无法识别文本文件编码")


# =====================================================
# 3. PDF文档解析
# =====================================================

def parse_pdf(content: bytes) -> list[dict]:

    pages = []

    with pymupdf.open(
        stream=content,
        filetype="pdf",
    ) as document:

        for index, page in enumerate(
            document,
            start=1,
        ):

            text = page.get_text(
                "text",
                sort=True,
            )

            if text.strip():

                pages.append({
                    "page_number": index,
                    "content": text,
                })

    if not pages:

        raise ValueError(
            "PDF没有可提取文本，扫描件需要OCR处理"
        )

    return pages


# =====================================================
# 4. Word文档解析
# =====================================================

def parse_docx(content: bytes) -> list[dict]:

    document = Document(
        BytesIO(content)
    )

    texts = []

    # 读取普通段落
    for paragraph in document.paragraphs:

        if paragraph.text.strip():

            texts.append(
                paragraph.text.strip()
            )

    # 读取Word表格
    for table in document.tables:

        for row in table.rows:

            values = [
                cell.text.strip()
                for cell in row.cells
            ]

            if any(values):

                texts.append(
                    " | ".join(values)
                )

    return [
        {
            "page_number": None,
            "content": "\n\n".join(texts),
        }
    ]


# =====================================================
# 5. 统一文档解析入口
# =====================================================

def parse_document(
    file_path: Path,
    content: bytes,
) -> list[dict]:

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:

        raise ValueError(
            f"不支持的文件类型：{extension}"
        )

    if extension in {".txt", ".md"}:

        pages = parse_text(content)

    elif extension == ".pdf":

        pages = parse_pdf(content)

    else:

        pages = parse_docx(content)

    valid_pages = [
        page
        for page in pages
        if page["content"].strip()
    ]

    if not valid_pages:

        raise ValueError("文档没有有效文本内容")

    return valid_pages