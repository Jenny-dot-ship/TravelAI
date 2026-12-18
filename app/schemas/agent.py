from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


# =====================================================
# 1. Agent请求结构
# =====================================================

class AgentRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    message: str = Field(
        min_length=1,
        max_length=3000,
        description="用户输入的旅行需求",
    )


# =====================================================
# 2. 工具调用记录
# =====================================================

class ToolTrace(BaseModel):

    step: int = Field(
        description="工具调用序号",
    )

    tool_name: str = Field(
        description="工具名称",
    )

    tool_args: dict[str, Any] = Field(
        default_factory=dict,
        description="工具调用参数",
    )

    status: Literal["success", "failed", "skipped"] = Field(
        description="工具执行状态",
    )

    duration_ms: float = Field(
        description="工具执行耗时，单位毫秒",
    )

    result: dict[str, Any] | None = Field(
        default=None,
        description="工具返回的结构化结果",
    )

    error: str | None = Field(
        default=None,
        description="工具执行失败原因",
    )


# =====================================================
# 3. Agent响应结构
# =====================================================

class AgentResponse(BaseModel):

    user_id: int

    question: str

    answer: str

    status: Literal[
        "completed",
        "partial",
        "failed",
        "limit_reached",
        "need_clarification",
    ]

    tool_call_count: int

    model_call_count: int

    total_duration_ms: float

    tools_used: list[str]

    trace: list[ToolTrace]