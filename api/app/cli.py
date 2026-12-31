
"""
@Author: Grey
@Time: 2026/12/31
@Desc: Provide administrative command-line operations.
       提供系统管理所需的命令行操作。
"""

import argparse
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.session import engine
from app.models import User, UserRole, UserStatus
from app.schemas import UserCreate
from app.services.users import hash_password
from app.services.workspaces import (
    ensure_default_workspace,
    ensure_workspace_membership,
)


# MySQL connection-level lock，避免并发初始化首个 OWNER。
INITIAL_OWNER_LOCK = "seller_assistant:create_initial_owner"


def create_initial_owner() -> None:
    """Create the first system owner when the users table is empty.
    仅在用户表为空时创建首个系统 OWNER。
    """

    email = input("Email: ").strip().lower()
    display_name = input("Display name: ").strip()
    password = getpass("Password: ")
    password_confirm = getpass("Confirm password: ")

    if password != password_confirm:
        raise ValueError("Passwords do not match.")

    # 复用 API Schema 的字段校验规则。
    payload = UserCreate(
        email=email,
        display_name=display_name,
        password=password,
        role=UserRole.OWNER,
        status=UserStatus.ACTIVE,
    )

    lock_acquired = False

    # 显式持有数据库连接，确保 GET_LOCK 和 RELEASE_LOCK 使用同一连接。
    with engine.connect() as connection:
        try:
            lock_result = connection.execute(
                text("SELECT GET_LOCK(:lock_name, :timeout)"),
                {
                    "lock_name": INITIAL_OWNER_LOCK,
                    "timeout": 10,
                },
            ).scalar_one()

            if lock_result != 1:
                raise RuntimeError(
                    "Could not acquire the initialization lock. "
                    "Another initialization may be running."
                )

            lock_acquired = True

            # Session 绑定到持有命名锁的连接。
            with Session(bind=connection) as db:
                existing_user_id = db.scalar(
                    select(User.id).limit(1)
                )

                if existing_user_id is not None:
                    raise RuntimeError(
                        "Users already exist. "
                        "Initial OWNER creation is only allowed "
                        "when the users table is empty."
                    )

                user = User(
                    email=str(payload.email),
                    display_name=payload.display_name,
                    role=UserRole.OWNER,
                    status=UserStatus.ACTIVE,
                    password_hash=hash_password(payload.password),
                )

                db.add(user)
                db.flush()

                # 首个 OWNER 同样加入默认工作空间。
                workspace = ensure_default_workspace(db)

                ensure_workspace_membership(
                    db,
                    workspace=workspace,
                    user=user,
                    role=UserRole.OWNER,
                )

                # 用户与工作空间成员关系在同一事务中提交。
                db.commit()

                print("Initial OWNER created successfully.")
                print(f"User ID: {user.id}")
                print(f"Email: {user.email}")

        finally:
            if lock_acquired:
                connection.execute(
                    text("SELECT RELEASE_LOCK(:lock_name)"),
                    {"lock_name": INITIAL_OWNER_LOCK},
                )
                connection.commit()


def main() -> None:
    """Parse and execute administrative commands.
    解析并执行管理命令。
    """

    parser = argparse.ArgumentParser(
        description="Seller Assistant administrative CLI"
    )
    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    subparsers.add_parser(
        "create-owner",
        help="Create the first system OWNER",
    )

    args = parser.parse_args()

    if args.command == "create-owner":
        try:
            create_initial_owner()
        except (ValidationError, ValueError, RuntimeError) as exc:
            parser.exit(status=1, message=f"Error: {exc}\n")


if __name__ == "__main__":
    main()
