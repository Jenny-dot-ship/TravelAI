import asyncio
import json

from app.services.amap_service import (
    amap_service,
    AmapServiceError,
)


def print_result(title: str, data: dict):

    print("\n" + "=" * 60)

    print(title)

    print("=" * 60)

    print(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        )
    )


async def main():

    try:

        # =============================================
        # 1. 地理编码
        # =============================================

        geo = await amap_service.geocode(
            address="成都市",
        )

        print_result(
            "测试1：成都地理编码",
            geo,
        )

        # =============================================
        # 2. 实时天气
        # =============================================

        weather = await amap_service.get_weather(
            city="成都市",
            weather_type="base",
        )

        print_result(
            "测试2：成都实时天气",
            weather,
        )

        # =============================================
        # 3. 天气预报
        # =============================================

        forecast = await amap_service.get_weather(
            city="成都市",
            weather_type="all",
        )

        print_result(
            "测试3：成都天气预报",
            forecast,
        )

        # =============================================
        # 4. 搜索景点
        # =============================================

        attractions = await amap_service.search_poi(
            city="成都",
            keywords="旅游景点",
            page_size=5,
        )

        print_result(
            "测试4：成都景点搜索",
            attractions,
        )

        # =============================================
        # 5. 搜索美食
        # =============================================

        food = await amap_service.search_poi(
            city="成都",
            keywords="火锅",
            page_size=3,
        )

        print_result(
            "测试5：成都火锅搜索",
            food,
        )

        # =============================================
        # 6. 搜索酒店
        # =============================================

        hotels = await amap_service.search_poi(
            city="成都",
            keywords="春熙路酒店",
            page_size=3,
        )

        print_result(
            "测试6：成都酒店搜索",
            hotels,
        )

        # =============================================
        # 7. 获取两个景点的坐标
        # =============================================

        start = await amap_service.search_poi(
            city="成都",
            keywords="武侯祠博物馆",
            page_size=1,
        )

        end = await amap_service.search_poi(
            city="成都",
            keywords="锦里古街",
            page_size=1,
        )

        if not start["pois"] or not end["pois"]:

            raise RuntimeError(
                "没有搜索到路线起点或终点"
            )

        origin = start["pois"][0]["location"]

        destination = end["pois"][0]["location"]

        if not origin or not destination:

            raise RuntimeError(
                "路线起点或终点缺少坐标"
            )

        print("\n起点：", start["pois"][0]["name"])

        print("起点坐标：", origin)

        print("终点：", end["pois"][0]["name"])

        print("终点坐标：", destination)

        # =============================================
        # 8. 步行路线
        # =============================================

        walking = await amap_service.plan_route(
            origin=origin,
            destination=destination,
            mode="walking",
        )

        print_result(
            "测试7：步行路线规划",
            walking,
        )

        # =============================================
        # 9. 驾车路线
        # =============================================

        driving = await amap_service.plan_route(
            origin=origin,
            destination=destination,
            mode="driving",
        )

        print_result(
            "测试8：驾车路线规划",
            driving,
        )

        # =============================================
        # 10. 检查核心结果
        # =============================================

        if not geo.get("adcode"):
            raise RuntimeError("缺少城市编码")

        if weather.get("temperature") is None:
            raise RuntimeError("缺少实时温度")

        if not forecast["forecasts"]:
            raise RuntimeError("没有获取到天气预报")

        if not attractions["pois"]:
            raise RuntimeError("没有获取到景点")

        if not food["pois"]:
            raise RuntimeError("没有获取到美食")

        if not hotels["pois"]:
            raise RuntimeError("没有获取到酒店")

        for result in [walking, driving]:

            if result["distance_m"] is None:
                raise RuntimeError("缺少路线距离")

            if result["duration_minutes"] is None:
                raise RuntimeError("缺少路线耗时")

        print("\n" + "=" * 60)

        print("Day 4 高德地图服务测试全部通过！")

        print("=" * 60)

    except (AmapServiceError, RuntimeError) as exc:

        print("\n测试失败：", str(exc))

        raise SystemExit(1)


if __name__ == "__main__":

    asyncio.run(main())