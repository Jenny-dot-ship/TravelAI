from app.core.config import settings

from app.rag.embedding_service import (
    embedding_service,
)

from app.rag.vector_store import (
    vector_store,
)


# =====================================================
# 1. 城市名称标准化
# =====================================================

def normalize_city(
    city: str | None,
) -> str | None:

    if city is None:
        return None

    city = city.strip()

    if not city:
        return None

    return city.removesuffix("市")


# =====================================================
# 2. 语义检索
# =====================================================

def retrieve_knowledge(
    query: str,
    city: str | None = None,
    category: str | None = None,
    top_k: int | None = None,
    score_threshold: float | None = None,
) -> list[dict]:

    query = query.strip()

    if not query:

        raise ValueError(
            "查询问题不能为空"
        )

    city = normalize_city(city)

    if category:

        category = category.strip() or None

    if top_k is None:

        top_k = settings.RAG_TOP_K

    # 将用户问题向量化
    query_vector = embedding_service.embed_query(
        query
    )

    # 查询Qdrant
    results = vector_store.search(

        vector=query_vector,

        top_k=top_k,

        city=city,

        category=category,

        score_threshold=score_threshold,
    )

    return results