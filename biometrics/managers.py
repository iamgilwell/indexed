"""Domain managers — compose the generic agency-scoped manager from base."""

from __future__ import annotations

from django.db import models

from base.managers import AgencyScopedManager, AgencyScopedQuerySet


class SubjectQuerySet(AgencyScopedQuerySet):
    def enrolled(self) -> "SubjectQuerySet":
        """Subjects with at least one extracted template (i.e. in the gallery)."""
        return self.filter(
            models.Q(facetemplates__isnull=False)
            | models.Q(fingerprinttemplates__isnull=False)
        ).distinct()


SubjectManager = AgencyScopedManager.from_queryset(SubjectQuerySet)
SampleManager = AgencyScopedManager
