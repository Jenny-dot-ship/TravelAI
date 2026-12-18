import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from app.services.rate_limit_service import (
    planner_rate_limit,
)

from openai import APIError

from sqlalchemy import select

from sqlalchemy.orm import Session

from sqlalchemy.exc import SQLAlchemyError

from app.db.database import get_db

from app.api.deps import get_current_user

from app.models.user import User

from app.models.travel import (
    TravelPlan,
    TravelRequirementRecord,
)

from app.schemas.planner import (
    PlannerRequest,
    PlannerResponse,
)

from app.workflows.planner_graph import (
    run_planner,
)

from app.services.travel_parser import (
    TravelParseError,
)

from app.services.itinerary_service import (
    ItineraryError,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/planner",
    tags=["LangGraph智能旅行规划"],
)


# =====================================================
# 1. 生成旅行方案
# =====================================================

@router.post(
    "/generate",
    response_model=PlannerResponse,
    summary="自动生成完整旅行方案",
    dependencies=[
        Depends(planner_rate_limit)
    ],
)
async def generate_plan(
    request: PlannerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    user_id = current_user.id

    # 释放用户认证阶段的数据库连接
    db.close()

    try:

        result = await run_planner(

            message=request.message,

            user_id=user_id,
        )

        return result

    except TravelParseError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except ItineraryError as exc:

        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    except APIError as exc:

        logger.error(
            "旅行规划模型调用失败：%s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=502,
            detail="旅行规划模型调用失败，请检查模型配置及额度",
        ) from exc

    except SQLAlchemyError as exc:

        logger.error(
            "旅行方案数据库保存失败：%s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="旅行方案数据库保存失败",
        ) from exc

    except ValueError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


# =====================================================
# 2. 查看当前用户的旅行方案
# =====================================================

@router.get(
    "/plans",
    summary="查询我的旅行方案",
)
def get_my_plans(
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

    statement = (

        select(
            TravelPlan,
            TravelRequirementRecord,
        )

        .join(
            TravelRequirementRecord,

            TravelPlan.requirement_id
            == TravelRequirementRecord.id,
        )

        .where(
            TravelRequirementRecord.user_id
            == current_user.id
        )

        .order_by(
            TravelPlan.id.desc()
        )

        .offset(
            (page - 1) * page_size
        )

        .limit(page_size)
    )

    rows = db.execute(
        statement
    ).all()

    items = []

    for plan, requirement in rows:

        items.append({

            "plan_id": plan.id,

            "requirement_id": requirement.id,

            "title": plan.title,

            "destination": requirement.destination,

            "days": requirement.days,

            "travelers": requirement.travelers,

            "total_budget": requirement.total_budget,

            "estimated_total": (
                plan.plan_json
                .get("budget_summary", {})
                .get("estimated_total")
            ),

            "created_at": plan.created_at,
        })

    return {

        "page": page,

        "page_size": page_size,

        "count": len(items),

        "items": items,
    }


# =====================================================
# 3. 查询单条旅行方案
# =====================================================

@router.get(
    "/plans/{plan_id}",
    summary="查询旅行方案详情",
)
def get_plan_detail(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    statement = (

        select(
            TravelPlan,
            TravelRequirementRecord,
        )

        .join(
            TravelRequirementRecord,

            TravelPlan.requirement_id
            == TravelRequirementRecord.id,
        )

        .where(

            TravelPlan.id == plan_id,

            TravelRequirementRecord.user_id
            == current_user.id,
        )
    )

    row = db.execute(
        statement
    ).first()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="旅行方案不存在",
        )

    plan, requirement = row

    return {

        "plan_id": plan.id,

        "requirement_id": requirement.id,

        "title": plan.title,

        "original_message": requirement.original_message,

        "plan": plan.plan_json,

        "created_at": plan.created_at,
    }