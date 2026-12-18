from typing import Literal, Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


# =====================================================
# 1. 创建旅行会话
# =====================================================

class CreateSessionRequest(BaseModel):

    plan_id: int = Field(
        gt=0,
        description="已有旅行方案ID",
    )


# =====================================================
# 2. 多轮对话请求
# =====================================================

class SessionChatRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    message: str = Field(
        min_length=1,
        max_length=2000,
        description="用户修改旅行方案的需求",
    )


# =====================================================
# 3. 用户意图结构
# =====================================================

class EditIntent(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    action: Literal[
        "adjust_budget",
        "remove_attraction",
        "change_start_time",
        "show_plan",
        "clarify",
    ]

    day: int | None = Field(
        default=None,
        ge=1,
        description="需要修改的旅行日期编号",
    )

    budget_delta: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="预算增减金额，增加为正，减少为负",
    )

    new_budget: float | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="直接设置新的总预算",
    )

    new_start_time: str | None = Field(
        default=None,
        pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$",
        description="新的出发时间",
    )

    remove_count: int = Field(
        default=1,
        ge=1,
        le=4,
    )

    attraction_name: str | None = Field(
        default=None,
        min_length=1,
        description="需要删除的具体景点名称",
    )

    clarification: str | None = None


# =====================================================
# 4. 支持一句话包含多个修改意图
# =====================================================

class EditIntentResult(BaseModel):

    actions: list[EditIntent] = Field(
        min_length=1,
        max_length=5,
    )


# =====================================================
# 5. 会话响应
# =====================================================

class SessionResponse(BaseModel):

    thread_id: str

    user_id: int

    original_plan_id: int

    turn_count: int

    version: int

    status: str

    answer: str

    requirements: dict[str, Any]

    plan: dict[str, Any]

    changes: list[str] = Field(
        default_factory=list
    )

    validation_result: dict[str, Any] = Field(
        default_factory=dict
    )

    messages: list[dict[str, Any]] = Field(
        default_factory=list
    )