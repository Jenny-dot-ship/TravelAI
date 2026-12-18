from copy import deepcopy

from decimal import Decimal

from app.services.route_optimizer import (
    optimize_daily_plan,
)

from app.services.constraint_service import (
    evaluate_plan,
)


# =====================================================
# 1. 金额处理
# =====================================================

def money(value) -> Decimal:

    return Decimal(
        str(value)
    ).quantize(
        Decimal("0.01")
    )


# =====================================================
# 2. 获取指定日期的行程
# =====================================================

def find_day(
    plan: dict,
    day_number: int | None,
) -> dict:

    if day_number is None:

        raise ValueError(
            "请说明希望修改旅行的第几天。"
        )

    for daily in plan["daily_plans"]:

        if daily["day"] == day_number:

            return daily

    raise ValueError(
        f"当前旅行方案没有第{day_number}天。"
    )


# =====================================================
# 3. 修改预算
# =====================================================

def adjust_budget(
    plan: dict,
    requirements: dict,
    action: dict,
) -> str:

    old_budget = money(
        plan["budget_summary"]["total_budget"]
    )

    delta = action.get(
        "budget_delta"
    )

    new_value = action.get(
        "new_budget"
    )

    if (
        delta is not None
        and new_value is not None
    ):

        raise ValueError(
            "请明确预算是增加金额还是修改为指定金额。"
        )

    if new_value is not None:

        new_budget = money(
            new_value
        )

    elif delta is not None:

        new_budget = (
            old_budget + money(delta)
        )

    else:

        raise ValueError(
            "请提供具体的预算调整金额。"
        )

    if new_budget <= 0:

        raise ValueError(
            "旅行总预算必须大于0元。"
        )

    if new_budget >= Decimal(
        "100000000000000"
    ):

        raise ValueError(
            "预算金额超出数据库支持范围。"
        )

    plan["budget_summary"]["total_budget"] = float(
        new_budget
    )

    requirements["budget"] = float(
        new_budget
    )

    requirements["budget_type"] = "total"

    return (
        f"旅行总预算由{old_budget:.2f}元"
        f"调整为{new_budget:.2f}元。"
    )


# =====================================================
# 4. 删除指定日期的景点
# =====================================================

def remove_attraction(
    plan: dict,
    action: dict,
) -> tuple[int, str]:

    day_number = action.get(
        "day"
    )

    daily = find_day(
        plan,
        day_number,
    )

    activities = daily["activities"]

    attraction_name = action.get(
        "attraction_name"
    )

    remove_count = action.get(
        "remove_count",
        1,
    )

    if attraction_name:

        matches = [

            index

            for index, activity in enumerate(
                activities
            )

            if attraction_name in activity["name"]
        ]

        if not matches:

            raise ValueError(
                f"第{day_number}天没有找到"
                f"景点{attraction_name}。"
            )

        if len(matches) > 1:

            raise ValueError(
                "找到多个名称相似的景点，"
                "请提供完整景点名称。"
            )

        if len(activities) <= 1:

            raise ValueError(
                f"第{day_number}天只有一个景点，"
                "当前版本要求每天至少保留一个景点。"
            )

        removed = activities.pop(
            matches[0]
        )

        removed_names = [
            removed["name"]
        ]

    else:

        if len(activities) <= remove_count:

            raise ValueError(
                f"第{day_number}天当前有"
                f"{len(activities)}个景点，"
                "请至少保留一个景点。"
            )

        # 没有指定景点时，优先移除当天最后的活动
        removed_names = [

            item["name"]

            for item in activities[-remove_count:]
        ]

        del activities[-remove_count:]

    daily["theme"] = (
        "、".join(
            activity["name"]
            for activity in activities
        )
        + "游览"
    )

    return (

        day_number,

        f"第{day_number}天已移除："
        f"{'、'.join(removed_names)}。",
    )


# =====================================================
# 5. 修改指定日期的出发时间
# =====================================================

def change_start_time(
    plan: dict,
    action: dict,
) -> tuple[int, str]:

    day_number = action.get(
        "day"
    )

    daily = find_day(
        plan,
        day_number,
    )

    new_start_time = action.get(
        "new_start_time"
    )

    if not new_start_time:

        raise ValueError(
            "请提供新的出发时间。"
        )

    old_start_time = daily[
        "activities"
    ][0]["start_time"]

    daily["custom_start_time"] = (
        new_start_time
    )

    return (

        day_number,

        f"第{day_number}天的出发时间由"
        f"{old_start_time}调整为{new_start_time}。",
    )


# =====================================================
# 6. 重新计算所有费用
# =====================================================

def recalculate_budget(
    plan: dict,
) -> None:

    activity_total = Decimal("0")

    meal_total = Decimal("0")

    hotel_total = Decimal("0")

    transport_total = Decimal("0")

    for daily in plan["daily_plans"]:

        activity_cost = sum(

            (
                money(
                    item["estimated_cost"]
                )

                for item in daily["activities"]
            ),

            Decimal("0"),
        )

        meal_cost = money(
            daily["meal_cost"]
        )

        hotel_cost = money(
            daily["hotel_cost"]
        )

        transport_cost = money(
            daily["local_transport_cost"]
        )

        daily_total = (

            activity_cost
            + meal_cost
            + hotel_cost
            + transport_cost
        )

        daily["daily_estimated_cost"] = float(
            daily_total
        )

        activity_total += activity_cost

        meal_total += meal_cost

        hotel_total += hotel_cost

        transport_total += transport_cost

    budget = plan["budget_summary"]

    intercity_cost = money(
        budget.get(
            "intercity_transport_cost",
            0,
        )
    )

    estimated_total = (

        activity_total
        + meal_total
        + hotel_total
        + transport_total
        + intercity_cost
    )

    total_budget = money(
        budget["total_budget"]
    )

    remaining = (
        total_budget - estimated_total
    )

    budget.update({

        "activity_cost": float(activity_total),

        "meal_cost": float(meal_total),

        "hotel_cost": float(hotel_total),

        "local_transport_cost": float(
            transport_total
        ),

        "estimated_total": float(
            estimated_total
        ),

        "remaining_budget": float(
            remaining
        ),

        "within_budget": remaining >= 0,
    })


