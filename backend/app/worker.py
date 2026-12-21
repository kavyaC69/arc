from __future__ import annotations

import os

from arq.connections import RedisSettings

from app.main import process_document_job


async def process_document(ctx: dict, document_id: str) -> None:
    del ctx
    await process_document_job(document_id)


class WorkerSettings:
    functions = [process_document]
    redis_settings = RedisSettings.from_dsn(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    max_jobs = 4
    job_timeout = 300
    keep_result = 3600
