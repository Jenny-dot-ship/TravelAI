from fastapi import Depends, HTTPException, status

from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.core.security import decode_access_token


# =====================================================
# 1. OAuth2认证配置
# =====================================================

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login"
)


# =====================================================
# 2. 获取当前登录用户
# =====================================================

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="登录信息无效或已过期，请重新登录",
        headers={
            "WWW-Authenticate": "Bearer"
        },
    )

    # 解析JWT
    user_id = decode_access_token(token)

    if user_id is None:
        raise credentials_exception

    # 查询数据库用户
    user = db.get(User, user_id)

    if user is None:
        raise credentials_exception

    # 检查账户状态
    if not user.is_active:

        raise HTTPException(
            status_code=403,
            detail="当前用户已被禁用",
        )

    return user