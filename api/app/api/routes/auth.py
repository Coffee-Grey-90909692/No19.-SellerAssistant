"""
    @Author: Grey
    @Time: 2026/12/31 周四
    @Desc: Provide authentication and current-user API endpoints
    提供身份认证与当前用户相关接口
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models import User, UserRole
from app.schemas import AuthTokenRead, LoginRequest, UserRead
from app.services.auth import ensure_user_can_login, AuthTokenError, create_access_token, parse_access_token
from app.services.users import verify_password, user_to_read

router = APIRouter(prefix="/auth", tags=["auth"])

# 为路由统一定义数据库 Session 依赖
SessionDep = Annotated[Session, Depends(get_db)]

@router.post("/login", response_model=AuthTokenRead)
def login(
        payload: LoginRequest,
        db: SessionDep,
) -> dict:
    """
    验证用户身份并 返回访问 Token
    :param payload:
    :param db:
    :return:
    """
    email = payload.email.strip().lower()

    user = db.scalars(
        select(User).where(User.email == email)
    ).first()

    # 用户不存在或密码错误时统一返回 401
    if (
        user is None
        or not user.password_hash
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # 密码正确后，还需要加成账号是否处于启用状态
    try:
        ensure_user_can_login(user)
    except AuthTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    # 显式传入配置，适配当前 create_access_token 的参数定义
    access_token = create_access_token(
        user,
        get_settings(),
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_to_read(user),
    }

def get_current_user(
        db: SessionDep,
        authorization: Annotated[str | None, Header()] = None,
) -> User:
    """
    根据 Bearer Token 获取当前登录用户
    :param db:
    :param authorization:
    :return:
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing auth token",
        )

    # 只接受 Authorization: Bearer <token> 格式
    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid auth header",
        )

    try:
        # 验证 Token 签名与有效期
        payload = parse_access_token(token)

        # 从 Token 获取用户ID，再从数据库重新加载用户
        user_id = int(payload.get("sub", 0))

        if user_id <= 0:
            raise ValueError("Invalid user ID")

        user = ensure_user_can_login(
            db.get(User, user_id)
        )

    except (AuthTokenError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid auth token"
        )from exc

    return user

def require_manage_users_permission(
        current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """
    仅允许全局 OWNER 管理用户
    :param current_user:
    :return:
    """
    if current_user.role != UserRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User management permission required",
        )

    return current_user

@router.get("/me", response_model=UserRead)
def get_me(
        current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    """
    返回当前登录用户的信息
    :param current_user:
    :return:
    """
    return user_to_read(current_user)
