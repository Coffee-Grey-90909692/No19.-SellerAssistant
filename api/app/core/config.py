"""
@Author: Grey
@Time: 2026/12/29
@Desc: Manage application settings, environment variables, and configuration validation.
       统一管理应用配置、环境变量读取与配置校验。
"""

from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# API project root directory
API_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables.
    从环境变量加载应用配置。
    """

    # Application
    app_name: str = "Seller Assistant API"
    app_env: str = Field(default="development", alias="APP_ENV")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    # MySQL
    database_url: str = Field(..., alias="DATABASE_URL")
    api_cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        alias="API_CORS_ORIGINS",
    )

    # Redis
    redis_url: str = Field(
        default="redis://127.0.0.1:6379/0",
        alias="REDIS_URL",
    )

    # Celery
    task_queue_backend: str = Field(
        default="celery",
        alias="TASK_QUEUE_BACKEND",
    )
    celery_task_default_queue: str = Field(
        default="generation",
        alias="CELERY_TASK_DEFAULT_QUEUE",
    )
    celery_agent_queue: str = Field(
        default="agent",
        alias="CELERY_AGENT_QUEUE",
    )
    celery_agent_workflow_queue: str = Field(
        default="agent.workflow",
        alias="CELERY_AGENT_WORKFLOW_QUEUE",
    )
    celery_maintenance_queue: str = Field(
        default="maintenance",
        alias="CELERY_MAINTENANCE_QUEUE",
    )

    # PostgreSQL - Agent Checkpoint
    agent_postgres_host: str = Field(
        default="127.0.0.1",
        alias="AGENT_POSTGRES_HOST",
    )
    agent_postgres_port: int = Field(
        default=5433,
        alias="AGENT_POSTGRES_PORT",
    )
    agent_postgres_user: str = Field(
        default="agent",
        alias="AGENT_POSTGRES_USER",
    )
    agent_postgres_password: str = Field(
        default="change-me",
        alias="AGENT_POSTGRES_PASSWORD",
    )
    agent_postgres_database: str = Field(
        default="agent_checkpoints",
        alias="AGENT_POSTGRES_DATABASE",
    )

    # Authentication
    auth_secret_key: str = Field(
        default="dev-auth-secret-change-me",
        alias="AUTH_SECRET_KEY",
    )
    auth_token_expire_minutes: int = Field(
        default=10080,
        alias="AUTH_TOKEN_EXPIRE_MINUTES",
    )

    # LLM
    llm_base_url: str | None = Field(
        default=None,
        alias="LLM_BASE_URL",
    )
    llm_api_key: str | None = Field(
        default=None,
        alias="LLM_API_KEY",
    )
    llm_model: str | None = Field(
        default=None,
        alias="LLM_MODEL",
    )

    # Image Generation
    image_provider: str | None = Field(
        default=None,
        alias="IMAGE_PROVIDER",
    )
    image_base_url: str | None = Field(
        default=None,
        alias="IMAGE_BASE_URL",
    )
    image_api_key: str | None = Field(
        default=None,
        alias="IMAGE_API_KEY",
    )
    image_model: str | None = Field(
        default=None,
        alias="IMAGE_MODEL",
    )
    image_size: str = Field(
        default="1024*1024",
        alias="IMAGE_SIZE",
    )
    image_workspace_id: str | None = Field(
        default=None,
        alias="IMAGE_WORKSPACE_ID",
    )
    image_poll_interval_seconds: int = Field(
        default=5,
        alias="IMAGE_POLL_INTERVAL_SECONDS",
    )
    image_poll_max_attempts: int = Field(
        default=24,
        alias="IMAGE_POLL_MAX_ATTEMPTS",
    )

    # Video Generation
    video_provider: str | None = Field(
        default=None,
        alias="VIDEO_PROVIDER",
    )
    video_base_url: str | None = Field(
        default=None,
        alias="VIDEO_BASE_URL",
    )
    video_api_key: str | None = Field(
        default=None,
        alias="VIDEO_API_KEY",
    )
    video_model: str | None = Field(
        default=None,
        alias="VIDEO_MODEL",
    )
    video_size: str = Field(
        default="1280*720",
        alias="VIDEO_SIZE",
    )
    video_duration: int = Field(
        default=2,
        alias="VIDEO_DURATION",
    )
    video_workspace_id: str | None = Field(
        default=None,
        alias="VIDEO_WORKSPACE_ID",
    )
    video_poll_interval_seconds: int = Field(
        default=10,
        alias="VIDEO_POLL_INTERVAL_SECONDS",
    )
    video_poll_max_attempts: int = Field(
        default=36,
        alias="VIDEO_POLL_MAX_ATTEMPTS",
    )

    # OpenTelemetry
    otel_service_name: str = Field(
        default="seller-assistant-api",
        alias="OTEL_SERVICE_NAME",
    )
    otel_exporter_otlp_endpoint: str | None = Field(
        default=None,
        alias="OTEL_EXPORTER_OTLP_ENDPOINT",
    )

    # Agent Limits
    agent_max_total_tokens: int = Field(
        default=12000,
        alias="AGENT_MAX_TOTAL_TOKENS",
    )
    agent_max_revisions: int = Field(
        default=1,
        alias="AGENT_MAX_REVISIONS",
    )

    # Environment variable loading configuration
    model_config = SettingsConfigDict(
        env_file=API_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        """Normalize CORS origins for consistent matching.
        规范化跨域来源地址，避免因格式差异导致匹配失败。
        """
        return [
            origin.strip().rstrip("/")
            for origin in self.api_cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def agent_checkpoint_connection_url(self) -> str:
        """Build the PostgreSQL connection URL for Agent checkpoints.
        生成 Agent Checkpoint 使用的 PostgreSQL 连接地址。
        """
        user = quote(self.agent_postgres_user, safe="")
        password = quote(self.agent_postgres_password, safe="")
        database = quote(self.agent_postgres_database, safe="")

        return (
            f"postgresql://{user}:{password}@"
            f"{self.agent_postgres_host}:{self.agent_postgres_port}/{database}"
        )

    @model_validator(mode="after")
    def validate_settings(self) -> "Settings":
        """Validate configuration constraints and production secrets.
        校验配置边界及生产环境密钥强度。
        """
        if self.agent_max_revisions < 0 or self.agent_max_revisions > 3:
            raise ValueError("AGENT_MAX_REVISIONS must be between 0 and 3")

        if self.agent_max_total_tokens < 1000:
            raise ValueError("AGENT_MAX_TOTAL_TOKENS must be at least 1000")

        if self.app_env.lower() in {"prod", "production"}:
            if _is_placeholder_or_weak(self.auth_secret_key, min_length=32):
                raise ValueError(
                    "Production requires a strong AUTH_SECRET_KEY "
                    "with at least 32 characters."
                )

            if _is_placeholder_or_weak(
                self.agent_postgres_password,
                min_length=16,
            ):
                raise ValueError(
                    "Production requires a strong Agent PostgreSQL password."
                )

        return self


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings.
    获取并缓存应用配置，避免重复加载。
    """
    return Settings()


def _is_placeholder_or_weak(value: str, *, min_length: int) -> bool:
    """Check whether a secret is a placeholder or too weak.
    检查密钥是否仍为占位值或长度不足。
    """
    normalized = value.strip().lower()

    return (
        len(value) < min_length
        or normalized.startswith("change-me")
        or normalized.startswith("replace_with_")
        or normalized in {"agent", "password"}
    )