from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from fastapi.security import OAuth2PasswordRequestForm

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.database import get_db

from app.models.user import User

from app.schemas.user import (
    UserRegister,
    UserResponse,
    TokenResponse,
)

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)

from app.api.deps import get_current_user


router = APIRouter(
    prefix="/api/auth",
    tags=["用户认证"],
)


# =====================================================
# 1. 用户注册
# =====================================================

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="用户注册",
)
def register(
    request: UserRegister,
    db: Session = Depends(get_db),
):

    existing_user = db.scalar(
        select(User).where(
            User.username == request.username
        )
    )

    if existing_user:

        raise HTTPException(
            status_code=409,
            detail="用户名已存在",
        )

    new_user = User(
        username=request.username,
        hashed_password=hash_password(
            request.password
        ),
        is_active=True,
    )

    db.add(new_user)

    try:

        db.commit()

    except IntegrityError as exc:

        db.rollback()

        if exc.orig.args[0] == 1062:

            raise HTTPException(
                status_code=409,
                detail="用户名已存在",
            ) from exc

        raise

    db.refresh(new_user)

    return new_user


# =====================================================
# 2. 用户登录
# =====================================================

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="用户登录",
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):

    user = db.scalar(
        select(User).where(
            User.username == form_data.username
        )
    )

    if not user or not verify_password(
        form_data.password,
        user.hashed_password,
    ):

        raise HTTPException(
            status_code=401,
            detail="用户名或密码错误",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    if not user.is_active:

        raise HTTPException(
            status_code=403,
            detail="用户已被禁用",
        )

    access_token = create_access_token(
        user_id=user.id
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
    )


# =====================================================
# 3. 获取当前用户信息
# =====================================================

@router.get(
    "/me",
    response_model=UserResponse,
    summary="获取当前登录用户信息",
)
def get_me(
    current_user: User = Depends(get_current_user),
):

    return current_user