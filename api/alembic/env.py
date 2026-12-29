"""
@Author: Grey
@Time: 2026/12/29
@Desc: Configure Alembic migration environment and database metadata.
       配置 Alembic 迁移环境与数据库元数据。
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.db.base import Base


# 获取 Alembic 配置对象。
config = context.config

# 读取 alembic.ini 中的日志配置。
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 将所有 ORM 模型的元数据交给 Alembic。
# autogenerate 会根据它与数据库现有结构的差异生成迁移操作。
target_metadata = Base.metadata


def get_url() -> str:
    """Return the database URL from application settings.
    从应用配置中获取数据库连接地址。
    """
    return get_settings().database_url


def run_migrations_offline() -> None:
    """Generate migration SQL without creating a database connection.
    不建立数据库连接，直接生成迁移 SQL。
    """
    context.configure(
        url=get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations through an active database connection.
    通过实际数据库连接执行迁移。
    """
    # 获取 Alembic 配置，并覆盖默认占位数据库地址。
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_url()

    # 创建迁移专用 Engine，不复用应用的连接池。
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    # 建立连接，并将 ORM 元数据交给迁移上下文。
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


# 根据运行模式选择迁移执行方式。
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()