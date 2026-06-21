"""
Agency — the tenant.

A government agency is the unit of tenancy: every biometric record, sample,
and search belongs to exactly one agency, and users only ever see their own
agency's data (see ``base.managers.AgencyScopedManager``).

This app is a leaf: it imports only ``base`` and is referenced by other apps
via the string FK ``"agencies.Agency"`` — never by importing this module.
"""

from __future__ import annotations

from django.db import models

from base.models import SoftDeleteModel, TimeStampedModel, UUIDPrimaryKeyModel


class Agency(UUIDPrimaryKeyModel, TimeStampedModel, SoftDeleteModel):
    """A government agency authorized to enroll and search biometric records."""

    name = models.CharField(max_length=255)
    code = models.SlugField(
        max_length=32,
        unique=True,
        help_text="Short stable identifier used in storage paths and APIs.",
    )
    contact_email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "agencies_agency"
        ordering = ["name"]
        verbose_name_plural = "agencies"

    def __str__(self) -> str:
        return self.name