# =====================================================
# 7. 重新统计路线数据
# =====================================================

def recalculate_route_statistics(
    plan: dict,
) -> None:

    routes = [

        route

        for daily in plan["daily_plans"]

        for route in daily.get(
            "routes",
            [],
        )
    ]

    verified = [

        route

        for route in routes

        if route.get("verified")
    ]

    expected_count = sum(

        max(
            0,
            len(daily["activities"]) - 1,
        )

        for daily in plan["daily_plans"]
    )

    plan["route_statistics"] = {

        "total_routes": expected_count,

        "verified_routes": len(verified),

        "total_travel_minutes": sum(

            route["duration_minutes"]

            for route in verified
        ),

        "total_walking_distance_m": round(

            sum(

                route["distance_m"]

                for route in verified

                if route["mode"] == "walking"
            ),

            1,
        ),

        "total_distance_km": round(

            sum(

                route["distance_m"]

                for route in verified
            ) / 1000,

            2,
        ),
    }

    plan["route_verified"] = (

        expected_count > 0

        and len(verified) == expected_count
    )


# =====================================================
# 8. 统一旅行方案修改服务
# =====================================================

async def edit_travel_plan(
    original_plan: dict,
    original_requirements: dict,
    actions: list[dict],
) -> dict:

    # 深拷贝，保证修改失败时不会污染原始状态
    plan = deepcopy(
        original_plan
    )

    requirements = deepcopy(
        original_requirements
    )

    changes = []

    affected_days = set()

    route_cache = {}

    # ================================================
    # 处理每一个修改操作
    # ================================================

    for action in actions:

        action_type = action["action"]

        if action_type == "adjust_budget":

            detail = adjust_budget(

                plan,

                requirements,

                action,
            )

            changes.append(detail)

        elif action_type == "remove_attraction":

            day_number, detail = remove_attraction(

                plan,

                action,
            )

            affected_days.add(day_number)

            changes.append(detail)

        elif action_type == "change_start_time":

            day_number, detail = change_start_time(

                plan,

                action,
            )

            affected_days.add(day_number)

            changes.append(detail)

        elif action_type == "show_plan":

            continue

        else:

            raise ValueError(
                action.get("clarification")
                or "请明确希望如何修改旅行方案。"
            )

    # ================================================
    # 只重新计算发生变化的日期
    # ================================================

    for day_number in sorted(
        affected_days
    ):

        daily = find_day(
            plan,
            day_number,
        )

        day_requirements = deepcopy(
            requirements
        )

        if daily.get("custom_start_time"):

            day_requirements[
                "daily_start_time"
            ] = daily["custom_start_time"]

        optimized_day = await optimize_daily_plan(

            daily=daily,

            requirements=day_requirements,

            route_cache=route_cache,
        )

        for index, item in enumerate(
            plan["daily_plans"]
        ):

            if item["day"] == day_number:

                plan["daily_plans"][index] = (
                    optimized_day
                )

                break

    # ================================================
    # 重新计算费用与路线统计
    # ================================================

    recalculate_budget(plan)

    recalculate_route_statistics(plan)

    # ================================================
    # 复用Day 9约束校验
    # ================================================

    validation = evaluate_plan(

        plan=plan,

        requirements=requirements,
    )

    stats = plan["route_statistics"]

    if (
        stats["verified_routes"]
        != stats["total_routes"]
        and not any(
            issue["code"] == "ROUTE_UNVERIFIED"
            for issue in validation["issues"]
        )
    ):

        validation["issues"].append({

            "code": "ROUTE_UNVERIFIED",

            "message": "当前方案中存在尚未核验的交通路线",

            "suggestion": "请重新核验路线。",
        })

        validation["schedule_passed"] = False

        validation["passed"] = False

        validation["issue_count"] = len(
            validation["issues"]
        )

    # 更新警告信息
    previous_warnings = [

        warning

        for warning in plan.get(
            "warnings",
            [],
        )

        if "超出预算" not in warning

        and "路线查询失败" not in warning

        and warning not in [
            item.get("message")
            for item in plan.get(
                "constraint_check",
                {},
            ).get("issues", [])
        ]
    ]

    current_warnings = [

        item["message"]

        for item in validation["issues"]
    ]

    plan["warnings"] = list(

        dict.fromkeys(

            previous_warnings
            + current_warnings
        )
    )

    plan["constraint_check"] = validation

    plan["draft_only"] = not validation["passed"]

    if affected_days:

        plan["overview"] = (
            f"{plan['destination']}"
            f"{plan['days']}天旅行方案，"
            "已根据最新要求调整行程。"
        )

        plan["selection_reason"] = (
            "已根据用户最新要求调整景点安排。"
        )

    plan["last_changes"] = changes

    return {

        "plan": plan,

        "requirements": requirements,

        "changes": changes,

        "validation_result": validation,
    }