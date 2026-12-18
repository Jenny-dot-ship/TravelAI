import time

from copy import deepcopy

from app.workflows.planner_state import (
    PlannerState,
)

from app.workflows.planner_nodes import (
    make_trace,
)

from app.services.route_optimizer import (
    optimize_travel_plan,
)

from app.services.constraint_service import (
    evaluate_plan,
    create_reflection,
)


# =====================================================
# 1. 路线优化节点
# =====================================================

async def route_optimization_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    route_cache = dict(
        state.get("route_cache", {})
    )

    try:

        optimized_plan = await optimize_travel_plan(

            plan=state["final_plan"],

            requirements=state["requirements"],

            route_cache=route_cache,
        )

    except ValueError as exc:

        return {

            "status": "failed",

            "response_message": str(exc),

            "route_cache": route_cache,

            "trace": make_trace(

                state,

                "route_optimization",

                start_time,

                str(exc),

                status="failed",
            ),
        }

    stats = optimized_plan[
        "route_statistics"
    ]

    warnings = list(
        state.get("warnings", [])
    )

    for daily in optimized_plan["daily_plans"]:

        warnings.extend(
            daily.get("route_warnings", [])
        )

    warnings = list(
        dict.fromkeys(warnings)
    )

    optimized_plan["warnings"] = warnings

    route_status = "success"

    if (
        stats["verified_routes"]
        < stats["total_routes"]
    ):

        route_status = "partial"

    return {

        "final_plan": optimized_plan,

        "route_cache": route_cache,

        "warnings": warnings,

        "trace": make_trace(

            state,

            "route_optimization",

            start_time,

            f"核验路线"
            f"{stats['verified_routes']}/"
            f"{stats['total_routes']}，"
            f"累计交通耗时"
            f"{stats['total_travel_minutes']}分钟",

            status=route_status,
        ),
    }


# =====================================================
# 2. 约束检查节点
# =====================================================

def constraint_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    plan = deepcopy(
        state["final_plan"]
    )

    validation = evaluate_plan(

        plan=plan,

        requirements=state["requirements"],
    )

    retry_count = state.get(
        "retry_count",
        0,
    )

    history = list(
        state.get("optimization_history", [])
    )

    history.append({

        "round": retry_count + 1,

        "estimated_total": (
            plan["budget_summary"]["estimated_total"]
        ),

        "within_budget": (
            plan["budget_summary"]["within_budget"]
        ),

        "total_travel_minutes": (
            plan["route_statistics"]["total_travel_minutes"]
        ),

        "issue_count": validation["issue_count"],

        "issues": validation["issues"],

        "passed": validation["passed"],
    })

    plan["constraint_check"] = validation

    plan["optimization_history"] = history

    plan["retry_count"] = retry_count

    if validation["passed"]:

        detail = "预算及时间约束检查通过"

        status = "success"

    else:

        detail = (
            f"发现{validation['issue_count']}项"
            "未满足的约束"
        )

        status = "partial"

    print("\n约束检查结果：")

    print(validation)

    return {

        "final_plan": plan,

        "validation_result": validation,

        "optimization_history": history,

        "trace": make_trace(

            state,

            "constraint_check",

            start_time,

            detail,

            status=status,
        ),
    }


# =====================================================
# 3. Reflection反思节点
# =====================================================

def reflection_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    feedback = create_reflection(

        plan=state["final_plan"],

        validation=state["validation_result"],
    )

    retry_count = state.get(
        "retry_count",
        0,
    ) + 1

    print("\n" + "=" * 60)

    print(
        f"触发第{retry_count}次Reflection重新规划"
    )

    print(feedback)

    print("=" * 60)

    return {

        "retry_count": retry_count,

        "reflection_feedback": feedback,

        "trace": make_trace(

            state,

            "reflection",

            start_time,

            f"生成优化反馈，准备第"
            f"{retry_count}次重新规划",
        ),
    }


# =====================================================
# 4. 约束无法满足节点
# =====================================================

def constraint_failed_node(
    state: PlannerState,
) -> dict:

    start_time = time.perf_counter()

    validation = state["validation_result"]

    issues = validation["issues"]

    warnings = list(
        state.get("warnings", [])
    )

    for issue in issues:

        warnings.append(
            issue["message"]
        )

    warnings = list(
        dict.fromkeys(warnings)
    )

    final_plan = deepcopy(
        state["final_plan"]
    )

    final_plan["warnings"] = warnings

    final_plan["draft_only"] = True

    return {

        "status": "constraints_unmet",

        "response_message": (
            "已达到最大重新规划次数，"
            "当前旅行草案仍存在未满足的约束，"
            "请调整预算或旅行需求。"
        ),

        "final_plan": final_plan,

        "warnings": warnings,

        "trace": make_trace(

            state,

            "constraints_unmet",

            start_time,

            f"仍有{len(issues)}项约束未满足",

            status="failed",
        ),
    }