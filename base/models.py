"""
Mechanical abstract base models — the project's only shared model code.

This module is a dependency-free *leaf*: it contains abstract base classes
ONLY (no concrete models, no tables, no domain enums, no tenancy). Domain
apps import from here; they never import from each other.

Because every class here is ``abstract = True`` this package is intentionally
NOT listed in ``INSTALLED_APPS`` — abstract models create no tables and need
no app registry entry.

Compose what a model needs, in this order:

    class Subject(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel, SoftDeleteModel):
        ...
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from base.managers import SoftDeleteQuerySet


class UUIDPrimaryKeyModel(models.Model):
    """Non-enumerable UUID primary key.

    Used for every externally-referenced record so IDs in URLs/APIs can't be
    guessed or counted — important for a system holding biometric data.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimeStampedModel(models.Model):
    """``created_at`` / ``updated_at`` audit timestamps."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AuditModel(models.Model):
    """``created_by`` / ``updated_by`` FKs to the user model.

    Set explicitly by the view/service layer, never by signals, so the actor
    is always the authenticated request user.
    """

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_%(app_label)s_%(class)s_set",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_%(app_label)s_%(class)s_set",
    )

    class Meta:
        abstract = True


class SoftDeleteModel(models.Model):
    """Reversible deletion via ``is_deleted`` / ``deleted_at`` flags.

    Biometric records are never hard-deleted on the request path; retention
    and purge are handled deliberately by a separate, audited job.
    """

    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deleted_%(app_label)s_%(class)s_set",
    )

    objects = SoftDeleteQuerySet.as_manager()

    class Meta:
        abstract = True

    def soft_delete(self, user=None) -> None:
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.deleted_by = user
        self.save(update_fields=["is_deleted", "deleted_at", "deleted_by"])

    def restore(self) -> None:
        self.is_deleted = False
        self.deleted_at = None
        self.deleted_by = None
        self.save(update_fields=["is_deleted", "deleted_at", "deleted_by"])
