from typing import Any

from typing_extensions import TypedDict


class PlannerState(TypedDict, total=False):

    # =================================================
    # 1. 用户原始输入
    # =================================================

    user_id: int

    message: str

    # =================================================
    # 2. 需求解析结果
    # =================================================

    requirements: dict[str, Any]

    is_complete: bool

    total_budget: float | None

    missing_fields: list[str]

    follow_up_questions: list[str]

    # =================================================
    # 3. 目的地研究结果
    # =================================================

    weather: dict[str, Any]

    attractions: list[dict[str, Any]]

    restaurants: list[dict[str, Any]]

    hotels: list[dict[str, Any]]

    knowledge: list[dict[str, Any]]

    # =================================================
    # 4. 景点筛选结果
    # =================================================

    selected_attractions: list[dict[str, Any]]

    selection_reason: str

    # =================================================
    # 5. 行程生成结果
    # =================================================

    generated_plan: dict[str, Any]

    final_plan: dict[str, Any]

    # =================================================
    # 6. 数据库记录
    # =================================================

    requirement_id: int

    plan_id: int

    # =================================================
    # 7. 工作流运行状态
    # =================================================

    status: str

    response_message: str

    warnings: list[str]

    trace: list[dict[str, Any]]

    # =================================================
    # Day 9 路线优化
    # =================================================

    route_cache: dict[str, Any]

    # =================================================
    # Day 9 约束检查
    # =================================================

    validation_result: dict[str, Any]

    # =================================================
    # Day 9 Reflection重新规划
    # =================================================

    retry_count: int

    max_retries: int

    reflection_feedback: str

    optimization_history: list[dict[str, Any]]

    research_warnings: list[str]