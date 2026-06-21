"""User-role enum (owned by the accounts app)."""

from __future__ import annotations

from django.db import models


class AgencyRole(models.TextChoices):
    """A user's role.

    ``SYSTEM_ADMIN`` is the cross-agency platform operator and has no
    ``agency``; every other role is scoped to a single agency.
    """

    SYSTEM_ADMIN = "SYSTEM_ADMIN", "System Admin"
    AGENCY_ADMIN = "AGENCY_ADMIN", "Agency Admin"
    OPERATOR = "OPERATOR", "Operator"
    AUDITOR = "AUDITOR", "Auditor"
