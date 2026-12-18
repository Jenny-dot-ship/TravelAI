import time

from langgraph.graph import (
    StateGraph,
    START,
    END,
)

from app.workflows.planner_state import (
    PlannerState,
)

from app.workflows.planner_nodes import (
    parse_node,
    clarification_node,
    research_node,
    selection_node,
    itinerary_node,
    validation_node,
    save_node,
    failure_node,
)

from app.workflows.optimization_nodes import (
    route_optimization_node,
    constraint_node,
    reflection_node,
    constraint_failed_node,
)

from app.schemas.planner import (
    PlannerResponse,
)


# =====================================================
# 1. 最大重新规划次数
# =====================================================

MAX_RETRIES = 2


# =====================================================
# 2. 需求解析条件路由
# =====================================================

def route_after_parse(
    state: PlannerState,
) -> str:

    if state.get("status") == "failed":

        return "failed"

    if not state.get("is_complete", False):

        return "clarify"

    return "research"


# =====================================================
# 3. 目的地研究条件路由
# =====================================================

def route_after_research(
    state: PlannerState,
) -> str:

    if state.get("status") == "failed":

        return "failed"

    return "select"


# =====================================================
# 4. 路线优化后的条件路由
# =====================================================

def route_after_optimization(
    state: PlannerState,
) -> str:

    if state.get("status") == "failed":

        return "failed"

    return "check"


# =====================================================
# 5. 约束校验条件路由
# =====================================================

def route_after_constraints(
    state: PlannerState,
) -> str:

    validation = state["validation_result"]

    if validation["passed"]:

        return "save"

    retry_count = state.get(
        "retry_count",
        0,
    )

    max_retries = state.get(
        "max_retries",
        MAX_RETRIES,
    )

    if retry_count >= max_retries:

        return "stop"

    return "reflect"


# =====================================================
# 6. 构建LangGraph
# =====================================================

def build_planner_graph():

    graph = StateGraph(
        PlannerState
    )

    # =================================================
    # 注册原有节点
    # =================================================

    graph.add_node(
        "parse_requirements",
        parse_node,
    )

    graph.add_node(
        "clarification",
        clarification_node,
    )

    graph.add_node(
        "destination_research",
        research_node,
    )

    graph.add_node(
        "select_attractions",
        selection_node,
    )

    graph.add_node(
        "generate_itinerary",
        itinerary_node,
    )

    graph.add_node(
        "validate_itinerary",
        validation_node,
    )

    graph.add_node(
        "save_plan",
        save_node,
    )

    graph.add_node(
        "failure",
        failure_node,
    )

    # =================================================
    # 注册Day 9新增节点
    # =================================================

    graph.add_node(
        "route_optimization",
        route_optimization_node,
    )

    graph.add_node(
        "constraint_check",
        constraint_node,
    )

    graph.add_node(
        "reflection",
        reflection_node,
    )

    graph.add_node(
        "constraints_unmet",
        constraint_failed_node,
    )

    # =================================================
    # 入口
    # =================================================

    graph.add_edge(
        START,
        "parse_requirements",
    )

    # =================================================
    # 需求条件路由
    # =================================================

    graph.add_conditional_edges(

        "parse_requirements",

        route_after_parse,

        {
            "clarify": "clarification",

            "research": "destination_research",

            "failed": "failure",
        },
    )

    graph.add_edge(
        "clarification",
        END,
    )

    # =================================================
    # 目的地研究路由
    # =================================================

    graph.add_conditional_edges(

        "destination_research",

        route_after_research,

        {
            "select": "select_attractions",

            "failed": "failure",
        },
    )

    graph.add_edge(
        "select_attractions",
        "generate_itinerary",
    )

    # =================================================
    # 行程生成及基础校验
    # =================================================

    graph.add_edge(
        "generate_itinerary",
        "validate_itinerary",
    )

    # =================================================
    # Day 9 路线优化
    # =================================================

    graph.add_edge(
        "validate_itinerary",
        "route_optimization",
    )

    graph.add_conditional_edges(

        "route_optimization",

        route_after_optimization,

        {

            "check": "constraint_check",

            "failed": "failure",
        },
    )

    # =================================================
    # Day 9 约束检查条件分支
    # =================================================

    graph.add_conditional_edges(

        "constraint_check",

        route_after_constraints,

        {

            "save": "save_plan",

            "reflect": "reflection",

            "stop": "constraints_unmet",
        },
    )

    # =================================================
    # Day 9 Reflection反馈循环
    # =================================================

    graph.add_edge(
        "reflection",
        "generate_itinerary",
    )

    # =================================================
    # 结束节点
    # =================================================

    graph.add_edge(
        "save_plan",
        END,
    )

    graph.add_edge(
        "failure",
        END,
    )

    graph.add_edge(
        "constraints_unmet",
        END,
    )

    return graph.compile()


# =====================================================
# 7. 编译全局工作流
# =====================================================

planner_graph = build_planner_graph()


# =====================================================
# 8. 运行旅行规划
# =====================================================

async def run_planner(
    message: str,
    user_id: int,
) -> PlannerResponse:

    start_time = time.perf_counter()

    initial_state: PlannerState = {

        "user_id": user_id,

        "message": message,

        "status": "running",

        "trace": [],

        "warnings": [],

        "follow_up_questions": [],

        # Day 9 新增状态
        "retry_count": 0,

        "max_retries": MAX_RETRIES,

        "reflection_feedback": "",

        "optimization_history": [],

        "route_cache": {},
    }

    result = await planner_graph.ainvoke(

        initial_state,

        config={

            "recursion_limit": 40,
        },
    )

    total_duration_ms = round(

        (
            time.perf_counter()
            - start_time
        ) * 1000,

        2,
    )

    return PlannerResponse(

        status=result["status"],

        user_id=user_id,

        requirement_id=result.get(
            "requirement_id"
        ),

        plan_id=result.get(
            "plan_id"
        ),

        message=result.get(
            "response_message",
            "",
        ),

        requirements=result.get(
            "requirements"
        ),

        follow_up_questions=result.get(
            "follow_up_questions",
            [],
        ),

        plan=result.get(
            "final_plan"
        ),

        warnings=result.get(
            "warnings",
            [],
        ),

        retry_count=result.get(
            "retry_count",
            0,
        ),

        validation_result=result.get(
            "validation_result"
        ),

        optimization_history=result.get(
            "optimization_history",
            [],
        ),

        trace=result.get(
            "trace",
            [],
        ),

        total_duration_ms=total_duration_ms,
    )