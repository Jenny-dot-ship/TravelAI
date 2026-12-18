from typing import Any

from typing_extensions import TypedDict


class SessionState(TypedDict, total=False):

    # =================================================
    # 1. 会话身份
    # =================================================

    thread_id: str

    user_id: int

    original_plan_id: int

    # =================================================
    # 2. 当前旅行状态
    # =================================================

    requirements: dict[str, Any]

    plan: dict[str, Any]

    # =================================================
    # 3. 对话信息
    # =================================================

    user_message: str

    messages: list[dict[str, Any]]

    answer: str

    # =================================================
    # 4. 意图及修改记录
    # =================================================

    actions: list[dict[str, Any]]

    changes: list[str]

    # =================================================
    # 5. 工作流状态
    # =================================================

    status: str

    turn_count: int

    version: int

    validation_result: dict[str, Any]