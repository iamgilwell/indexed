"""Search lifecycle enum (owned by the search app)."""

from __future__ import annotations

from django.db import models


class SearchStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    RUNNING = "RUNNING", "Running"
    COMPLETED = "COMPLETED", "Completed"
    FAILED = "FAILED", "Failed"
