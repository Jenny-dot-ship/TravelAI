from typing import Literal

from langchain_core.tools import tool

from pydantic import BaseModel, Field, ConfigDict

from app.services.amap_service import amap_service

from app.schemas.amap import (
    WeatherRequest,
    GeocodeRequest,
    RouteRequest,
)


# =====================================================
# 1. 景点搜索参数
# =====================================================

class AttractionSearchInput(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    city: str = Field(
        min_length=1,
        max_length=50,
        description="目的地城市，例如成都、北京、杭州",
    )

    keywords: str = Field(
        default="旅游景点",
        min_length=1,
        max_length=100,
        description="景点关键词，例如自然风景、博物馆、历史古迹",
    )

    limit: int = Field(
        default=5,
        ge=1,
        le=10,
        description="需要返回的景点数量",
    )


# =====================================================
# 2. 美食搜索参数
# =====================================================

class RestaurantSearchInput(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    city: str = Field(
        min_length=1,
        max_length=50,
        description="搜索城市",
    )

    keywords: str = Field(
        default="特色美食",
        min_length=1,
        max_length=100,
        description="美食关键词，例如火锅、川菜、本地小吃",
    )

    limit: int = Field(
        default=5,
        ge=1,
        le=10,
        description="返回的餐厅数量",
    )


# =====================================================
# 3. 酒店搜索参数
# =====================================================

class HotelSearchInput(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    city: str = Field(
        min_length=1,
        max_length=50,
        description="酒店所在城市",
    )

    keywords: str = Field(
        default="酒店",
        min_length=1,
        max_length=100,
        description="酒店关键词，例如春熙路酒店、经济型酒店",
    )

    limit: int = Field(
        default=5,
        ge=1,
        le=10,
        description="返回的酒店数量",
    )


# =====================================================
# 4. 天气查询工具
# =====================================================

@tool(
    "get_weather",
    args_schema=WeatherRequest,
)
async def get_weather(
    city: str,
    weather_type: Literal["base", "all"] = "base",
) -> dict:
    """
    查询指定城市的真实天气信息。

    用户询问当前天气、实时温度、湿度时使用base。
    用户询问近期天气预报、明天天气、未来几天天气时使用all。

    只能获取接口提供的近期天气预报。
    """

    result = await amap_service.get_weather(
        city=city,
        weather_type=weather_type,
    )

    return result


# =====================================================
# 5. 景点搜索工具
# =====================================================

@tool(
    "search_attractions",
    args_schema=AttractionSearchInput,
)
async def search_attractions(
    city: str,
    keywords: str = "旅游景点",
    limit: int = 5,
) -> dict:
    """
    搜索指定城市中的真实旅游景点。

    当用户需要景点推荐、旅游景区、博物馆、
    公园、历史古迹、自然风景等信息时使用。

    返回景点名称、地址、经纬度及可用的评分信息。
    """

    result = await amap_service.search_poi(
        city=city,
        keywords=keywords,
        page=1,
        page_size=limit,
    )

    return result


# =====================================================
# 6. 美食搜索工具
# =====================================================

@tool(
    "search_restaurants",
    args_schema=RestaurantSearchInput,
)
async def search_restaurants(
    city: str,
    keywords: str = "特色美食",
    limit: int = 5,
) -> dict:
    """
    搜索指定城市的餐厅、特色美食、小吃及火锅店。

    当用户需要餐饮推荐、当地美食、
    餐厅地址或参考消费信息时使用。

    返回真实搜索结果。
    """

    result = await amap_service.search_poi(
        city=city,
        keywords=keywords,
        page=1,
        page_size=limit,
    )

    return result


# =====================================================
# 7. 酒店搜索工具
# =====================================================

@tool(
    "search_hotels",
    args_schema=HotelSearchInput,
)
async def search_hotels(
    city: str,
    keywords: str = "酒店",
    limit: int = 5,
) -> dict:
    """
    搜索指定城市的酒店及住宿候选地点。

    当用户需要酒店推荐、住宿区域、
    酒店地址或酒店位置时使用。

    返回酒店基础信息。
    实时房价、可订房间和库存需要额外的酒店服务。
    """

    result = await amap_service.search_poi(
        city=city,
        keywords=keywords,
        page=1,
        page_size=limit,
    )

    return result


# =====================================================
# 8. 地理编码工具
# =====================================================

@tool(
    "get_coordinates",
    args_schema=GeocodeRequest,
)
async def get_coordinates(
    address: str,
    city: str | None = None,
) -> dict:
    """
    根据地址、景点名称或地点名称查询经纬度。

    当需要查询具体地点坐标或者进行路线规划，
    但尚未获得起点或终点坐标时使用。

    返回location字段，格式为经度,纬度。
    """

    result = await amap_service.geocode(
        address=address,
        city=city,
    )

    return result


# =====================================================
# 9. 路线规划工具
# =====================================================

@tool(
    "plan_route",
    args_schema=RouteRequest,
)
async def plan_route(
    origin: str,
    destination: str,
    mode: Literal["walking", "driving"] = "walking",
) -> dict:
    """
    查询两个地点之间的交通路线、距离和预计耗时。

    origin和destination必须为经度,纬度格式的真实坐标。

    walking表示步行。
    driving表示驾车。

    如果只有地点名称，应先调用get_coordinates
    获取真实坐标，再调用本工具。
    """

    result = await amap_service.plan_route(
        origin=origin,
        destination=destination,
        mode=mode,
    )

    # 只保留前5条路线指引，控制模型上下文长度
    result["steps"] = result.get("steps", [])[:5]

    return result