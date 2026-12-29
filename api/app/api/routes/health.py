"""
@Author: Grey
@Time: 2026/12/29
@Desc: Provide the API health check endpoint.
       提供 API 健康检查接口。
"""

from fastapi import APIRouter


router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    """Return the API service health status.
    返回 API 服务的健康状态。
    """
    return {"status": "ok"}