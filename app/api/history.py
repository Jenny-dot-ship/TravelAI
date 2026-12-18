import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)

from openai import APIError

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.db.database import get_db

from app.models.user import User

from app.models.travel import TravelRequirementRecord

from app.api.deps import get_current_user

from app.schemas.travel import TravelParseRequest

from app.schemas.history import (
    TravelRecordResponse,
    TravelHistoryResponse,
)

from app.services.travel_parser import (
    parse_travel_requirement,
    TravelParseError,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/travel",
    tags=["旅行历史记录"],
)


# =====================================================
# 1. 解析并保存旅行需求
# =====================================================

@router.post(
    "/save",
    response_model=TravelRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="解析并保存旅行需求",
)
async def save_travel_requirement(
    request: TravelParseRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    user_id = current_user.id

    # 等待大模型响应期间释放数据库连接
    db.close()

    try:

        # 调用Day 2的需求解析服务
        result = await parse_travel_requirement(
            request.message
        )

    except TravelParseError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except APIError as exc:

        logger.exception("大模型调用失败")

        raise HTTPException(
            status_code=502,
            detail="大模型调用失败",
        ) from exc

    requirements = result.requirements

    if (
        result.total_budget is not None
        and result.total_budget >= 100_000_000_000_000
    ):
        raise HTTPException(
            status_code=422,
            detail="总预算超出数据库支持范围",
        )

    if (
        requirements.destination is not None
        and len(requirements.destination) > 255
    ):
        raise HTTPException(
            status_code=422,
            detail="目的地名称过长",
        )

    # 创建数据库记录
    record = TravelRequirementRecord(

        user_id=user_id,

        original_message=request.message,

        destination=requirements.destination,

        days=requirements.days,

        travelers=requirements.travelers,

        total_budget=result.total_budget,

        requirements_json=result.model_dump(
            mode="json"
        ),

        is_complete=result.is_complete,
    )

    # 保存数据库
    db.add(record)

    db.commit()

    db.refresh(record)

    return record


# =====================================================
# 2. 查询当前用户历史旅行需求
# =====================================================

@router.get(
    "/history",
    response_model=TravelHistoryResponse,
    summary="查询我的旅行历史记录",
)
def get_travel_history(
    page: int = Query(
        default=1,
        ge=1,
    ),
    page_size: int = Query(
        default=10,
        ge=1,
        le=100,
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    # 只统计当前用户的记录
    total = db.scalar(
        select(func.count())
        .select_from(TravelRequirementRecord)
        .where(
            TravelRequirementRecord.user_id
            == current_user.id
        )
    )

    # 分页查询
    statement = (
        select(TravelRequirementRecord)
        .where(
            TravelRequirementRecord.user_id
            == current_user.id
        )
        .order_by(
            TravelRequirementRecord.id.desc()
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    records = db.scalars(statement).all()

    return TravelHistoryResponse(
        total=total or 0,
        page=page,
        page_size=page_size,
        items=[
            TravelRecordResponse.model_validate(record)
            for record in records
        ],
    )


# =====================================================
# 3. 查询单条旅行记录
# =====================================================

@router.get(
    "/history/{record_id}",
    response_model=TravelRecordResponse,
    summary="查询旅行需求详情",
)
def get_travel_detail(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    record = db.scalar(
        select(TravelRequirementRecord)
        .where(
            TravelRequirementRecord.id == record_id,
            TravelRequirementRecord.user_id
            == current_user.id,
        )
    )

    if record is None:

        raise HTTPException(
            status_code=404,
            detail="旅行记录不存在",
        )

    return record