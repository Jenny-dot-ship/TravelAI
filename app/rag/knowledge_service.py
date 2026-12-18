import hashlib

from pathlib import Path

from sqlalchemy import select, delete

from sqlalchemy.orm import Session

from app.models.knowledge import (
    KnowledgeDocument,
    KnowledgeChunk,
)

from app.rag.document_parser import parse_document

from app.rag.text_splitter import split_document


# =====================================================
# 1. 文件哈希
# =====================================================

def calculate_file_hash(
    content: bytes,
) -> str:

    return hashlib.sha256(
        content
    ).hexdigest()


# =====================================================
# 2. 自动识别文档分类
# =====================================================

def detect_category(
    filename: str,
) -> str:

    categories = {
        "景点": "景点攻略",
        "美食": "美食攻略",
        "住宿": "住宿攻略",
        "酒店": "住宿攻略",
        "交通": "交通攻略",
        "亲子": "亲子旅行",
        "老人": "老人旅行",
        "注意事项": "旅行注意事项",
    }

    for keyword, category in categories.items():

        if keyword in filename:

            return category

    return "综合攻略"


# =====================================================
# 3. 导入单个旅游文档
# =====================================================

def import_document(
    db: Session,
    file_path: Path,
    city: str,
) -> dict:

    content = file_path.read_bytes()

    file_hash = calculate_file_hash(content)

    category = detect_category(
        file_path.name
    )

    # 查询当前城市是否已有同名文档
    existing_document = db.scalar(
        select(KnowledgeDocument)
        .where(
            KnowledgeDocument.city == city,
            KnowledgeDocument.filename == file_path.name,
        )
        .with_for_update()
    )

    # 文件未发生变化，跳过重复处理
    if (
        existing_document is not None
        and existing_document.file_hash == file_hash
    ):

        result = {
            "status": "skipped",
            "document_id": existing_document.id,
            "filename": file_path.name,
            "city": city,
            "chunks_count": existing_document.chunks_count,
        }

        db.commit()

        return result

    # 解析文档
    pages = parse_document(
        file_path=file_path,
        content=content,
    )

    # 切分文本
    chunks = split_document(
        pages
    )

    try:

        if existing_document is not None:

            document = existing_document

            # 更新过的文件重新切分
            db.execute(
                delete(KnowledgeChunk)
                .where(
                    KnowledgeChunk.document_id
                    == document.id
                )
            )

            document.file_hash = file_hash

            document.category = category

            status = "updated"

        else:

            document = KnowledgeDocument(

                filename=file_path.name,

                city=city,

                category=category,

                source=f"{city}/{file_path.name}",

                file_hash=file_hash,

                chunks_count=0,
            )

            db.add(document)

            db.flush()

            status = "created"

        # 保存每一个文本块
        for chunk in chunks:

            chunk_record = KnowledgeChunk(

                document_id=document.id,

                chunk_index=chunk["chunk_index"],

                page_number=chunk["page_number"],

                content=chunk["content"],

                content_length=chunk["content_length"],

                metadata_json={

                    "document_id": document.id,

                    "filename": file_path.name,

                    "city": city,

                    "category": category,

                    "page_number": chunk["page_number"],

                    "chunk_index": chunk["chunk_index"],

                    "source": f"{city}/{file_path.name}",
                },
            )

            db.add(chunk_record)

        document.chunks_count = len(chunks)

        db.commit()

        return {
            "status": status,
            "document_id": document.id,
            "filename": file_path.name,
            "city": city,
            "category": category,
            "chunks_count": len(chunks),
        }

    except Exception:

        db.rollback()

        raise