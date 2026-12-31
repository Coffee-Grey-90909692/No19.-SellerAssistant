
"""
@Author: Grey
@Time: 2026/12/31
@Desc: Provide user management API endpoints.
       提供用户管理接口。
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.routes.auth import require_manage_users_permission
from app.db.session import get_db
from app.models import User, WorkspaceMembership
from app.schemas import UserCreate, UserRead, UserUpdate
from app.services.users import hash_password, user_to_read
from app.services.workspaces import (
    ensure_default_workspace,
    ensure_workspace_membership,
)


router = APIRouter(prefix="/users", tags=["users"])

SessionDep = Annotated[Session, Depends(get_db)]
OwnerDep = Annotated[User, Depends(require_manage_users_permission)]


@router.get("", response_model=list[UserRead])
def list_users(
    db: SessionDep,
    _current_user: OwnerDep,
) -> list[dict]:
    """List all system users.
    查询系统中的全部用户。
    """

    users = db.scalars(
        select(User).order_by(User.created_at.desc())
    ).all()

    return [user_to_read(user) for user in users]


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    payload: UserCreate,
    db: SessionDep,
    _current_user: OwnerDep,
) -> dict:
    """Create a user and add them to the default workspace.
    创建用户并将其加入默认工作空间。
    """

    email = payload.email.strip().lower()
    display_name = payload.display_name.strip()

    if not display_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Display name cannot be empty",
        )

    # 创建前检查邮箱，避免重复用户。
    existing_user = db.scalar(
        select(User.id).where(User.email == email)
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User email already exists",
        )

    user = User(
        email=email,
        display_name=display_name,
        role=payload.role,
        status=payload.status,
        password_hash=hash_password(payload.password),
    )

    try:
        db.add(user)
        db.flush()

        # 确保默认工作空间存在，并建立新用户的成员关系。
        workspace = ensure_default_workspace(db)

        ensure_workspace_membership(
            db,
            workspace=workspace,
            user=user,
            role=user.role,
        )

        # 用户与成员关系在同一个事务中提交。
        db.commit()
        db.refresh(user)

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User creation conflicts with existing data",
        ) from exc

    return user_to_read(user)


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: SessionDep,
    _current_user: OwnerDep,
) -> dict:
    """Update a user's profile, role, status, or password.
    更新用户资料、角色、状态或密码。
    """

    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # 只处理请求中实际提交的字段。
    changes = payload.model_dump(exclude_unset=True)

    if "display_name" in changes and changes["display_name"] is not None:
        display_name = changes["display_name"].strip()

        if not display_name:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Display name cannot be empty",
            )

        user.display_name = display_name

    if "role" in changes and changes["role"] is not None:
        user.role = changes["role"]

        # 与参考项目保持一致：全局角色变更时同步所有工作空间成员角色。
        memberships = db.scalars(
            select(WorkspaceMembership).where(
                WorkspaceMembership.user_id == user.id
            )
        ).all()

        for membership in memberships:
            membership.role = changes["role"]

    if "status" in changes and changes["status"] is not None:
        user.status = changes["status"]

    if changes.get("password"):
        user.password_hash = hash_password(changes["password"])

    db.commit()
    db.refresh(user)

    return user_to_read(user)
