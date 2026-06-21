"""Local development settings."""

from __future__ import annotations

from decouple import config

from core.settings.base import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0"]

# Run Celery tasks inline in dev unless a broker is explicitly configured.
CELERY_TASK_ALWAYS_EAGER = config("CELERY_TASK_ALWAYS_EAGER", default=True, cast=bool)
