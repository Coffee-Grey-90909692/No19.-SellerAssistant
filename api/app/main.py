
"""
@Author: Grey
@Time: 2026/12/31
@Desc: Initialize the FastAPI application and register core middleware.
       初始化 FastAPI 应用并注册核心中间件。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import auth, health, users
from app.core.config import API_DIR, get_settings
from app.observability import configure_observability


# 获取应用配置。
settings = get_settings()

# 初始化 OpenTelemetry 链路追踪。
configure_observability()

# 创建上传文件目录。
uploads_dir = API_DIR / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)

# 创建 FastAPI 主应用实例。
app = FastAPI(title=settings.app_name)

# 注册跨域中间件。
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册业务路由。
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)

# 将上传目录映射为静态文件访问路径。
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")
