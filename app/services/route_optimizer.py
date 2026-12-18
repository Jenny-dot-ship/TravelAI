import asyncio
import math

from copy import deepcopy

from datetime import datetime, timedelta

from itertools import permutations

from app.services.amap_service import (
    amap_service,
    AmapServiceError,
)


# =====================================================
# 1. 基础配置
# =====================================================

EARTH_RADIUS_KM = 6371.0

DEFAULT_WALKING_LIMIT = 1500

ELDERLY_WALKING_LIMIT = 500

MAX_DAILY_END_TIME = "21:00"


# =====================================================
# 2. 经纬度距离计算
# =====================================================

def haversine_distance(
    longitude1: float,
    latitude1: float,
    longitude2: float,
    latitude2: float,
) -> float:

    lon1, lat1, lon2, lat2 = map(
        math.radians,
        [
            longitude1,
            latitude1,
            longitude2,
            latitude2,
        ],
    )

    delta_lon = lon2 - lon1

    delta_lat = lat2 - lat1

    a = (
        math.sin(delta_lat / 2) ** 2

        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = max(0.0, min(1.0, a))

    c = 2 * math.asin(
        math.sqrt(a)
    )

    return EARTH_RADIUS_KM * c


# =====================================================
# 3. 获取活动坐标
# =====================================================

def get_coordinates(
    activity: dict,
) -> tuple[float, float]:

    location = activity.get("location")

    if not location:

        raise ValueError(
            "景点缺少坐标信息"
        )

    longitude, latitude = location.split(",")

    longitude = float(longitude)

    latitude = float(latitude)

    if not -180 <= longitude <= 180:

        raise ValueError("景点经度无效")

    if not -90 <= latitude <= 90:

        raise ValueError("景点纬度无效")

    return longitude, latitude


# =====================================================
# 4. 计算两个景点之间的直线距离
# =====================================================

def activity_distance(
    first: dict,
    second: dict,
) -> float:

    lon1, lat1 = get_coordinates(first)

    lon2, lat2 = get_coordinates(second)

    return haversine_distance(
        lon1,
        lat1,
        lon2,
        lat2,
    )


# =====================================================
# 5. 计算单日路线总直线距离
# =====================================================

def calculate_route_distance(
    activities: list[dict],
) -> float:

    total_distance = 0.0

    for index in range(len(activities) - 1):

        total_distance += activity_distance(

            activities[index],

            activities[index + 1],
        )

    return total_distance


# =====================================================
# 6. 优化每日景点顺序
# =====================================================

def optimize_activity_order(
    activities: list[dict],
) -> list[dict]:

    if len(activities) <= 2:

        return list(activities)

    # 控制排列组合计算规模
    if len(activities) > 7:

        return list(activities)

    best_order = min(

        permutations(activities),

        key=lambda order: calculate_route_distance(
            list(order)
        ),
    )

    return list(best_order)


# =====================================================
# 7. 判断是否需要减少步行
# =====================================================

def get_walking_limit(
    requirements: dict,
) -> int:

    special_requirements = requirements.get(
        "special_requirements",
        [],
    )

    text = " ".join(
        special_requirements
    )

    keywords = [
        "老人",
        "父母",
        "老年",
        "不能长时间步行",
        "减少步行",
        "少走路",
        "不宜长时间步行",
        "行动不便",
    ]

    if any(
        keyword in text
        for keyword in keywords
    ):

        return ELDERLY_WALKING_LIMIT

    return DEFAULT_WALKING_LIMIT


# =====================================================
# 8. 获取高德路线
# =====================================================

async def query_route(
    origin: str,
    destination: str,
    mode: str,
    route_cache: dict,
) -> dict:

    cache_key = (
        f"{origin}|{destination}|{mode}"
    )

    if cache_key in route_cache:

        return route_cache[cache_key]

    result = await amap_service.plan_route(

        origin=origin,

        destination=destination,

        mode=mode,
    )

    distance = result.get("distance_m")

    duration = result.get("duration_seconds")

    if (
        distance is None
        or duration is None
        or not math.isfinite(float(distance))
        or not math.isfinite(float(duration))
        or float(distance) < 0
        or float(duration) < 0
    ):

        raise AmapServiceError(
            "高德路线缺少有效距离或耗时"
        )

    compact_result = {

        "mode": mode,

        "transport_type": (
            "步行"
            if mode == "walking"
            else "驾车"
        ),

        "distance_m": round(
            float(distance),
            1,
        ),

        "distance_km": round(
            float(distance) / 1000,
            2,
        ),

        "duration_minutes": math.ceil(
            float(duration) / 60
        ),

        "verified": True,
    }

    route_cache[cache_key] = compact_result

    # 减少连续请求压力
    await asyncio.sleep(0.25)

    return compact_result


# =====================================================
# 9. 自动选择景点之间的交通方式
# =====================================================

async def choose_transport(
    first: dict,
    second: dict,
    requirements: dict,
    route_cache: dict,
) -> dict:

    origin = first["location"]

    destination = second["location"]

    walking_limit = get_walking_limit(
        requirements
    )

    straight_distance_m = (
        activity_distance(first, second)
        * 1000
    )

    # 直线距离适合步行时，查询真实步行路线
    if straight_distance_m <= walking_limit:

        try:

            walking = await query_route(

                origin=origin,

                destination=destination,

                mode="walking",

                route_cache=route_cache,
            )

            if walking["distance_m"] <= walking_limit:

                return walking

        except AmapServiceError:

            pass

    # 步行超出限制时改用驾车路线
    return await query_route(

        origin=origin,

        destination=destination,

        mode="driving",

        route_cache=route_cache,
    )


# =====================================================
# 10. 计算游览时长
# =====================================================

def get_visit_minutes(
    activity: dict,
) -> int:

    start = datetime.strptime(
        activity["start_time"],
        "%H:%M",
    )

    end = datetime.strptime(
        activity["end_time"],
        "%H:%M",
    )

    minutes = int(
        (end - start).total_seconds() / 60
    )

    if minutes <= 0:

        raise ValueError(
            "游览时间必须大于0"
        )

    return minutes


# =====================================================
# 11. 优化单日行程
# =====================================================

async def optimize_daily_plan(
    daily: dict,
    requirements: dict,
    route_cache: dict,
) -> dict:

    original_activities = deepcopy(
        daily["activities"]
    )

    original_distance = calculate_route_distance(
        original_activities
    )

    ordered_activities = optimize_activity_order(
        original_activities
    )

    optimized_distance = calculate_route_distance(
        ordered_activities
    )

    start_time = (
        requirements.get("daily_start_time")
        or "09:00"
    )

    current_time = datetime.strptime(
        start_time,
        "%H:%M",
    )

    initial_date = current_time.date()

    updated_activities = []

    routes = []

    warnings = []

    total_travel_minutes = 0

    total_distance_m = 0.0

    total_walking_m = 0.0

    lunch_added = False

    for index, activity in enumerate(
        ordered_activities
    ):

        activity = deepcopy(activity)

        visit_minutes = get_visit_minutes(
            activity
        )

        if index == 0:

            activity["transport"] = (
                "从住宿地出发，待确认住宿位置"
            )

        else:

            previous = ordered_activities[index - 1]

            try:

                route = await choose_transport(

                    first=previous,

                    second=activity,

                    requirements=requirements,

                    route_cache=route_cache,
                )

                travel_minutes = route[
                    "duration_minutes"
                ]

                total_travel_minutes += travel_minutes

                total_distance_m += route[
                    "distance_m"
                ]

                if route["mode"] == "walking":

                    total_walking_m += route[
                        "distance_m"
                    ]

                activity["transport"] = (
                    f"{route['transport_type']}，"
                    f"约{travel_minutes}分钟"
                )

            except AmapServiceError as exc:

                travel_minutes = 0

                route = {

                    "mode": None,

                    "transport_type": "待核验",

                    "distance_m": None,

                    "distance_km": None,

                    "duration_minutes": None,

                    "verified": False,

                    "error": str(exc),
                }

                activity["transport"] = (
                    "交通路线查询失败，待重新核验"
                )

                warnings.append(
                    f"{previous['name']}至"
                    f"{activity['name']}路线查询失败"
                )

            route_detail = {

                "from_poi_id": previous["poi_id"],

                "to_poi_id": activity["poi_id"],

                "from_name": previous["name"],

                "to_name": activity["name"],

                **route,
            }

            routes.append(route_detail)

            # 加入实际交通时间
            current_time += timedelta(
                minutes=travel_minutes
            )

            # 额外预留15分钟缓冲
            current_time += timedelta(
                minutes=15
            )

            # 中午安排60分钟用餐
            if (
                not lunch_added
                and 11 <= current_time.hour <= 14
            ):

                current_time += timedelta(
                    minutes=60
                )

                lunch_added = True

        end_time = current_time + timedelta(
            minutes=visit_minutes
        )

        if (
            current_time.date() != initial_date
            or end_time.date() != initial_date
        ):

            raise ValueError(
                f"第{daily['day']}天行程跨越午夜"
            )

        activity["start_time"] = (
            current_time.strftime("%H:%M")
        )

        activity["end_time"] = (
            end_time.strftime("%H:%M")
        )

        updated_activities.append(activity)

        current_time = end_time

    return {

        **daily,

        "activities": updated_activities,

        "routes": routes,

        "route_summary": {

            "original_straight_distance_km": round(
                original_distance,
                2,
            ),

            "optimized_straight_distance_km": round(
                optimized_distance,
                2,
            ),

            "actual_distance_km": round(
                total_distance_m / 1000,
                2,
            ),

            "walking_distance_m": round(
                total_walking_m,
                1,
            ),

            "travel_minutes": total_travel_minutes,

            "route_count": len(routes),

            "all_routes_verified": all(
                route["verified"]
                for route in routes
            ),

            "end_time": current_time.strftime(
                "%H:%M"
            ),
        },

        "route_warnings": warnings,
    }


# =====================================================
# 12. 优化完整旅行方案
# =====================================================

async def optimize_travel_plan(
    plan: dict,
    requirements: dict,
    route_cache: dict,
) -> dict:

    optimized_plan = deepcopy(plan)

    optimized_days = []

    for daily in plan["daily_plans"]:

        result = await optimize_daily_plan(

            daily=daily,

            requirements=requirements,

            route_cache=route_cache,
        )

        optimized_days.append(result)

    total_routes = sum(
        len(day["routes"])
        for day in optimized_days
    )

    verified_routes = sum(

        1

        for day in optimized_days

        for route in day["routes"]

        if route["verified"]
    )

    optimized_plan["daily_plans"] = optimized_days

    optimized_plan["route_verified"] = (
        total_routes > 0
        and verified_routes == total_routes
    )

    optimized_plan["route_statistics"] = {

        "total_routes": total_routes,

        "verified_routes": verified_routes,

        "total_travel_minutes": sum(

            day["route_summary"]["travel_minutes"]

            for day in optimized_days
        ),

        "total_walking_distance_m": round(

            sum(

                day["route_summary"]["walking_distance_m"]

                for day in optimized_days
            ),

            1,
        ),

        "total_distance_km": round(

            sum(

                day["route_summary"]["actual_distance_km"]

                for day in optimized_days
            ),

            2,
        ),
    }

    return optimized_plan