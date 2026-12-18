from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


# =====================================================
# 1. 地理编码请求
# =====================================================

class GeocodeRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    address: str = Field(
        min_length=1,
        max_length=200,
        description="需要查询的地址或地点名称",
    )

    city: str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
        description="限定查询城市",
    )


# =====================================================
# 2. 天气查询请求
# =====================================================

class WeatherRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    city: str = Field(
        min_length=1,
        max_length=50,
        description="城市名称，例如成都",
    )

    weather_type: Literal["base", "all"] = Field(
        default="base",
        description="base为实时天气，all为近期天气预报",
    )


# =====================================================
# 3. POI兴趣点搜索请求
# =====================================================

class POISearchRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    city: str = Field(
        min_length=1,
        max_length=50,
        description="搜索城市",
    )

    keywords: str = Field(
        min_length=1,
        max_length=100,
        description="搜索关键词，例如旅游景点、火锅、酒店",
    )

    page: int = Field(
        default=1,
        ge=1,
        le=100,
        description="页码",
    )

    page_size: int = Field(
        default=10,
        ge=1,
        le=25,
        description="每页返回数量",
    )


# =====================================================
# 4. 路线规划请求
# =====================================================

class RouteRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    origin: str = Field(
        description="起点坐标，格式为经度,纬度",
    )

    destination: str = Field(
        description="终点坐标，格式为经度,纬度",
    )

    mode: Literal["walking", "driving"] = Field(
        default="walking",
        description="walking步行，driving驾车",
    )

    @field_validator("origin", "destination")
    @classmethod
    def validate_coordinates(cls, value: str) -> str:

        parts = value.replace("，", ",").split(",")

        if len(parts) != 2:
            raise ValueError(
                "坐标格式应为经度,纬度"
            )

        try:
            longitude = float(parts[0])
            latitude = float(parts[1])

        except ValueError as exc:

            raise ValueError(
                "经纬度必须是数字"
            ) from exc

        if not -180 <= longitude <= 180:
            raise ValueError("经度超出有效范围")

        if not -90 <= latitude <= 90:
            raise ValueError("纬度超出有效范围")

        return f"{longitude:.6f},{latitude:.6f}"