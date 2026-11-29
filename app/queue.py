"""Queue publication is best effort. PostgreSQL keeps the durable job record."""
import logging
import os

from celery import Celery
from kombu.exceptions import OperationalError

broker = os.getenv("REDIS_URL", "redis://redis:6379/0")
task_time_limit = int(os.getenv("TASK_TIME_LIMIT", "1800"))
celery_app = Celery("tasks", broker=broker, backend=broker)
celery_app.conf.update(
    task_default_queue="doc_pipeline", task_acks_late=True, task_reject_on_worker_lost=True,
    task_ignore_result=True,
    worker_prefetch_multiplier=1, task_time_limit=task_time_limit,
    task_soft_time_limit=int(os.getenv("TASK_SOFT_TIME_LIMIT", "1700")),
    broker_transport_options={
        "queue_order_strategy": "priority",
        "socket_connect_timeout": 5,
        "socket_timeout": 5,
        "visibility_timeout": max(3600, task_time_limit),
    },
    result_backend_transport_options={"visibility_timeout": max(3600, task_time_limit)},
    visibility_timeout=max(3600, task_time_limit),
    broker_connection_retry_on_startup=True,
)


def dispatch(job_id, priority, generation=0):
    try:
        celery_app.send_task("process_document", args=[str(job_id), generation], priority={"high": 0, "normal": 3, "low": 6}[priority],
                             queue=f"doc_{priority}", retry=False, ignore_result=True)
        return True
    except OperationalError:
        logging.warning("Broker unavailable for job %s. Reconciliation will retry.", job_id)
        return False
