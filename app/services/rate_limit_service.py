import logging

from fastapi import (
    Depends,
    HTTPException,
    Response,
)

from redis.exceptions import RedisError

from app.api.deps import get_current_user

from app.core.config import settings

from app.core.redis_client import redis_client

from app.models.user import User


logger = logging.getLogger(__name__)


# =====================================================
# Lua脚本原子执行计数和过期时间设置
# =====================================================

RATE_LIMIT_SCRIPT = """
local current = redis.call('INCR', KEYS[1])

if current == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end

local ttl = redis.call('TTL', KEYS[1])

if ttl < 0 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
    ttl = tonumber(ARGV[1])
end

return {current, ttl}
"""


async def check_rate_limit(

    user_id: int,

    namespace: str = "planner",

    limit: int | None = None,

    window: int | None = None,

) -> dict:

    if limit is None:

        limit = settings.RATE_LIMIT_REQUESTS

    if window is None:

        window = settings.RATE_LIMIT_WINDOW

    key = (
        f"travelai:v1:rate_limit:"
        f"{namespace}:{user_id}"
    )

    try:

        result = await redis_client.eval(

            RATE_LIMIT_SCRIPT,

            1,

            key,

            window,
        )

        count = int(result[0])

        ttl = max(
            1,
            int(result[1]),
        )

    except (RedisError, OSError):

        logger.warning(
            "Redis不可用，当前请求跳过限流检查"
        )

        return {

            "available": False,

            "remaining": None,

            "retry_after": None,
        }

    if count > limit:

        raise HTTPException(

            status_code=429,

            detail=(
                f"请求过于频繁，请在{ttl}秒后重试"
            ),

            headers={
                "Retry-After": str(ttl)
            },
        )

    return {

        "available": True,

        "remaining": limit - count,

        "retry_after": ttl,
    }


async def planner_rate_limit(

    response: Response,

    current_user: User = Depends(
        get_current_user
    ),

):

    result = await check_rate_limit(

        user_id=current_user.id,

        namespace="planner",
    )

    if result["available"]:

        response.headers[
            "X-RateLimit-Remaining"
        ] = str(
            result["remaining"]
        )