"""
    @Author: Grey
    @Time: 2026/12/31 周四
    @Desc: Provide workspace provisioning and membership helpers
    提供工作空间初始化与成员关系管理辅助服务
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Workspace, WorkspaceStatus, WorkspaceMembership, UserRole, User, MembershipStatus

DEFAULT_WORKSPACE_SLUG = "default"

def ensure_default_workspace(db: Session) -> Workspace:
    """
    确保系统默认工作空间存在
    :param db:
    :return:
    """
    workspace = db.scalar(
        select(Workspace).where(
            Workspace.slug == DEFAULT_WORKSPACE_SLUG
        )
    )

    if workspace is None:
        workspace = Workspace(
            slug=DEFAULT_WORKSPACE_SLUG,
            name="默认工作区",
            status=WorkspaceStatus.ACTIVE,
            settings={"agent_platform_enabled": True},
        )
        db.add(workspace)
        db.flush()

    return workspace

def ensure_workspace_membership(
        db: Session,
        *,
        workspace: Workspace,
        user: User,
        role: UserRole | None = None,
) -> WorkspaceMembership:
    """
    确保用户拥有指定工作空间的成员关系
    :param db:
    :param workspace:
    :param user:
    :param role:
    :return:
    """
    membership = db.scalar(
        select(WorkspaceMembership).where(
            WorkspaceMembership.workspace_id == workspace.id,
            WorkspaceMembership.user_id == user.id,
        )
    )

    if membership is None:
        membership = WorkspaceMembership(
            workspace_id=workspace.id,
            user_id=user.id,
            role=role or user.role,
            status=MembershipStatus.ACTIVE,
        )
        db.add(membership)
        db.flush()

    return membership