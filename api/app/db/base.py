"""
@Author: Grey
@Time: 2026/12/29
@Desc: Expose the SQLAlchemy declarative base for database migrations.
       为数据库迁移统一导出 SQLAlchemy 声明基类。
"""

from app.models import Base


# 限定该模块对外公开的名称。
__all__ = ["Base"]