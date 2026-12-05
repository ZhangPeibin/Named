from __future__ import annotations

import asyncio
import logging

from database import SessionFactory
from jobs.handlers import HANDLERS
from jobs.queue import process_due_jobs

logger = logging.getLogger("named.jobs")


async def agent_job_worker_loop(stop: asyncio.Event, *, interval_seconds: float) -> None:
    while not stop.is_set():
        try:
            async with SessionFactory() as session:
                await process_due_jobs(session, HANDLERS)
        except Exception:
            logger.warning("Agent job worker iteration failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval_seconds)
        except TimeoutError:
            pass
