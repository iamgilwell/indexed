"""Ensure the Celery app is loaded when Django starts."""

from __future__ import annotations

from core.celery import app as celery_app

__all__ = ("celery_app",)
