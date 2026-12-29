"""
@Author: Grey
@Time: 2026/12/29
@Desc: Initialize the FastAPI application and register core middleware.
       初始化 FastAPI 应用并注册核心中间件。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import health
from app.core.config import API_DIR, get_settings
from app.observability import configure_observability


settings = get_settings()

configure_observability()

uploads_dir = API_DIR / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")