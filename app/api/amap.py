from fastapi import APIRouter, Depends

from app.api.deps import get_current_user

from app.schemas.amap import (
    GeocodeRequest,
    WeatherRequest,
    POISearchRequest,
    RouteRequest,
)

from app.services.amap_service import amap_service


router = APIRouter(
    prefix="/api/amap",
    tags=["高德地图服务"],
    dependencies=[Depends(get_current_user)],
)


# =====================================================
# 1. 地理编码
# =====================================================

@router.post(
    "/geocode",
    summary="地址转经纬度",
)
async def geocode(
    request: GeocodeRequest,
):

    return await amap_service.geocode(
        address=request.address,
        city=request.city,
    )


# =====================================================
# 2. 天气查询
# =====================================================

@router.post(
    "/weather",
    summary="查询实时天气及近期天气预报",
)
async def weather(
    request: WeatherRequest,
):

    return await amap_service.get_weather(
        city=request.city,
        weather_type=request.weather_type,
    )


# =====================================================
# 3. POI搜索
# =====================================================

@router.post(
    "/search",
    summary="搜索景点、美食及酒店",
)
async def search_poi(
    request: POISearchRequest,
):

    return await amap_service.search_poi(
        city=request.city,
        keywords=request.keywords,
        page=request.page,
        page_size=request.page_size,
    )


# =====================================================
# 4. 路线规划
# =====================================================

@router.post(
    "/route",
    summary="步行及驾车路线规划",
)
async def route(
    request: RouteRequest,
):

    return await amap_service.plan_route(
        origin=request.origin,
        destination=request.destination,
        mode=request.mode,
    )