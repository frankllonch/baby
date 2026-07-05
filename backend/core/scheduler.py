from __future__ import annotations

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from core.config import settings

logger = logging.getLogger("baby.scheduler")
_scheduler: AsyncIOScheduler | None = None


def start_scheduler() -> None:
    global _scheduler
    from services.metrics.collector import collect_and_broadcast
    from services.telemetry.writer import sample_and_store, prune_old

    _scheduler = AsyncIOScheduler(timezone="UTC")

    # Live WebSocket broadcast — every refresh_interval (default 1 s)
    _scheduler.add_job(
        collect_and_broadcast,
        "interval",
        seconds=settings.refresh_interval,
        max_instances=1,
        coalesce=True,
        id="metrics_broadcast",
    )

    # Historical telemetry writer — every telemetry_interval (default 5 s)
    _scheduler.add_job(
        sample_and_store,
        "interval",
        seconds=settings.telemetry_interval,
        max_instances=1,
        coalesce=True,
        id="telemetry_write",
    )

    # Daily retention prune — first run at startup, then every 24 h
    async def _prune() -> None:
        await prune_old(settings.retention_days)

    _scheduler.add_job(
        _prune,
        "interval",
        hours=24,
        max_instances=1,
        coalesce=True,
        id="telemetry_prune",
    )

    _scheduler.start()
    logger.debug("scheduler started  jobs=%d", len(_scheduler.get_jobs()))


def stop_scheduler() -> None:
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.debug("scheduler stopped")
