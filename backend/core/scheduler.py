from apscheduler.schedulers.asyncio import AsyncIOScheduler
from core.config import settings

_scheduler: AsyncIOScheduler | None = None


def start_scheduler() -> None:
    global _scheduler
    from services.metrics.collector import collect_and_broadcast  # lazy to avoid circular import

    _scheduler = AsyncIOScheduler(timezone="UTC")
    _scheduler.add_job(
        collect_and_broadcast,
        "interval",
        seconds=settings.refresh_interval,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()


def stop_scheduler() -> None:
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
