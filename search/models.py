"""
Search records.

A ``SearchQuery`` is one "does this person exist?" request against an agency's
gallery; ``exists`` is the boolean answer (null until completed). ``SearchMatch``
rows are the ranked candidates considered.

Decoupling note: this app references the biometrics app ONLY via string FKs
(``"biometrics.BiometricSample"`` / ``"biometrics.Subject"``) and reads
``modality`` off the probe sample. It never imports biometrics' Python — the
search execution logic in ``search.services`` resolves template models lazily
via ``apps.get_model``.
"""

from __future__ import annotations

from django.db import models

from base.models import AuditModel, TimeStampedModel, UUIDPrimaryKeyModel
from base.managers import AgencyScopedManager
from search.enums import SearchStatus


class SearchQuery(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel):
    """A single biometric identification request.

    The UUID primary key doubles as the externally-visible ``request_id``.
    """

    agency = models.ForeignKey(
        "agencies.Agency",
        on_delete=models.PROTECT,
        related_name="search_queries",
        db_index=True,
    )
    probe_sample = models.ForeignKey(
        "biometrics.BiometricSample",
        on_delete=models.PROTECT,
        related_name="search_queries",
    )
    threshold = models.FloatField(
        help_text="Minimum similarity for a positive match (0-1, cosine similarity).",
    )
    status = models.CharField(
        max_length=20,
        choices=SearchStatus.choices,
        default=SearchStatus.PENDING,
        db_index=True,
    )
    exists = models.BooleanField(
        null=True,
        help_text="The boolean answer: True if a match cleared the threshold. Null until completed.",
    )
    best_match = models.ForeignKey(
        "biometrics.Subject",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    best_score = models.FloatField(null=True, blank=True)
    candidate_count = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    objects = AgencyScopedManager()

    class Meta:
        db_table = "search_query"
        ordering = ["-created_at"]
        verbose_name = "search query"
        verbose_name_plural = "search queries"
        indexes = [
            models.Index(fields=["agency", "-created_at"]),
            models.Index(fields=["agency", "status"]),
        ]

    def __str__(self) -> str:
        return f"SearchQuery {self.pk}"

    @property
    def modality(self) -> str:
        """Derived from the probe sample — search owns no modality enum."""
        return self.probe_sample.modality


class SearchMatch(UUIDPrimaryKeyModel, TimeStampedModel):
    """A single ranked candidate considered for a ``SearchQuery``."""

    query = models.ForeignKey(
        SearchQuery,
        on_delete=models.CASCADE,
        related_name="matches",
    )
    subject = models.ForeignKey(
        "biometrics.Subject",
        on_delete=models.PROTECT,
        related_name="+",
    )
    score = models.FloatField(help_text="Cosine similarity (1 = identical).")
    rank = models.PositiveIntegerField()
    is_above_threshold = models.BooleanField(default=False)

    class Meta:
        db_table = "search_match"
        ordering = ["query", "rank"]
        verbose_name_plural = "search matches"
        constraints = [
            models.UniqueConstraint(fields=["query", "subject"], name="uniq_match_query_subject"),
        ]

    def __str__(self) -> str:
        return f"Match<{self.subject_id}> rank {self.rank} ({self.score:.3f})"
