"""
    @Author: Grey
    @Time: 2026/12/31 周四
    @Desc: Provide authentication and current-user API endpoints
    提供身份认证与当前用户相关接口
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models import User
from app.schemas import AuthTokenRead, LoginRequest
from app.services.auth import ensure_user_can_login, AuthTokenError, create_access_token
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
    验证用户身份病返回访问 Token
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
