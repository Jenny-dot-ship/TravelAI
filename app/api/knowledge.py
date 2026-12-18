from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from sqlalchemy import (
    select,
    func,
    distinct,
)

from sqlalchemy.orm import Session

from app.db.database import get_db

from app.api.deps import get_current_user

from app.models.knowledge import (
    KnowledgeDocument,
    KnowledgeChunk,
)

from app.schemas.knowledge import (
    KnowledgeDocumentResponse,
    KnowledgeChunkResponse,
    KnowledgeStatsResponse,
)


router = APIRouter(
    prefix="/api/knowledge",
    tags=["旅游知识库"],
    dependencies=[Depends(get_current_user)],
)


# =====================================================
# 1. 查询知识库统计信息
# =====================================================

@router.get(
    "/stats",
    response_model=KnowledgeStatsResponse,
    summary="旅游知识库统计",
)
def get_knowledge_stats(
    db: Session = Depends(get_db),
):

    document_count = db.scalar(
        select(func.count())
        .select_from(KnowledgeDocument)
    )

    chunk_count = db.scalar(
        select(func.count())
        .select_from(KnowledgeChunk)
    )

    city_count = db.scalar(
        select(
            func.count(
                distinct(KnowledgeDocument.city)
            )
        )
    )

    total_characters = db.scalar(
        select(
            func.sum(
                KnowledgeChunk.content_length
            )
        )
    )

    return KnowledgeStatsResponse(
        document_count=document_count or 0,
        chunk_count=chunk_count or 0,
        city_count=city_count or 0,
        total_characters=total_characters or 0,
    )


# =====================================================
# 2. 查询知识库文档列表
# =====================================================

@router.get(
    "/documents",
    response_model=list[KnowledgeDocumentResponse],
    summary="查询旅游知识文档",
)
def get_documents(
    city: str | None = None,
    category: str | None = None,
    page: int = Query(
        default=1,
        ge=1,
    ),
    page_size: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    db: Session = Depends(get_db),
):

    statement = select(KnowledgeDocument)

    if city:

        statement = statement.where(
            KnowledgeDocument.city == city
        )

    if category:

        statement = statement.where(
            KnowledgeDocument.category == category
        )

    statement = (
        statement
        .order_by(KnowledgeDocument.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    return db.scalars(statement).all()


# =====================================================
# 3. 查询某个文档的全部文本块
# =====================================================

@router.get(
    "/documents/{document_id}/chunks",
    response_model=list[KnowledgeChunkResponse],
    summary="查询文档切分结果",
)
def get_document_chunks(
    document_id: int,
    page: int = Query(
        default=1,
        ge=1,
    ),
    page_size: int = Query(
        default=50,
        ge=1,
        le=100,
    ),
    db: Session = Depends(get_db),
):

    document = db.get(
        KnowledgeDocument,
        document_id,
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="知识文档不存在",
        )

    statement = (
        select(KnowledgeChunk)
        .where(
            KnowledgeChunk.document_id
            == document_id
        )
        .order_by(KnowledgeChunk.chunk_index)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    return db.scalars(statement).all()


# =====================================================
# 4. 基础关键词检索
# =====================================================

@router.get(
    "/search",
    response_model=list[KnowledgeChunkResponse],
    summary="旅游知识库关键词检索",
)
def keyword_search(
    keyword: str = Query(
        min_length=1,
        max_length=100,
    ),
    city: str | None = None,
    limit: int = Query(
        default=5,
        ge=1,
        le=20,
    ),
    db: Session = Depends(get_db),
):

    statement = (
        select(KnowledgeChunk)
        .join(
            KnowledgeDocument,
            KnowledgeDocument.id
            == KnowledgeChunk.document_id,
        )
        .where(
            KnowledgeChunk.content.contains(
                keyword,
                autoescape=True,
            )
        )
    )

    if city:

        statement = statement.where(
            KnowledgeDocument.city == city
        )

    statement = (
        statement
        .order_by(KnowledgeChunk.id)
        .limit(limit)
    )

    return db.scalars(statement).all()