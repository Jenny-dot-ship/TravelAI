from typing import Any

import httpx

from app.core.config import settings
import logging
logger = logging.getLogger(__name__)
from app.services.cache_service import cache_service

from app.services.retry_service import (
    retry_async,
    RetryableAPIError,
)

# =====================================================
# 1. 自定义高德地图异常
# =====================================================

class AmapServiceError(Exception):

    def __init__(
        self,
        message: str,
        status_code: int = 502,
    ):

        super().__init__(message)

        self.status_code = status_code


# =====================================================
# 2. 高德地图服务
# =====================================================

class AmapService:

    def __init__(self):

        self.api_key = settings.AMAP_API_KEY

        self.base_url = settings.AMAP_BASE_URL.rstrip("/")

        self.timeout = settings.AMAP_TIMEOUT

    # =================================================
    # 3. 统一HTTP请求
    # =================================================

    # =================================================
    # Day 11 获取缓存过期时间
    # =================================================

    def _get_cache_ttl(
            self,
            endpoint: str,
            params: dict,
    ) -> int:

        if endpoint == "/v3/weather/weatherInfo":

            if params.get("extensions") == "all":
                return settings.CACHE_FORECAST_TTL

            return settings.CACHE_WEATHER_TTL

        if endpoint == "/v3/geocode/geo":
            return settings.CACHE_GEOCODE_TTL

        if endpoint == "/v3/place/text":
            return settings.CACHE_POI_TTL

        if endpoint.startswith("/v5/direction/"):
            return settings.CACHE_ROUTE_TTL

        return 300

    # =================================================
    # Day 11 缓存、重试及统一HTTP请求
    # =================================================

    async def _request(

            self,

            endpoint: str,

            params: dict[str, Any],

    ) -> dict[str, Any]:

        # =============================================
        # 1. 构造缓存Key
        # =============================================

        cache_key = cache_service.build_key(

            namespace="amap",

            params={

                "endpoint": endpoint,

                "params": params,
            },
        )

        # =============================================
        # 2. 尝试读取缓存
        # =============================================

        cached_data = await cache_service.get(
            cache_key
        )

        if cached_data is not None:
            logger.info(
                "高德缓存命中：%s",
                endpoint,
            )

            return cached_data

        logger.info(
            "高德缓存未命中：%s",
            endpoint,
        )

        # =============================================
        # 3. 构造真实请求
        # =============================================

        url = f"{self.base_url}{endpoint}"

        request_params = {

            **params,

            "key": self.api_key,

            "output": "JSON",
        }

        async def do_request():

            async with httpx.AsyncClient(
                    timeout=self.timeout
            ) as client:

                response = await client.get(

                    url,

                    params=request_params,
                )

                response.raise_for_status()

                data = response.json()

            if not isinstance(data, dict):
                raise AmapServiceError(
                    "高德地图返回数据格式异常"
                )

            if str(data.get("status")) != "1":

                info = str(
                    data.get(
                        "info",
                        "UNKNOWN_ERROR",
                    )
                )

                infocode = str(
                    data.get(
                        "infocode",
                        "UNKNOWN",
                    )
                )

                # 临时QPS限制允许有限重试
                if "QPS" in info.upper():
                    raise RetryableAPIError(
                        f"高德请求频率受限：{infocode}"
                    )

                raise AmapServiceError(
                    f"高德地图调用失败："
                    f"{info}，错误码：{infocode}"
                )

            return data

        # =============================================
        # 4. 带重试的API请求
        # =============================================

        try:

            data = await retry_async(

                operation=do_request,

                operation_name=endpoint,
            )

        except httpx.TimeoutException:

            raise AmapServiceError(
                "高德地图请求超时，重试后仍未成功",
                status_code=504,
            ) from None

        except httpx.HTTPStatusError as exc:

            raise AmapServiceError(
                f"高德地图HTTP异常："
                f"{exc.response.status_code}"
            ) from None

        except httpx.RequestError:

            raise AmapServiceError(
                "高德地图网络连接失败"
            ) from None

        except RetryableAPIError:

            raise AmapServiceError(
                "高德地图调用频率受限，请稍后重试",
                status_code=503,
            ) from None

        except ValueError:

            raise AmapServiceError(
                "高德地图返回无效JSON"
            ) from None

        # =============================================
        # 5. 成功结果写入Redis
        # =============================================

        ttl = self._get_cache_ttl(

            endpoint,

            params,
        )

        await cache_service.set(

            key=cache_key,

            value=data,

            ttl=ttl,
        )

        return data

    # =================================================
    # 4. 数据清洗
    # =================================================

    @staticmethod
    def _clean_value(value: Any) -> Any:

        if value is None:
            return None

        if value == "":
            return None

        if value == []:
            return None

        return value

    @staticmethod
    def _to_number(value: Any) -> float | None:

        if value is None or value == "" or value == []:
            return None

        try:
            return float(value)

        except (TypeError, ValueError):
            return None

    # =================================================
    # 5. 地理编码
    # =================================================

    async def geocode(
        self,
        address: str,
        city: str | None = None,
    ) -> dict:

        params = {
            "address": address,
        }

        if city:
            params["city"] = city

        data = await self._request(
            endpoint="/v3/geocode/geo",
            params=params,
        )

        geocodes = data.get("geocodes") or []

        if not geocodes:

            raise AmapServiceError(
                f"没有找到地址：{address}",
                status_code=404,
            )

        item = geocodes[0]

        location = item.get("location")

        if not isinstance(location, str):

            raise AmapServiceError(
                "地址缺少有效坐标"
            )

        try:

            longitude, latitude = location.split(",")

            longitude = float(longitude)

            latitude = float(latitude)

        except (ValueError, TypeError):

            raise AmapServiceError(
                "高德地图返回了异常坐标"
            ) from None

        return {
            "address": address,

            "formatted_address": self._clean_value(
                item.get("formatted_address")
            ),

            "province": self._clean_value(
                item.get("province")
            ),

            "city": self._clean_value(
                item.get("city")
            ),

            "district": self._clean_value(
                item.get("district")
            ),

            "adcode": self._clean_value(
                item.get("adcode")
            ),

            "citycode": self._clean_value(
                item.get("citycode")
            ),

            "location": location,

            "longitude": longitude,

            "latitude": latitude,

            "level": self._clean_value(
                item.get("level")
            ),
        }

    # =================================================
    # 6. 天气查询
    # =================================================

    async def get_weather(
        self,
        city: str,
        weather_type: str = "base",
    ) -> dict:

        # 第一步：通过城市名称获取行政区划编码
        geo_result = await self.geocode(
            address=city
        )

        adcode = geo_result.get("adcode")

        if not adcode:

            raise AmapServiceError(
                f"无法获取{city}的行政区划编码",
                status_code=404,
            )

        # 第二步：查询天气
        params = {
            "city": adcode,
            "extensions": weather_type,
        }

        data = await self._request(
            endpoint="/v3/weather/weatherInfo",
            params=params,
        )

        # =============================================
        # 实时天气
        # =============================================

        if weather_type == "base":

            lives = data.get("lives") or []

            if not lives:

                raise AmapServiceError(
                    f"没有查询到{city}的实时天气",
                    status_code=404,
                )

            item = lives[0]

            return {
                "city": item.get("city"),

                "province": item.get("province"),

                "adcode": item.get("adcode"),

                "weather_type": "实时天气",

                "weather": item.get("weather"),

                "temperature": self._to_number(
                    item.get("temperature")
                ),

                "humidity": self._to_number(
                    item.get("humidity")
                ),

                "wind_direction": item.get(
                    "winddirection"
                ),

                "wind_power": item.get("windpower"),

                "report_time": item.get("reporttime"),
            }

        # =============================================
        # 天气预报
        # =============================================

        forecasts = data.get("forecasts") or []

        if not forecasts:

            raise AmapServiceError(
                f"没有查询到{city}的天气预报",
                status_code=404,
            )

        forecast = forecasts[0]

        casts = forecast.get("casts") or []

        if not casts:

            raise AmapServiceError(
                "当前没有可用的逐日天气预报",
                status_code=404,
            )

        forecast_list = []

        for item in casts:

            forecast_list.append({

                "date": item.get("date"),

                "week": item.get("week"),

                "day_weather": item.get(
                    "dayweather"
                ),

                "night_weather": item.get(
                    "nightweather"
                ),

                "day_temperature": self._to_number(
                    item.get("daytemp")
                ),

                "night_temperature": self._to_number(
                    item.get("nighttemp")
                ),

                "day_wind": item.get("daywind"),

                "night_wind": item.get("nightwind"),

                "day_power": item.get("daypower"),

                "night_power": item.get(
                    "nightpower"
                ),
            })

        return {
            "city": forecast.get("city"),

            "province": forecast.get("province"),

            "adcode": forecast.get("adcode"),

            "weather_type": "天气预报",

            "report_time": forecast.get("reporttime"),

            "forecast_count": len(forecast_list),

            "forecasts": forecast_list,
        }

    # =================================================
    # 7. POI关键词搜索
    # =================================================

    async def search_poi(
        self,
        city: str,
        keywords: str,
        page: int = 1,
        page_size: int = 10,
    ) -> dict:

        params = {
            "keywords": keywords,
            "city": city,
            "citylimit": "true",
            "offset": page_size,
            "page": page,
            "extensions": "all",
        }

        data = await self._request(
            endpoint="/v3/place/text",
            params=params,
        )

        pois = data.get("pois") or []

        results = []

        for poi in pois:

            business = poi.get("biz_ext") or {}

            if not isinstance(business, dict):
                business = {}

            location = self._clean_value(
                poi.get("location")
            )

            longitude = None
            latitude = None

            if isinstance(location, str):

                try:

                    lng, lat = location.split(",")

                    longitude = float(lng)

                    latitude = float(lat)

                except (ValueError, TypeError):

                    location = None

            results.append({

                "poi_id": self._clean_value(
                    poi.get("id")
                ),

                "name": self._clean_value(
                    poi.get("name")
                ),

                "type": self._clean_value(
                    poi.get("type")
                ),

                "address": self._clean_value(
                    poi.get("address")
                ),

                "city": self._clean_value(
                    poi.get("cityname")
                ),

                "district": self._clean_value(
                    poi.get("adname")
                ),

                "location": location,

                "longitude": longitude,

                "latitude": latitude,

                "rating": self._to_number(
                    business.get("rating")
                ),

                "cost": self._to_number(
                    business.get("cost")
                ),

                "tel": self._clean_value(
                    poi.get("tel")
                ),
            })

        return {
            "city": city,
            "keywords": keywords,
            "page": page,
            "page_size": page_size,
            "count": len(results),
            "pois": results,
        }

    # =================================================
    # 8. 步行及驾车路线规划
    # =================================================

    async def plan_route(
        self,
        origin: str,
        destination: str,
        mode: str = "walking",
    ) -> dict:

        endpoints = {
            "walking": "/v5/direction/walking",
            "driving": "/v5/direction/driving",
        }

        if mode not in endpoints:

            raise AmapServiceError(
                "不支持的交通方式",
                status_code=422,
            )

        params = {
            "origin": origin,
            "destination": destination,
            "show_fields": "cost",
        }

        data = await self._request(
            endpoint=endpoints[mode],
            params=params,
        )

        route = data.get("route") or {}

        paths = route.get("paths") or []

        if not paths:

            raise AmapServiceError(
                "未找到可用路线，请检查起点和终点",
                status_code=404,
            )

        # 取高德返回的第一条候选路线
        path = paths[0]

        cost = path.get("cost") or {}

        if not isinstance(cost, dict):
            cost = {}

        distance = self._to_number(
            path.get("distance")
        )

        duration = self._to_number(
            cost.get("duration")
        )

        if duration is None:

            duration = self._to_number(
                path.get("duration")
            )

        steps = path.get("steps") or []

        route_steps = []

        for step in steps:

            route_steps.append({

                "instruction": self._clean_value(
                    step.get("instruction")
                ),

                "road": self._clean_value(
                    step.get("road_name")
                    or step.get("road")
                ),

                "distance_m": self._to_number(
                    step.get("step_distance")
                    or step.get("distance")
                ),
            })

        return {
            "origin": origin,

            "destination": destination,

            "mode": mode,

            "transport_type": (
                "步行" if mode == "walking" else "驾车"
            ),

            "distance_m": distance,

            "distance_km": (
                round(distance / 1000, 2)
                if distance is not None
                else None
            ),

            "duration_seconds": duration,

            "duration_minutes": (
                round(duration / 60, 1)
                if duration is not None
                else None
            ),

            "step_count": len(route_steps),

            "steps": route_steps,
        }


# =====================================================
# 9. 创建全局服务对象
# =====================================================

amap_service = AmapService()