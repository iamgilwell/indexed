"""
Custom user model.

Defined up front (before the first migration) per Django best practice — the
user model is painful to swap later. References the agency via the string FK
``"agencies.Agency"`` so accounts never imports the agencies app's Python.
"""

from __future__ import annotations

import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models

from accounts.enums import AgencyRole


class User(AbstractUser):
    """Authenticated operator/admin/auditor of the platform.

    ``agency`` is null only for ``SYSTEM_ADMIN`` (the cross-agency platform
    operator); all other roles are bound to a single agency and see only that
    agency's data.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField("email address", unique=True)
    agency = models.ForeignKey(
        "agencies.Agency",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
        help_text="Null for SYSTEM_ADMIN; required for every agency-scoped role.",
    )
    role = models.CharField(
        max_length=20,
        choices=AgencyRole.choices,
        default=AgencyRole.OPERATOR,
        db_index=True,
    )

    class Meta:
        db_table = "accounts_user"
        ordering = ["username"]

    def __str__(self) -> str:
        return self.get_username()

    @property
    def is_system_admin(self) -> bool:
        return self.role == AgencyRole.SYSTEM_ADMIN
