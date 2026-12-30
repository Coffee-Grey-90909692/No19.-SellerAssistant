"""
    @Author: Grey
    @Time: 2026/12/30 周三
    @Desc: Configure Celery application, Redis broker, result backend and task routing
    配置Celery应用、Redis消息代理、结果后端与任务路由
"""
from celery import Celery

from app.core.config import get_settings
from app.observability import configure_observability

settings = get_settings()
configure_observability()

# Redis serves as both the task broker and result backend
# Redis 同时承担任务消息代理与执行结果存储
celery_app = Celery(
    "seller_assistant",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.worker.tasks"],
)

# Configure queues, routing and reliable task delivery
# 配置任务队列、路由及可靠投递策略
celery_app.conf.update(
    task_default_queue=settings.celery_task_default_queue,
    task_routes={
        "generation.*":{
            "queue":settings.celery_task_default_queue,
        },
        "agent.run_product_operation":{
            "queue":settings.celery_agent_queue,
        },
        "agent.run_registered_workflow":{
            "queue":settings.celery_agent_workflow_queue,
        },
        "maintenance":{
            "queue":settings.celery_maintenance_queue,
        },
    },
    task_track_started=True,
    # 任务执行完成后再确认消息，worker异常时允许重新投递
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # 限制预取数量，避免耗时任务提前占用队列
    worker_prefetch_multiplier=1,
    task_annotations={
        "agent.run_product_operation":{
            "soft_time_limit": 1700,
            "time_limit": 1800,
        },
        "agent.run_registered_workflow":{
            "soft_time_limit": 1700,
            "time_limit": 1800,
        },
    },
    broker_connection_retry_on_startup=True,
)
