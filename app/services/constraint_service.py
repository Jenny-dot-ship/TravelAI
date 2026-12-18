from decimal import Decimal

from app.services.route_optimizer import (
    get_walking_limit,
    MAX_DAILY_END_TIME,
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
# 2. 预算检查
# =====================================================

def check_budget(
    plan: dict,
    requirements: dict,
) -> list[dict]:

    issues = []

    budget_summary = plan["budget_summary"]

    budget = money(
        budget_summary["total_budget"]
    )

    estimated_total = money(
        budget_summary["estimated_total"]
    )

    if estimated_total > budget:

        difference = estimated_total - budget

        issues.append({

            "code": "BUDGET_EXCEEDED",

            "message": (
                f"当前预计费用为{estimated_total}元，"
                f"超过预算{difference}元"
            ),

            "suggestion": (
                "优先选择免费景点、优化住宿区域、"
                "减少不必要的交通及餐饮开支，"
                "不得通过虚构费用满足预算。"
            ),
        })

    # 判断费用是否明显缺失
    if money(budget_summary["meal_cost"]) <= 0:

        issues.append({

            "code": "MISSING_MEAL_COST",

            "message": "行程缺少餐饮费用",

            "suggestion": "补充合理的餐饮费用估算。",
        })

    if (
        requirements["days"] > 1
        and money(budget_summary["hotel_cost"]) <= 0
    ):

        issues.append({

            "code": "MISSING_HOTEL_COST",

            "message": "多日旅行缺少住宿费用估算",

            "suggestion": "补充实际旅行天数对应的住宿费用。",
        })

    if (
        requirements.get("include_transport") is True
        and money(
            budget_summary["intercity_transport_cost"]
        ) <= 0
    ):

        issues.append({

            "code": "MISSING_INTERCITY_COST",

            "message": "预算要求包含往返交通但未提供费用",

            "suggestion": "补充所有人的往返交通费用估算。",
        })

    return issues


# =====================================================
# 3. 行程时间及步行距离检查
# =====================================================

def check_schedule(
    plan: dict,
    requirements: dict,
) -> list[dict]:

    issues = []

    earliest_time = (
        requirements.get("daily_start_time")
        or "09:00"
    )

    walking_limit = get_walking_limit(
        requirements
    )

    for daily in plan["daily_plans"]:

        day_number = daily["day"]

        activities = daily["activities"]

        routes = daily.get("routes", [])

        if not activities:

            issues.append({

                "code": "EMPTY_DAY",

                "message": f"第{day_number}天没有活动",

                "suggestion": "重新分配景点。",
            })

            continue

        if activities[0]["start_time"] < earliest_time:

            issues.append({

                "code": "START_TOO_EARLY",

                "message": (
                    f"第{day_number}天开始时间"
                    "早于用户要求"
                ),

                "suggestion": "调整出发时间。",
            })

        if (
            activities[-1]["end_time"]
            > MAX_DAILY_END_TIME
        ):

            issues.append({

                "code": "END_TOO_LATE",

                "message": (
                    f"第{day_number}天结束时间为"
                    f"{activities[-1]['end_time']}，"
                    "超出每日游览时间限制"
                ),

                "suggestion": (
                    "减少当天景点数量或选择距离更近的景点。"
                ),
            })

        if (
            requirements.get("pace") == "轻松"
            and len(activities) > 2
        ):

            issues.append({

                "code": "TOO_MANY_ACTIVITIES",

                "message": (
                    f"第{day_number}天景点数量超过轻松旅行限制"
                ),

                "suggestion": "每天安排1至2个主要景点。",
            })

        for index in range(1, len(activities)):

            previous = activities[index - 1]

            current = activities[index]

            if (
                current["start_time"]
                < previous["end_time"]
            ):

                issues.append({

                    "code": "TIME_CONFLICT",

                    "message": (
                        f"第{day_number}天存在活动时间重叠"
                    ),

                    "suggestion": "重新安排行程时间。",
                })

        for route in routes:

            if not route["verified"]:

                issues.append({

                    "code": "ROUTE_UNVERIFIED",

                    "message": (
                        f"第{day_number}天"
                        f"{route['from_name']}至"
                        f"{route['to_name']}"
                        "的交通路线未核验"
                    ),

                    "suggestion": (
                        "调整景点组合或重新查询交通路线。"
                    ),
                })

                continue

            if (
                route["mode"] == "walking"
                and route["distance_m"] > walking_limit
            ):

                issues.append({

                    "code": "WALKING_TOO_LONG",

                    "message": (
                        f"第{day_number}天单段步行距离"
                        f"超过{walking_limit}米"
                    ),

                    "suggestion": (
                        "减少步行距离或使用驾车交通方式。"
                    ),
                })

    return issues


# =====================================================
# 4. 统一约束检查
# =====================================================

def evaluate_plan(
    plan: dict,
    requirements: dict,
) -> dict:

    budget_issues = check_budget(
        plan,
        requirements,
    )

    schedule_issues = check_schedule(
        plan,
        requirements,
    )

    issues = budget_issues + schedule_issues

    return {

        "passed": len(issues) == 0,

        "issue_count": len(issues),

        "budget_passed": len(budget_issues) == 0,

        "schedule_passed": len(schedule_issues) == 0,

        "issues": issues,
    }


# =====================================================
# 5. 生成Reflection反馈
# =====================================================

def create_reflection(
    plan: dict,
    validation: dict,
) -> str:

    budget = plan["budget_summary"]

    lines = [

        "上一轮旅行方案未能满足全部约束。",

        f"用户总预算：{budget['total_budget']}元。",

        f"上一轮估算总费用："
        f"{budget['estimated_total']}元。",

        "发现以下问题：",
    ]

    for index, issue in enumerate(

        validation["issues"],

        start=1,
    ):

        lines.append(
            f"{index}. {issue['message']}"
        )

        lines.append(
            f"调整建议：{issue['suggestion']}"
        )

    lines.extend([

        "请根据以上反馈重新生成完整旅行行程。",

        "保留原始目的地、人数、旅行日期和核心偏好。",

        "优先重新组合景点，减少跨区域交通。",

        "不得为了满足预算删除必要的住宿和餐饮费用。",

        "不得自行虚构免费住宿、免费交通或异常低价。",

        "如果预算确实无法满足，仍应给出合理费用估算。",
    ])

    return "\n".join(lines)