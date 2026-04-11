import os

from django.apps import AppConfig


class PlatformConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.platform"
    verbose_name = "Platform"

    def ready(self) -> None:
        if os.getenv("RUN_MAIN") == "true":
            from .scheduler import bootstrap_scheduler

            bootstrap_scheduler()
