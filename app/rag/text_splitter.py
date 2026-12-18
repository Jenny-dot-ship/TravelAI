import re

from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
)


# =====================================================
# 1. 文本切分参数
# =====================================================

CHUNK_SIZE = 400

CHUNK_OVERLAP = 60


# =====================================================
# 2. 初始化递归文本切分器
# =====================================================

text_splitter = RecursiveCharacterTextSplitter(

    chunk_size=CHUNK_SIZE,

    chunk_overlap=CHUNK_OVERLAP,

    length_function=len,

    separators=[
        "\n\n",
        "\n",
        "。",
        "！",
        "？",
        "；",
        "，",
        " ",
        "",
    ],

    keep_separator="end",
)


# =====================================================
# 3. 文本清洗
# =====================================================

def clean_text(text: str) -> str:

    # 统一换行符
    text = text.replace("\r\n", "\n")

    text = text.replace("\r", "\n")

    # 清理空字符
    text = text.replace("\x00", "")

    # 清理连续空格
    text = re.sub(
        r"[ \t]+",
        " ",
        text,
    )

    # 清理多余空行
    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    )

    return text.strip()


# =====================================================
# 4. 按页切分文档
# =====================================================

def split_document(
    pages: list[dict],
) -> list[dict]:

    chunks = []

    chunk_index = 0

    for page in pages:

        text = clean_text(
            page["content"]
        )

        if not text:
            continue

        split_texts = text_splitter.split_text(
            text
        )

        for chunk_text in split_texts:

            chunk_text = chunk_text.strip()

            if not chunk_text:
                continue

            chunks.append({

                "chunk_index": chunk_index,

                "page_number": page["page_number"],

                "content": chunk_text,

                "content_length": len(chunk_text),
            })

            chunk_index += 1

    if not chunks:

        raise ValueError(
            "文档切分后未生成有效文本块"
        )

    return chunks