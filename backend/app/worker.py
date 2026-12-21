from __future__ import annotations

import os

from arq.connections import RedisSettings

from app.main import Document, Session, process_document_job, set_workspace_context


async def process_document(ctx: dict, document_id: str, workspace_id: str | None = None) -> None:
    del ctx
    async with Session() as session:
        if workspace_id:
            await set_workspace_context(session, workspace_id)
        document = await session.get(Document, document_id)
        if document:
            document.status = "processing"
            await session.commit()
    try:
        await process_document_job(document_id, workspace_id)
    except Exception:
        async with Session() as session:
            if workspace_id:
                await set_workspace_context(session, workspace_id)
            document = await session.get(Document, document_id)
            if document:
                document.status = "failed"
                await session.commit()
        raise


class WorkerSettings:
    functions = [process_document]
    redis_settings = RedisSettings.from_dsn(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    max_jobs = 4
    max_tries = 4
    job_timeout = 300
    keep_result = 3600
