from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


# =====================================================
# 1. 用户注册请求
# =====================================================

class UserRegister(BaseModel):

    username: str = Field(
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_]+$",
        description="用户名，由字母、数字、下划线组成",
    )

    password: str = Field(
        min_length=10,
        max_length=128,
        description="用户密码",
    )


# =====================================================
# 2. 用户信息响应
# =====================================================

class UserResponse(BaseModel):

    id: int

    username: str

    is_active: bool

    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


# =====================================================
# 3. 登录响应
# =====================================================

class TokenResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"