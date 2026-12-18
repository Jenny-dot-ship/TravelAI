from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.travel import TravelParseResponse


# =====================================================
# 1. 单条旅行记录
# =====================================================

class TravelRecordResponse(BaseModel):

    id: int

    user_id: int

    original_message: str

    destination: str | None

    days: int | None

    travelers: int | None

    total_budget: float | None

    requirements_json: TravelParseResponse

    is_complete: bool

    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


# =====================================================
# 2. 旅行记录列表
# =====================================================

class TravelHistoryResponse(BaseModel):

    total: int

    page: int

    page_size: int

    items: list[TravelRecordResponse]