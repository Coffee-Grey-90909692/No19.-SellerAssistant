"""
    @Author: Grey
    @Time: 2026/12/30 周三
    @Desc: Register asynchronous Celery tasks
    注册异步Celery任务
"""
from app.worker.celery_app import celery_app


@celery_app.task(name="maintenance.ping")
def celery_ping() -> dict[str, str]:
    """

    :return: 返回Worker状态，用于检查消息队列基础设施连通性
    """
    return {
        "status": "ok",
        "component": "celery-worker",
    }
