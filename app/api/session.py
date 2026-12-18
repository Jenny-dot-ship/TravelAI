import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from openai import APIError

from sqlalchemy import select

from sqlalchemy.orm import Session

from app.api.deps import get_current_user

from app.db.database import get_db

from app.models.user import User

from app.models.travel_session import (
    TravelSession,
)

from app.schemas.session import (
    CreateSessionRequest,
    SessionChatRequest,
    SessionResponse,
)

from app.services.session_service import (

    create_travel_session,

    chat_with_session,

    get_session_state,

    save_session_plan,

    SessionNotFoundError,

    SessionStateError,
)


logger = logging.getLogger(__name__)


router = APIRouter(

    prefix="/api/sessions",

    tags=["Agent记忆与多轮对话"],
)


# =====================================================
# 1. 创建旅行会话
# =====================================================

@router.post(
    "/create",
    response_model=SessionResponse,
    status_code=201,
    summary="根据已有旅行方案创建会话",
)
async def create_session(

    request: CreateSessionRequest,

    current_user: User = Depends(
        get_current_user
    ),

    db: Session = Depends(get_db),
):

    user_id = current_user.id

    db.close()

    try:

        return await create_travel_session(

            user_id=user_id,

            plan_id=request.plan_id,
        )

    except SessionNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except SessionStateError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc


# =====================================================
# 2. 查询当前用户所有会话
# =====================================================

@router.get(
    "",
    summary="我的旅行会话列表",
)
def list_sessions(

    current_user: User = Depends(
        get_current_user
    ),

    db: Session = Depends(get_db),
):

    sessions = db.scalars(

        select(TravelSession)

        .where(

            TravelSession.user_id
            == current_user.id
        )

        .order_by(

            TravelSession.id.desc()
        )
    ).all()

    return {

        "count": len(sessions),

        "items": [

            {

                "thread_id": item.thread_id,

                "original_plan_id": (
                    item.original_plan_id
                ),

                "title": item.title,

                "created_at": item.created_at,
            }

            for item in sessions
        ],
    }


# =====================================================
# 3. 多轮会话交互
# =====================================================

@router.post(
    "/{thread_id}/chat",
    response_model=SessionResponse,
    summary="连续修改旅行方案",
)
async def session_chat(

    thread_id: str,

    request: SessionChatRequest,

    current_user: User = Depends(
        get_current_user
    ),

    db: Session = Depends(get_db),
):

    user_id = current_user.id

    db.close()

    try:

        return await chat_with_session(

            thread_id=thread_id,

            user_id=user_id,

            message=request.message,
        )

    except SessionNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except SessionStateError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except APIError as exc:

        logger.error(
            "会话模型调用失败：%s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=502,
            detail="大模型调用失败",
        ) from exc


# =====================================================
# 4. 查询当前会话状态
# =====================================================

@router.get(
    "/{thread_id}",
    response_model=SessionResponse,
    summary="恢复旅行会话状态",
)
async def session_detail(

    thread_id: str,

    current_user: User = Depends(
        get_current_user
    ),

    db: Session = Depends(get_db),
):

    user_id = current_user.id

    db.close()

    try:

        return await get_session_state(

            thread_id=thread_id,

            user_id=user_id,
        )

    except SessionNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except SessionStateError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc


# =====================================================
# 5. 保存当前会话中的方案
# =====================================================

@router.post(
    "/{thread_id}/save",
    summary="将修改后的旅行方案保存到MySQL",
)
async def save_current_plan(

    thread_id: str,

    current_user: User = Depends(
        get_current_user
    ),

    db: Session = Depends(get_db),
):

    user_id = current_user.id

    db.close()

    try:

        return await save_session_plan(

            thread_id=thread_id,

            user_id=user_id,
        )

    except SessionNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except SessionStateError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc