from fastapi import (
    APIRouter,
    Depends,
)

from fastapi.responses import (
    StreamingResponse,
)

from sqlalchemy.orm import Session

from app.db.database import get_db

from app.models.user import User

from app.api.deps import get_current_user

from app.schemas.planner import (
    PlannerRequest,
)

from app.services.stream_service import (
    stream_travel_plan,
)

from app.services.rate_limit_service import (
    check_rate_limit,
)


router = APIRouter(

    prefix="/api/planner",

    tags=["Agent实时流式输出"],
)


# =====================================================
# SSE旅行规划接口
# =====================================================

@router.post(
    "/stream",
    summary="实时流式生成旅行方案",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "SSE旅行规划事件流",
            "content": {
                "text/event-stream": {}
            },
        }
    },
)
async def stream_plan(

    request: PlannerRequest,

    current_user: User = Depends(
        get_current_user
    ),

    db: Session = Depends(get_db),
):

    user_id = current_user.id

    db.close()

    # SSE与普通规划接口共用限流计数
    limit_result = await check_rate_limit(

        user_id=user_id,

        namespace="planner",
    )

    headers = {

        "Cache-Control": "no-cache",

        "X-Accel-Buffering": "no",
    }

    if limit_result["available"]:

        headers["X-RateLimit-Remaining"] = str(

            limit_result["remaining"]
        )

    return StreamingResponse(

        stream_travel_plan(

            message=request.message,

            user_id=user_id,
        ),

        media_type="text/event-stream",

        headers=headers,
    )