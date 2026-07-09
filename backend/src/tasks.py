import asyncio

from celery import Celery

from src.config import REDIS_URL
from src.processing import (
    extract_file_metadata as process_file_metadata,
    scan_file_for_threats as process_file_scan,
    send_file_alert as process_file_alert,
)


_worker_loop: asyncio.AbstractEventLoop | None = None


def run_in_worker_loop(coroutine):
    global _worker_loop
    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)
    return _worker_loop.run_until_complete(coroutine)


celery_app = Celery("file_tasks", broker=REDIS_URL, backend=REDIS_URL)


@celery_app.task
def scan_file_for_threats(file_id: str) -> None:
    run_in_worker_loop(
        process_file_scan(
            file_id,
            enqueue_metadata=lambda next_file_id: extract_file_metadata.delay(next_file_id),
        )
    )


@celery_app.task
def extract_file_metadata(file_id: str) -> None:
    run_in_worker_loop(
        process_file_metadata(
            file_id,
            enqueue_alert=lambda next_file_id: send_file_alert.delay(next_file_id),
        )
    )


@celery_app.task
def send_file_alert(file_id: str) -> None:
    run_in_worker_loop(process_file_alert(file_id))
