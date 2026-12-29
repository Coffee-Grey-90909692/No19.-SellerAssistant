"""
@Author: Grey
@Time: 2026/12/29
@Desc: Manage SQLAlchemy engine and database sessions.
       管理 SQLAlchemy 数据库引擎与会话。
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


# 加载数据库配置。
settings = get_settings()


# 创建 SQLAlchemy Engine，负责管理数据库连接。
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=3600,
)


# 创建 Session 工厂，用于生成数据库会话。
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Generator[Session, None, None]:
    """Provide a request-scoped session and close it after use.
    为每个请求提供独立会话，并在使用结束后关闭。
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()