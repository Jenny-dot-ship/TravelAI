import math
from statistics import mean

from app.quality.plan_checker import check_plan_quality


def percentage(values):
    values = [
        value
        for value in values
        if value is not None
    ]

    if not values:
        return None

    return round(
        sum(bool(value) for value in values)
        / len(values) * 100,
        2
    )


def p95(values):
    if not values:
        return None

    ordered = sorted(values)

    index = math.ceil(len(ordered) * 0.95) - 1

    return round(ordered[index], 2)


def evaluate_parse(case, response):
    expected = case["expected"]

    requirements = response.get("requirements") or {}

    fields = []

    for key, expected_value in expected.items():
        if key in {
            "is_complete",
            "total_budget"
        }:
            actual = response.get(key)

        else:
            actual = requirements.get(key)

        fields.append({
            "field": key,
            "expected": expected_value,
            "actual": actual,
            "correct": actual == expected_value
        })

    correct = sum(
        item["correct"]
        for item in fields
    )

    return {
        "passed": correct == len(fields),
        "field_count": len(fields),
        "correct_fields": correct,
        "field_results": fields
    }


def evaluate_agent(case, response):
    expected_tools = set(
        case["expected"]["tools"]
    )

    tools_used = set(
        response.get("tools_used") or []
    )

    trace = response.get("trace") or []

    successful_tools = {
        item.get("tool_name")
        for item in trace

        if item.get("status") == "success"
    }

    tool_trace = [
        item
        for item in trace
        if item.get("tool_name")
    ]

    tool_selection_passed = (
        expected_tools.issubset(tools_used)
    )

    tool_execution_passed = (
        expected_tools.issubset(successful_tools)
    )

    return {
        "passed": (
            tool_selection_passed
            and tool_execution_passed
            and response.get("status") == "completed"
        ),

        "expected_tools": sorted(expected_tools),

        "actual_tools": sorted(tools_used),

        "missing_tools": sorted(
            expected_tools - tools_used
        ),

        "tool_selection_passed": tool_selection_passed,

        "tool_execution_passed": tool_execution_passed,

        "tool_calls": len(tool_trace),

        "successful_tool_calls": sum(
            item.get("status") == "success"
            for item in tool_trace
        )
    }


def evaluate_planner(case, response):
    expected = case["expected"]

    status = response.get("status")

    plan = response.get("plan") or {}

    expected_status = expected["status"]

    status_matched = status == expected_status

    result = {
        "expected_status": expected_status,

        "actual_status": status,

        "status_matched": status_matched,

        "retry_count": response.get(
            "retry_count", 0
        ) or 0,

        "plan_id": response.get("plan_id"),

        "passed": status_matched
    }

    if expected_status == "need_clarification":
        result["passed"] = (
            status_matched
            and bool(
                response.get("follow_up_questions")
            )
            and response.get("plan_id") is None
        )

        return result

    quality = check_plan_quality(
        plan,
        expected
    )

    result["quality"] = quality

    if expected_status == "constraints_unmet":
        result["passed"] = (
            status_matched
            and response.get("plan_id") is None
            and bool(plan)
            and quality["budget_valid"] is False
        )

        return result

    destination_matched = (
        plan.get("destination") ==
        expected.get("destination")
    )

    travelers_matched = (
        plan.get("travelers") ==
        expected.get("travelers")
    )

    result["destination_matched"] = (
        destination_matched
    )

    result["travelers_matched"] = (
        travelers_matched
    )

    result["passed"] = (
        status_matched
        and quality["passed"]
        and destination_matched
        and travelers_matched
        and response.get("plan_id") is not None
    )

    return result


def evaluate_case(case, response):
    case_type = case["type"]

    if case_type == "parse":
        return evaluate_parse(case, response)

    if case_type == "agent":
        return evaluate_agent(case, response)

    if case_type == "planner":
        return evaluate_planner(case, response)

    raise ValueError(
        f"未知评测类型：{case_type}"
    )


def summarize(results):
    parse_results = [
        item
        for item in results
        if item["type"] == "parse"
    ]

    agent_results = [
        item
        for item in results
        if item["type"] == "agent"
    ]

    planner_results = [
        item
        for item in results
        if item["type"] == "planner"
    ]

    normal_plans = [
        item
        for item in planner_results
        if item["expected"].get("status") == "completed"
    ]

    durations = [
        item["duration_ms"]
        for item in results
    ]

    planner_durations = [
        item["duration_ms"]
        for item in planner_results
    ]

    field_count = sum(
        len(item["expected"])
        for item in parse_results
    )

    correct_fields = sum(
        item["metrics"].get("correct_fields", 0)
        for item in parse_results
    )

    tool_calls = sum(
        item["metrics"].get("tool_calls", 0)
        for item in agent_results
    )

    successful_tool_calls = sum(
        item["metrics"].get(
            "successful_tool_calls", 0
        )
        for item in agent_results
    )

    def quality_value(item, key):
        return (
            item["metrics"]
            .get("quality", {})
            .get(key, False)
        )

    count_cases = [
        item
        for item in normal_plans
        if "daily_attractions" in item["expected"]
    ]

    return {
        "total_cases": len(results),

        "passed_cases": sum(
            item["metrics"].get("passed", False)
            for item in results
        ),

        "failed_cases": sum(
            not item["metrics"].get("passed", False)
            for item in results
        ),

        "overall_pass_rate": percentage([
            item["metrics"].get("passed", False)
            for item in results
        ]),

        "http_success_rate": percentage([
            item["http_success"]
            for item in results
        ]),

        "parse_field_accuracy": (
            round(
                correct_fields / field_count * 100,
                2
            )
            if field_count else None
        ),

        "parse_field_count": field_count,

        "tool_selection_rate": percentage([
            item["metrics"].get(
                "tool_selection_passed", False
            )
            for item in agent_results
        ]),

        "tool_execution_rate": (
            round(
                successful_tool_calls /
                tool_calls * 100,
                2
            )
            if tool_calls else None
        ),

        "tool_call_count": tool_calls,

        "planner_status_match_rate": percentage([
            item["metrics"].get(
                "status_matched", False
            )
            for item in planner_results
        ]),

        "normal_plan_completion_rate": percentage([
            item["metrics"].get(
                "actual_status"
            ) == "completed"
            for item in normal_plans
        ]),

        "budget_pass_rate": percentage([
            quality_value(item, "budget_valid")
            for item in normal_plans
        ]),

        "time_pass_rate": percentage([
            quality_value(item, "time_valid")
            for item in normal_plans
        ]),

        "daily_count_pass_rate": percentage([
            quality_value(item, "daily_count_valid")
            for item in count_cases
        ]),

        "cost_calculation_pass_rate": percentage([
            quality_value(item, "calculation_valid")
            for item in normal_plans
        ]),

        "average_retry_count": (
            round(
                mean([
                    item["metrics"].get(
                        "retry_count", 0
                    )
                    for item in planner_results
                ]),
                2
            )
            if planner_results else None
        ),

        "average_duration_ms": (
            round(mean(durations), 2)
            if durations else None
        ),

        "p95_duration_ms": p95(durations),

        "planner_average_duration_ms": (
            round(mean(planner_durations), 2)
            if planner_durations else None
        ),

        "planner_p95_duration_ms": p95(
            planner_durations
        )
    }