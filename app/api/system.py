from fastapi import (
    APIRouter,
    Depends,
)

from app.api.deps import get_current_user

from app.core.redis_client import check_redis

from app.services.cache_service import (
    cache_service,
)

from app.core.config import settings


router = APIRouter(

    prefix="/api/system",

    tags=["系统监控与缓存"],

    dependencies=[
        Depends(get_current_user)
    ],
)


# =====================================================
# 1. Redis连接状态
# =====================================================

@router.get(
    "/redis",
    summary="检查Redis连接状态",
)
async def redis_status():

    available = await check_redis()

    return {

        "service": "Redis",

        "available": available,

        "database": settings.REDIS_DB,

        "status": (
            "healthy"
            if available
            else "degraded"
        ),
    }


# =====================================================
# 2. 缓存命中率
# =====================================================

@router.get(
    "/cache/stats",
    summary="查询缓存命中率",
)
async def cache_statistics():

    return await cache_service.get_stats()


# =====================================================
# 3. 缓存策略
# =====================================================

@router.get(
    "/cache/config",
    summary="查询缓存过期时间配置",
)
async def cache_config():

    return {

        "weather_seconds": (
            settings.CACHE_WEATHER_TTL
        ),

        "forecast_seconds": (
            settings.CACHE_FORECAST_TTL
        ),

        "poi_seconds": (
            settings.CACHE_POI_TTL
        ),

        "geocode_seconds": (
            settings.CACHE_GEOCODE_TTL
        ),

        "route_seconds": (
            settings.CACHE_ROUTE_TTL
        ),
    }