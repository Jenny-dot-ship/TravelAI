from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any
import re


def to_minutes(value: str | None) -> int | None:
    if not value:
        return None

    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            result = datetime.strptime(str(value), fmt)

            return result.hour * 60 + result.minute

        except ValueError:
            continue

    return None


def to_decimal(value: Any) -> Decimal | None:
    if value is None:
        return None

    try:
        result = Decimal(str(value))

        if not result.is_finite():
            return None

        return result

    except (InvalidOperation, ValueError, TypeError):
        return None


def normalize_name(name: str) -> str:
    return re.sub(
        r"[\s\-·()（）]",
        "",
        str(name or "")
    ).lower()


def check_plan_quality(
    plan: dict,
    expected: dict | None = None
) -> dict:

    expected = expected or {}

    errors = []
    warnings = []

    daily_plans = plan.get("daily_plans") or []

    budget = plan.get("budget_summary") or {}

    seen_names = set()

    duplicate_count = 0

    activity_count = 0

    time_valid = True

    structure_valid = True

    daily_attractions = expected.get(
        "daily_attractions"
    )

    count_valid = (
        True if daily_attractions is not None else None
    )

    required_start = to_minutes(
        expected.get("daily_start_time")
    )

    expected_days = expected.get("days")

    if not daily_plans:
        structure_valid = False

        errors.append("旅行方案缺少每日行程")

    if (
        expected_days is not None
        and len(daily_plans) != expected_days
    ):
        structure_valid = False

        errors.append(
            f"预期{expected_days}天，"
            f"实际{len(daily_plans)}天"
        )

    for day_index, day in enumerate(
        daily_plans,
        start=1
    ):
        activities = day.get("activities") or []

        activity_count += len(activities)

        if not activities:
            structure_valid = False

            errors.append(
                f"第{day_index}天没有景点安排"
            )

        if daily_attractions is not None:
            if len(activities) != daily_attractions:
                count_valid = False

                errors.append(
                    f"第{day_index}天要求"
                    f"{daily_attractions}个景点，"
                    f"实际{len(activities)}个"
                )

        previous_end = None

        for index, activity in enumerate(
            activities,
            start=1
        ):
            name = activity.get("name") or ""

            normalized = normalize_name(name)

            if not normalized:
                structure_valid = False

                errors.append(
                    f"第{day_index}天"
                    f"第{index}个景点缺少名称"
                )

            elif normalized in seen_names:
                duplicate_count += 1

                warnings.append(
                    f"发现重复景点：{name}"
                )

            else:
                seen_names.add(normalized)

            start = to_minutes(
                activity.get("start_time")
            )

            end = to_minutes(
                activity.get("end_time")
            )

            if start is None or end is None:
                time_valid = False

                errors.append(
                    f"第{day_index}天"
                    f"{name}时间格式错误"
                )

                continue

            if start >= end:
                time_valid = False

                errors.append(
                    f"{name}结束时间必须晚于开始时间"
                )

            if (
                previous_end is not None
                and start < previous_end
            ):
                time_valid = False

                errors.append(
                    f"第{day_index}天"
                    f"{name}与上一景点时间冲突"
                )

            if (
                required_start is not None
                and index == 1
                and start < required_start
            ):
                time_valid = False

                errors.append(
                    f"第{day_index}天出发时间"
                    f"早于用户要求"
                )

            previous_end = end

            night_keywords = [
                "夜景",
                "夜游",
                "夜市",
                "灯光秀"
            ]

            if (
                any(
                    word in name
                    for word in night_keywords
                )
                and start < 17 * 60
            ):
                warnings.append(
                    f"{name}安排在17点以前，"
                    f"建议检查适宜游览时段"
                )

            special_requirements = expected.get(
                "special_requirements"
            ) or []

            description = str(
                activity.get("description") or ""
            )

            if any(
                "不爬山" in str(item)
                or "不能爬山" in str(item)
                for item in special_requirements
            ):
                if re.search(
                    r"登山|攀爬|徒步登顶",
                    name + description
                ):
                    warnings.append(
                        f"{name}可能不符合"
                        f"用户不爬山的要求"
                    )

    total_budget = to_decimal(
        budget.get("total_budget")
    )

    estimated_total = to_decimal(
        budget.get("estimated_total")
    )

    remaining_budget = to_decimal(
        budget.get("remaining_budget")
    )

    expected_budget = to_decimal(
        expected.get("total_budget")
    )

    budget_valid = True

    calculation_valid = True

    if (
        total_budget is None
        or estimated_total is None
    ):
        budget_valid = False

        calculation_valid = False

        errors.append("缺少有效的预算统计")

    else:
        if total_budget < 0 or estimated_total < 0:
            budget_valid = False

            errors.append("预算或预计费用不能为负数")

        if (
            expected_budget is not None
            and total_budget != expected_budget
        ):
            budget_valid = False

            errors.append(
                f"用户预算为{expected_budget}元，"
                f"方案预算为{total_budget}元"
            )

        limit = (
            expected_budget
            if expected_budget is not None
            else total_budget
        )

        if estimated_total > limit:
            budget_valid = False

            errors.append(
                f"预计超出预算"
                f"{estimated_total - limit:.2f}元"
            )

        if (
            remaining_budget is None
            or abs(
                total_budget -
                estimated_total -
                remaining_budget
            ) > Decimal("0.01")
        ):
            calculation_valid = False

            errors.append("剩余预算计算不一致")

        cost_fields = [
            "activity_cost",
            "meal_cost",
            "hotel_cost",
            "local_transport_cost",
            "intercity_transport_cost"
        ]

        costs = [
            to_decimal(budget.get(field))
            for field in cost_fields
        ]

        if any(value is None for value in costs):
            calculation_valid = False

            errors.append("费用分类不完整")

        elif any(value < 0 for value in costs):
            calculation_valid = False

            errors.append("出现负数费用")

        else:
            cost_sum = sum(costs, Decimal("0"))

            if abs(
                cost_sum - estimated_total
            ) > Decimal("0.01"):
                calculation_valid = False

                errors.append(
                    f"费用分类合计{cost_sum}元，"
                    f"预计总费用{estimated_total}元"
                )

    return {
        "passed": not errors,
        "structure_valid": structure_valid,
        "budget_valid": budget_valid,
        "calculation_valid": calculation_valid,
        "time_valid": time_valid,
        "daily_count_valid": count_valid,
        "duplicate_count": duplicate_count,
        "activity_count": activity_count,
        "errors": errors,
        "warnings": warnings
    }

