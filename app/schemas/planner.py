from datetime import date as Date

from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


# =====================================================
# 1. 用户旅行规划请求
# =====================================================

class PlannerRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    message: str = Field(
        min_length=1,
        max_length=3000,
        description="用户自然语言旅行需求",
    )


# =====================================================
# 2. 景点筛选结果
# =====================================================

class AttractionSelection(BaseModel):

    selected_ids: list[str] = Field(
        min_length=1,
        description="从候选景点中选择的POI编号",
    )

    reason: str = Field(
        min_length=1,
        description="景点选择理由",
    )


# =====================================================
# 3. 单个游览项目
# =====================================================

class ItineraryActivity(BaseModel):

    start_time: str = Field(
        pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$",
        description="开始时间，HH:MM格式",
    )

    end_time: str = Field(
        pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$",
        description="结束时间，HH:MM格式",
    )

    poi_id: str = Field(
        min_length=1,
        description="景点POI编号",
    )

    description: str = Field(
        min_length=1,
        description="游玩内容及建议",
    )

    transport: str = Field(
        min_length=1,
        description="建议交通方式",
    )

    estimated_cost: float = Field(
        ge=0,
        allow_inf_nan=False,
        description="该活动所有人的估算费用",
    )

    @model_validator(mode="after")
    def validate_time(self):

        if self.end_time <= self.start_time:

            raise ValueError(
                "结束时间必须晚于开始时间"
            )

        return self


# =====================================================
# 4. 每日行程
# =====================================================

class DailyItinerary(BaseModel):

    day: int = Field(
        ge=1,
        description="旅行第几天",
    )

    date: Date = Field(
        description="当天日期",
    )

    theme: str = Field(
        min_length=1,
        description="当日主题",
    )

    activities: list[ItineraryActivity] = Field(
        min_length=1,
        max_length=8,
        description="当天游览活动",
    )

    meal_suggestion: str = Field(
        description="餐饮建议",
    )

    hotel_suggestion: str = Field(
        description="住宿建议",
    )

    meal_cost: float = Field(
        ge=0,
        allow_inf_nan=False,
        description="当天所有人的餐饮估算费用",
    )

    hotel_cost: float = Field(
        ge=0,
        allow_inf_nan=False,
        description="当晚所有人的住宿估算费用",
    )

    local_transport_cost: float = Field(
        ge=0,
        allow_inf_nan=False,
        description="当天所有人的市内交通估算费用",
    )

# =====================================================
# 5. 大模型生成的旅行方案
# =====================================================

class GeneratedItinerary(BaseModel):

    title: str = Field(
        min_length=1,
        description="旅行方案标题",
    )

    overview: str = Field(
        description="旅行方案概述",
    )

    daily_plans: list[DailyItinerary] = Field(
        min_length=1,
        description="每日旅行安排",
    )

    intercity_transport_cost: float = Field(
        ge=0,
        allow_inf_nan=False,
        description="所有人往返大交通估算费用",
    )

    tips: list[str] = Field(
        default_factory=list,
        description="旅行注意事项",
    )


# =====================================================
# 6. 工作流节点执行记录
# =====================================================

class PlannerTrace(BaseModel):

    node: str

    status: Literal[
        "success",
        "failed",
        "partial",
    ]

    duration_ms: float

    detail: str


# =====================================================
# 7. 最终旅行规划响应
# =====================================================

class PlannerResponse(BaseModel):

    status: Literal[
        "completed",
        "need_clarification",
        "failed",
        "constraints_unmet",
    ]

    user_id: int

    requirement_id: int | None = None

    plan_id: int | None = None

    message: str

    requirements: dict[str, Any] | None = None

    follow_up_questions: list[str] = Field(
        default_factory=list
    )

    plan: dict[str, Any] | None = None

    warnings: list[str] = Field(
        default_factory=list
    )

    # Day 9 新增
    retry_count: int = 0

    validation_result: dict[str, Any] | None = None

    optimization_history: list[dict[str, Any]] = Field(
        default_factory=list
    )

    trace: list[PlannerTrace] = Field(
        default_factory=list
    )

    total_duration_ms: float