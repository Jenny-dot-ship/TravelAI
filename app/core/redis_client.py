import logging

from redis.asyncio import Redis

from redis.exceptions import RedisError

from app.core.config import settings


logger = logging.getLogger(__name__)


# =====================================================
# 1. 异步Redis客户端
# =====================================================

redis_client = Redis(

    host=settings.REDIS_HOST,

    port=settings.REDIS_PORT,

    db=settings.REDIS_DB,

    password=settings.REDIS_PASSWORD or None,

    decode_responses=True,

    socket_connect_timeout=settings.REDIS_TIMEOUT,

    socket_timeout=settings.REDIS_TIMEOUT,

    max_connections=30,

    health_check_interval=30,
)


# =====================================================
# 2. Redis连接测试
# =====================================================

async def check_redis() -> bool:

    try:

        return bool(
            await redis_client.ping()
        )

    except (RedisError, OSError) as exc:

        logger.warning(
            "Redis暂时不可用：%s",
            type(exc).__name__,
        )

        return False


# =====================================================
# 3. 关闭Redis连接
# =====================================================

async def close_redis():

    await redis_client.aclose()