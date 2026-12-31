
"""
@Author: Grey
@Time: 2026/12/30
@Desc: Define user and authentication request/response schemas.
       定义用户管理与身份认证的请求和响应数据结构。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import UserRole, UserStatus


class UserPermissionsRead(BaseModel):
    """
    向前端提供根据角色计算出的权限信息。
    """

    can_read: bool
    can_edit: bool
    can_manage_users: bool
    can_confirm_ad_actions: bool


class UserBase(BaseModel):
    """
    定义用户的基础信息。
    """

    email: str = Field(min_length=3, max_length=255)
    display_name: str = Field(min_length=1, max_length=120)
    role: UserRole = UserRole.OPERATOR
    status: UserStatus = UserStatus.ACTIVE


class UserCreate(UserBase):
    """
    定义创建用户所需的数据。
    """

    password: str = Field(min_length=8, max_length=128)


class UserUpdate(BaseModel):
    """
    定义用户更新数据，未提交的字段保持原值。
    """

    display_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=120,
    )
    role: UserRole | None = None
    status: UserStatus | None = None
    password: str | None = Field(
        default=None,
        min_length=8,
        max_length=128,
    )


class UserRead(UserBase):
    """
    定义对外返回的用户信息。
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    permissions: UserPermissionsRead
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class LoginRequest(BaseModel):
    """
    定义用户登录凭据。
    """

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class AuthTokenRead(BaseModel):
    """
    返回访问 Token 与已认证用户信息。
    """

    access_token: str
    token_type: str = "bearer"
    user: UserRead
