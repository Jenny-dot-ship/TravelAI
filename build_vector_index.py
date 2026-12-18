import time

from sqlalchemy import select

from qdrant_client import models

from app.core.config import settings

from app.db.database import SessionLocal

from app.models.knowledge import (
    KnowledgeDocument,
    KnowledgeChunk,
)

from app.rag.embedding_service import (
    embedding_service,
)

from app.rag.vector_store import (
    vector_store,
)


def load_knowledge_chunks() -> list[dict]:

    with SessionLocal() as db:

        statement = (
            select(
                KnowledgeChunk,
                KnowledgeDocument,
            )
            .join(
                KnowledgeDocument,
                KnowledgeDocument.id
                == KnowledgeChunk.document_id,
            )
            .order_by(KnowledgeChunk.id)
        )

        rows = db.execute(
            statement
        ).all()

        chunks = []

        for chunk, document in rows:

            chunks.append({

                "id": chunk.id,

                "document_id": document.id,

                "city": document.city,

                "category": document.category,

                "filename": document.filename,

                "page_number": chunk.page_number,

                "chunk_index": chunk.chunk_index,

                "content": chunk.content,

                "source": document.source,
            })

        return chunks


def main():

    start_time = time.perf_counter()

    print("=" * 60)

    print("TravelAI 旅游知识库向量化")

    print("=" * 60)

    # =================================================
    # 1. 读取MySQL文本块
    # =================================================

    chunks = load_knowledge_chunks()

    if not chunks:

        raise RuntimeError(
            "MySQL知识库为空，请先完成Day 6文档导入"
        )

    print(f"读取文本块数量：{len(chunks)}")

    # =================================================
    # 2. 初始化模型
    # =================================================

    embedding_service.load_model()

    # =================================================
    # 3. 初始化Qdrant
    # =================================================

    vector_store.ensure_collection_exists()

    old_ids = vector_store.get_all_ids()

    current_ids = {
        chunk["id"]
        for chunk in chunks
    }

    print(
        f"原有向量数量：{len(old_ids)}"
    )

    batch_size = settings.EMBEDDING_BATCH_SIZE

    processed_count = 0

    # =================================================
    # 4. 批量向量化
    # =================================================

    for start in range(
        0,
        len(chunks),
        batch_size,
    ):

        batch = chunks[
            start:start + batch_size
        ]

        texts = [

            (
                f"城市：{chunk['city']}\n"
                f"分类：{chunk['category']}\n"
                f"正文：{chunk['content']}"
            )

            for chunk in batch
        ]

        vectors = embedding_service.embed_texts(
            texts
        )

        points = []

        for chunk, vector in zip(
            batch,
            vectors,
            strict=True,
        ):

            point = models.PointStruct(

                id=chunk["id"],

                vector=vector,

                payload={

                    "document_id": chunk["document_id"],

                    "city": chunk["city"],

                    "category": chunk["category"],

                    "filename": chunk["filename"],

                    "page_number": chunk["page_number"],

                    "chunk_index": chunk["chunk_index"],

                    "content": chunk["content"],

                    "source": chunk["source"],
                },
            )

            points.append(point)

        # 写入Qdrant
        vector_store.upsert_points(points)

        processed_count += len(points)

        print(
            f"向量化进度："
            f"{processed_count}/{len(chunks)}"
        )

    # =================================================
    # 5. 清理已从MySQL移除的文本块对应向量
    # =================================================

    stale_ids = old_ids - current_ids

    if stale_ids:

        vector_store.delete_points(
            sorted(stale_ids)
        )

        print(
            f"清理失效向量：{len(stale_ids)}"
        )

    # =================================================
    # 6. 检查索引一致性
    # =================================================

    actual_ids = vector_store.get_all_ids()

    if actual_ids != current_ids:

        raise RuntimeError(
            "MySQL文本块ID与Qdrant向量ID不一致"
        )

    stats = vector_store.get_stats()

    duration = (
        time.perf_counter() - start_time
    )

    print("\n" + "=" * 60)

    print("旅游知识库向量化完成")

    print(f"集合名称：{stats['collection']}")

    print(f"向量数量：{stats['points_count']}")

    print(f"向量维度：{stats['dimension']}")

    print(f"耗时：{duration:.2f}秒")

    print("MySQL与Qdrant记录ID一致")

    print("=" * 60)


if __name__ == "__main__":

    try:

        main()

    finally:

        vector_store.close()