import asyncio
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from openai import APIError

from app.api.deps import get_current_user

from app.rag.vector_store import vector_store

from app.rag.retriever import (
    retrieve_knowledge,
)

from app.rag.rag_service import (
    answer_with_rag,
)

from app.schemas.rag import (
    RAGSearchRequest,
    RAGSearchResponse,
    RAGAnswerResponse,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/rag",
    tags=["RAG旅游知识库"],
    dependencies=[Depends(get_current_user)],
)


# =====================================================
# 1. 向量数据库统计
# =====================================================

@router.get(
    "/stats",
    summary="查看Qdrant向量数据库状态",
)
def rag_stats():

    try:

        return vector_store.get_stats()

    except RuntimeError as exc:

        logger.exception("Qdrant初始化失败")

        raise HTTPException(
            status_code=503,
            detail="向量数据库暂时不可用，请检查存储目录及进程",
        ) from exc


# =====================================================
# 2. 语义检索接口
# =====================================================

@router.post(
    "/search",
    response_model=RAGSearchResponse,
    summary="旅游知识库向量语义检索",
)
async def rag_search(
    request: RAGSearchRequest,
):

    try:

        results = await asyncio.to_thread(

            retrieve_knowledge,

            query=request.query,

            city=request.city,

            category=request.category,

            top_k=request.top_k,

            score_threshold=request.score_threshold,
        )

        return RAGSearchResponse(

            query=request.query,

            count=len(results),

            results=results,
        )

    except (RuntimeError, OSError, ValueError) as exc:

        logger.exception("向量检索失败")

        raise HTTPException(
            status_code=503,
            detail="向量检索失败，请检查模型及向量索引",
        ) from exc


# =====================================================
# 3. RAG知识库问答接口
# =====================================================

@router.post(
    "/chat",
    response_model=RAGAnswerResponse,
    summary="旅游知识库RAG问答",
)
async def rag_chat(
    request: RAGSearchRequest,
):

    try:

        return await answer_with_rag(
            request
        )

    except APIError as exc:

        logger.exception("RAG大模型调用失败")

        raise HTTPException(
            status_code=502,
            detail="大模型调用失败",
        ) from exc

    except (RuntimeError, OSError, ValueError) as exc:

        logger.exception("RAG问答失败")

        raise HTTPException(
            status_code=503,
            detail="RAG服务异常，请检查模型及索引",
        ) from exc