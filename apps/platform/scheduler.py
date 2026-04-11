from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from django.conf import settings


def build_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone=settings.TIME_ZONE)
    scheduler.configure(job_defaults={"coalesce": True, "max_instances": 1})
    return scheduler


def bootstrap_scheduler() -> Optional[BackgroundScheduler]:
    if not settings.PLATFORM_ENABLE_SCHEDULER:
        return None

    scheduler = build_scheduler()
    if not scheduler.running:
        scheduler.start(paused=True)
    return scheduler