def extract_daily_attractions(
    message: str
) -> int | None:

    mapping = {
        "一": 1,
        "二": 2,
        "两": 2,
        "三": 3,
        "四": 4,
        "五": 5,
        "六": 6
    }

    pattern = (
        r"(?:每天|每日|一天)"
        r".{0,8}?"
        r"([1-6一二两三四五六])"
        r"(?:个|处)"
        r"(?:主要|核心)?"
        r"景点"
    )

    match = re.search(
        pattern,
        message or ""
    )

    if not match:
        return None

    value = match.group(1)

    if value.isdigit():
        return int(value)

    return mapping.get(value)


def build_quality_feedback(
    plan: dict,
    requirements: dict,
    message: str
) -> dict:

    if hasattr(plan, "model_dump"):
        plan = plan.model_dump(mode="json")

    if hasattr(requirements, "model_dump"):
        requirements = requirements.model_dump(
            mode="json"
        )

    requirements = requirements or {}

    budget = requirements.get("budget")

    budget_type = requirements.get("budget_type")

    travelers = requirements.get("travelers")

    total_budget = requirements.get("total_budget")

    if total_budget is None and budget is not None:
        if budget_type == "per_person":
            if travelers:
                total_budget = (
                    Decimal(str(budget))
                    * Decimal(str(travelers))
                )

        elif budget_type == "total":
            total_budget = budget

    expected = {
        "days": requirements.get("days"),

        "daily_start_time": requirements.get(
            "daily_start_time"
        ),

        "special_requirements": requirements.get(
            "special_requirements"
        ) or [],

        "total_budget": total_budget,

        "daily_attractions":
            extract_daily_attractions(message)
    }

    return check_plan_quality(
        plan=plan,
        expected=expected
    )