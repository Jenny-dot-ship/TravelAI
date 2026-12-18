import asyncio

from unittest.mock import AsyncMock, patch

from app.services.route_optimizer import (
    haversine_distance,
    calculate_route_distance,
    optimize_activity_order,
    get_walking_limit,
    optimize_daily_plan,
)

from app.services.constraint_service import (
    check_budget,
    create_reflection,
)

from app.workflows.planner_graph import (
    route_after_constraints,
)


def test_distance():

    distance = haversine_distance(
        104.05,
        30.64,
        104.06,
        30.65,
    )

    print("测试1：景点距离计算")

    print(
        f"距离：{distance:.3f}公里"
    )

    assert distance > 0

    same_distance = haversine_distance(
        104.05,
        30.64,
        104.05,
        30.64,
    )

    assert same_distance == 0

    print("距离计算通过")


def test_route_order():

    activities = [

        {
            "name": "景点A",
            "location": "104.01,30.01",
        },

        {
            "name": "景点C",
            "location": "104.03,30.03",
        },

        {
            "name": "景点B",
            "location": "104.02,30.02",
        },
    ]

    before = calculate_route_distance(
        activities
    )

    optimized = optimize_activity_order(
        activities
    )

    after = calculate_route_distance(
        optimized
    )

    print("\n测试2：路线顺序优化")

    print(
        "优化前：",
        [item["name"] for item in activities],
    )

    print(
        "优化后：",
        [item["name"] for item in optimized],
    )

    print(
        f"优化前距离：{before:.3f}公里"
    )

    print(
        f"优化后距离：{after:.3f}公里"
    )

    assert after < before

    print("路线顺序优化通过")


def test_walking_limit():

    normal = {
        "special_requirements": []
    }

    elderly = {
        "special_requirements": [
            "携带老人",
            "不能长时间步行",
        ]
    }

    assert get_walking_limit(normal) == 1500

    assert get_walking_limit(elderly) == 500

    print("\n测试3：步行距离限制通过")


def test_budget():

    plan = {

        "budget_summary": {

            "total_budget": 300,

            "estimated_total": 1800,

            "meal_cost": 500,

            "hotel_cost": 800,

            "intercity_transport_cost": 0,
        }
    }

    requirements = {

        "days": 4,

        "include_transport": False,
    }

    issues = check_budget(
        plan,
        requirements,
    )

    print("\n测试4：预算超支检测")

    print(issues)

    assert any(
        item["code"] == "BUDGET_EXCEEDED"
        for item in issues
    )

    feedback = create_reflection(

        plan,

        {
            "issues": issues
        },
    )

    print("\n测试5：Reflection反馈")

    print(feedback)

    assert "1500" in feedback

    print("预算与Reflection测试通过")


def test_routing():

    passed_state = {

        "validation_result": {
            "passed": True,
        },

        "retry_count": 0,

        "max_retries": 2,
    }

    retry_state = {

        "validation_result": {
            "passed": False,
        },

        "retry_count": 1,

        "max_retries": 2,
    }

    stop_state = {

        "validation_result": {
            "passed": False,
        },

        "retry_count": 2,

        "max_retries": 2,
    }

    assert route_after_constraints(
        passed_state
    ) == "save"

    assert route_after_constraints(
        retry_state
    ) == "reflect"

    assert route_after_constraints(
        stop_state
    ) == "stop"

    print("\n测试6：LangGraph条件路由通过")


async def test_dynamic_time():

    daily = {

        "day": 1,

        "activities": [

            {

                "poi_id": "A",

                "name": "景点A",

                "location": "104.01,30.01",

                "start_time": "09:00",

                "end_time": "11:00",
            },

            {

                "poi_id": "B",

                "name": "景点B",

                "location": "104.05,30.05",

                "start_time": "12:30",

                "end_time": "14:30",
            },
        ],
    }

    requirements = {

        "daily_start_time": "09:00",

        "special_requirements": [],
    }

    mock_route = {

        "distance_m": 8000,

        "duration_seconds": 1500,
    }

    with patch(

        "app.services.route_optimizer."
        "amap_service.plan_route",

        new=AsyncMock(
            return_value=mock_route
        ),
    ):

        result = await optimize_daily_plan(

            daily,

            requirements,

            {},
        )

    second_activity = result[
        "activities"
    ][1]

    print("\n测试7：交通时间动态调整")

    print(
        "第二个景点开始时间：",
        second_activity["start_time"],
    )

    assert second_activity["start_time"] == "12:40"

    assert result[
        "route_summary"
    ]["travel_minutes"] == 25

    print("动态时间调整通过")


def main():

    print("=" * 60)

    print("TravelAI Day 9 独立测试")

    print("=" * 60)

    test_distance()

    test_route_order()

    test_walking_limit()

    test_budget()

    test_routing()

    asyncio.run(
        test_dynamic_time()
    )

    print("\n" + "=" * 60)

    print("Day 9 独立测试全部通过！")

    print("=" * 60)


if __name__ == "__main__":

    main()