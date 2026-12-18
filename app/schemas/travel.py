from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict, model_validator


# =====================================================
# 1. 用户请求
# =====================================================

class TravelParseRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(
        min_length=1,
        max_length=3000,
        description="用户输入的自然语言旅行需求",
    )


# =====================================================
# 2. 结构化旅行需求
# =====================================================

class TravelRequirement(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        allow_inf_nan=False,
    )

    destination: str | None = Field(
        default=None,
        min_length=1,
        description="旅行目的地，例如成都、北京、云南",
    )

    departure_city: str | None = Field(
        default=None,
        min_length=1,
        description="出发城市",
    )

    start_date: date | None = Field(
        default=None,
        description="旅行开始日期，格式YYYY-MM-DD",
    )

    end_date: date | None = Field(
        default=None,
        description="旅行结束日期，格式YYYY-MM-DD",
    )

    days: int | None = Field(
        default=None,
        ge=1,
        le=365,
        description="旅行天数",
    )

    travelers: int | None = Field(
        default=None,
        ge=1,
        le=1000,
        description="旅行总人数",
    )

    budget: float | None = Field(
        default=None,
        gt=0,
        description="旅行预算，单位人民币元",
    )

    budget_type: Literal["total", "per_person"] | None = Field(
        default=None,
        description="total代表总预算，per_person代表人均预算",
    )

    include_transport: bool | None = Field(
        default=None,
        description="预算是否包含往返目的地的大交通费用",
    )

    preferences: list[str] = Field(
        default_factory=list,
        description="旅行兴趣偏好",
    )

    travel_type: str | None = Field(
        default=None,
        description="旅行类型，例如情侣游、亲子游、自由行",
    )

    pace: Literal["轻松", "适中", "紧凑"] | None = Field(
        default=None,
        description="旅行节奏",
    )

    daily_start_time: str | None = Field(
        default=None,
        pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$",
        description="每天最早出发时间，24小时制HH:MM",
    )

    special_requirements: list[str] = Field(
        default_factory=list,
        description="特殊需求，例如不爬山、带老人、不吃辣",
    )

    # =================================================
    # 3. 日期自动计算和一致性校验
    # =================================================

    @model_validator(mode="after")
    def validate_dates(self):

        if self.start_date and self.end_date:

            if self.end_date < self.start_date:
                raise ValueError("结束日期不能早于开始日期")

            calculated_days = (
                self.end_date - self.start_date
            ).days + 1

            if calculated_days > 365:
                raise ValueError("旅行天数不能超过365天")

            if self.days is not None and self.days != calculated_days:
                raise ValueError("旅行天数与起止日期不一致")

            self.days = calculated_days

        elif self.start_date and self.days:

            try:
                self.end_date = self.start_date + timedelta(
                    days=self.days - 1
                )
            except OverflowError as exc:
                raise ValueError("旅行结束日期超出有效范围") from exc

        elif self.end_date and self.days:

            try:
                self.start_date = self.end_date - timedelta(
                    days=self.days - 1
                )
            except OverflowError as exc:
                raise ValueError("旅行开始日期超出有效范围") from exc

        return self


# =====================================================
# 4. 接口响应
# =====================================================

class TravelParseResponse(BaseModel):

    is_complete: bool = Field(
        description="旅行核心需求是否完整",
    )

    requirements: TravelRequirement = Field(
        description="结构化旅行需求",
    )

    missing_fields: list[str] = Field(
        default_factory=list,
        description="缺失的必要字段",
    )

    follow_up_questions: list[str] = Field(
        default_factory=list,
        description="需要向用户追问的问题",
    )

    total_budget: float | None = Field(
        default=None,
        description="换算后的所有人总预算",
    )