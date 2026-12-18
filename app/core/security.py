from datetime import datetime, timedelta, timezone

import jwt

from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import settings


# =====================================================
# 1. 初始化密码哈希工具
# =====================================================

password_hash = PasswordHash.recommended()


# =====================================================
# 2. 密码哈希
# =====================================================

def hash_password(password: str) -> str:

    return password_hash.hash(password)


# =====================================================
# 3. 验证密码
# =====================================================

def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:

    return password_hash.verify(
        plain_password,
        hashed_password,
    )


# =====================================================
# 4. 创建JWT Token
# =====================================================

def create_access_token(user_id: int) -> str:

    now = datetime.now(timezone.utc)

    expire = now + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expire,
    }

    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    return token


# =====================================================
# 5. 解析JWT Token
# =====================================================

def decode_access_token(token: str) -> int | None:

    try:

        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
            options={
                "require": ["sub", "exp", "iat"],
            },
        )

        user_id = int(payload["sub"])

        if user_id <= 0:
            return None

        return user_id

    except (
        InvalidTokenError,
        ValueError,
        TypeError,
        KeyError,
    ):

        return None