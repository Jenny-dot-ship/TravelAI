from fastapi import FastAPI, Request

from app.api.planner import router as planner_router

from app.api.rag import router as rag_router

from app.api.knowledge import router as knowledge_router

from fastapi.responses import JSONResponse

from app.core.config import settings

from app.api.chat import router as chat_router

from app.api.travel import router as travel_router

from app.api.auth import router as auth_router

from app.api.history import router as history_router

from app.api.amap import router as amap_router

from app.api.agent import router as agent_router

from app.services.amap_service import AmapServiceError
from app.api.session import router as session_router
import logging

from contextlib import asynccontextmanager

from app.api.system import router as system_router

from app.api.stream import router as stream_router

from app.core.redis_client import (
    check_redis,
    close_redis,
)

from app.rag.vector_store import vector_store
# =====================================================
# 1. 创建FastAPI应用
# =====================================================
# =====================================================
# Day 11 日志配置
# =====================================================

logging.basicConfig(

    level=logging.INFO,

    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "%(message)s"
    ),
)

# 避免HTTP客户端日志输出包含API Key的完整请求地址
logging.getLogger("httpx").setLevel(
    logging.WARNING
)

logging.getLogger("httpcore").setLevel(
    logging.WARNING
)

logger = logging.getLogger(__name__)


# =====================================================
# Day 11 应用生命周期
# =====================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    available = await check_redis()

    if available:

        logger.info(
            "Redis连接成功，缓存服务已启用"
        )

    else:

        logger.warning(
            "Redis暂时不可用，使用降级模式"
        )

    try:

        yield

    finally:

        await close_redis()

        vector_store.close()

        logger.info(
            "Redis与Qdrant资源已释放"
        )

app = FastAPI(

    title=settings.APP_NAME,

    version=settings.APP_VERSION,

    description="TravelAI 智能旅行规划系统",

    lifespan=lifespan,
)


# =====================================================
# 2. 注册所有路由
# =====================================================

# Day 1 智能对话
app.include_router(chat_router)

# Day 2 旅行需求解析
app.include_router(travel_router)

# Day 3 用户认证
app.include_router(auth_router)

# Day 3 历史旅行记录
app.include_router(history_router)

# Day 4 高德地图服务
app.include_router(amap_router)

# Day 5 智能旅行Agent
app.include_router(agent_router)

# Day 6 旅游知识库
app.include_router(knowledge_router)

# Day 7 RAG向量检索与知识库问答
app.include_router(rag_router)

# Day 8 LangGraph智能旅行规划
app.include_router(planner_router)

# Day 10 Memory与Checkpoint
app.include_router(session_router)

# Day 11 Redis及系统监控
app.include_router(system_router)

# Day 11 SSE流式旅行规划
app.include_router(stream_router)
# =====================================================
# 3. 高德地图异常处理
# =====================================================

@app.exception_handler(AmapServiceError)
async def amap_exception_handler(
    request: Request,
    exc: AmapServiceError,
):

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": str(exc),
            "service": "amap",
        },
    )


# =====================================================
# 4. 系统首页
# =====================================================

@app.get("/", tags=["系统状态"])
async def root():

    return {
        "project": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
    }


# =====================================================
# 5. 健康检查
# =====================================================

@app.get("/health", tags=["系统状态"])
async def health():

    return {
        "status": "ok"
    }