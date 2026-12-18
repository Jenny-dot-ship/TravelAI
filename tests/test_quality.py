from copy import deepcopy

from app.quality.plan_checker import check_plan_quality


def build_plan():
    return {
        "destination": "成都",

        "daily_plans": [
            {
                "day": 1,

                "activities": [
                    {
                        "name": "测试景点A",
                        "start_time": "09:00",
                        "end_time": "11:00"
                    },
                    {
                        "name": "测试景点B",
                        "start_time": "13:00",
                        "end_time": "15:00"
                    }
                ]
            }
        ],

        "budget_summary": {
            "total_budget": 1000,
            "activity_cost": 100,
            "meal_cost": 100,
            "hotel_cost": 200,
            "local_transport_cost": 50,
            "intercity_transport_cost": 0,
            "estimated_total": 450,
            "remaining_budget": 550
        }
    }


def test_normal_plan():
    result = check_plan_quality(
        build_plan(),

        {
            "days": 1,
            "daily_attractions": 2,
            "daily_start_time": "09:00"
        }
    )

    assert result["passed"] is True


def test_budget_exceeded():
    plan = build_plan()

    plan["budget_summary"]["total_budget"] = 100

    plan["budget_summary"]["remaining_budget"] = -350

    result = check_plan_quality(plan)

    assert result["budget_valid"] is False

    assert result["passed"] is False


def test_time_conflict():
    plan = build_plan()

    plan["daily_plans"][0]["activities"][1][
        "start_time"
    ] = "10:00"

    result = check_plan_quality(plan)

    assert result["time_valid"] is False


def test_duplicate_attractions():
    plan = build_plan()

    plan["daily_plans"][0]["activities"][1][
        "name"
    ] = "测试景点A"

    result = check_plan_quality(plan)

    assert result["duplicate_count"] == 1


def test_daily_count():
    result = check_plan_quality(
        build_plan(),

        {"daily_attractions": 3}
    )

    assert result["daily_count_valid"] is False


def test_departure_time():
    result = check_plan_quality(
        build_plan(),

        {"daily_start_time": "10:00"}
    )

    assert result["time_valid"] is False


def test_night_activity():
    plan = deepcopy(build_plan())

    plan["daily_plans"][0]["activities"][0][
        "name"
    ] = "双子塔夜景打卡点"

    result = check_plan_quality(plan)

    assert any(
        "17点" in warning
        for warning in result["warnings"]
    )


def test_cost_calculation():
    plan = build_plan()

    plan["budget_summary"]["estimated_total"] = 600

    result = check_plan_quality(plan)

    assert result["calculation_valid"] is False


def test_empty_plan():
    result = check_plan_quality({})

    assert result["passed"] is False