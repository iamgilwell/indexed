"""
Generic, domain-free querysets/managers — the reusable query infrastructure
shared by every app, analogous to the abstract models in ``base.models``.

These classes reference fields *by name convention* (``is_deleted``,
``agency_id``) but import NO domain app. ``base`` stays a leaf: domain apps
depend on it, it depends on nothing of theirs.
"""

from __future__ import annotations

from django.db import models


class SoftDeleteQuerySet(models.QuerySet):
    """Exposes ``.alive()`` to exclude soft-deleted rows.

    Opt-in (not a default filter) so admin restore flows can still reach
    deleted rows via the unfiltered manager.
    """

    def alive(self) -> "SoftDeleteQuerySet":
        return self.filter(is_deleted=False)


class AgencyScopedQuerySet(SoftDeleteQuerySet):
    """Tenant isolation for any model that carries an ``agency`` FK.

    Scoping is absolute: a user only ever sees their own agency's rows.
    ``SYSTEM_ADMIN`` (cross-agency platform operator) has no ``agency`` and
    therefore gets ``.none()`` here — they operate via the Django admin, not
    the agency-scoped API.
    """

    def for_agency(self, agency_id) -> "AgencyScopedQuerySet":
        if agency_id is None:
            return self.none()
        return self.filter(agency_id=agency_id)

    def for_user(self, user) -> "AgencyScopedQuerySet":
        if user is None or not getattr(user, "is_authenticated", False):
            return self.none()
        return self.for_agency(getattr(user, "agency_id", None))


class AgencyScopedManager(models.Manager.from_queryset(AgencyScopedQuerySet)):
    """Default manager for agency-owned models.

    ``Model.objects.all()`` returns every row in the table — production code
    must scope with ``.for_user(request.user)``. Code review enforces this.
    """
