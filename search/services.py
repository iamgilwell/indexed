"""
Search execution — the gallery match.

``SubjectSearchService`` takes a completed ``SearchQuery`` whose probe sample
already has an extracted template, runs a pgvector cosine-distance KNN over the
matching modality's template table, records ranked ``SearchMatch`` rows, and
sets the boolean ``exists`` answer plus the best match.

Decoupling: the biometrics template models are resolved lazily via
``apps.get_model`` so this app never imports biometrics' Python. Modality is a
plain string read off the probe sample.
"""

from __future__ import annotations

from django.apps import apps
from django.db import transaction
from django.utils import timezone
from pgvector.django import CosineDistance

from search.enums import SearchStatus
from search.models import SearchMatch, SearchQuery

# Modality value -> (biometrics app_label, template model name). Kept as strings
# to avoid importing the biometrics app.
_TEMPLATE_MODELS: dict[str, tuple[str, str]] = {
    "FACE": ("biometrics", "FaceTemplate"),
    "FINGERPRINT": ("biometrics", "FingerprintTemplate"),
}

# How many nearest candidates to score per search.
DEFAULT_TOP_K = 10


class SubjectSearchService:
    """Runs one ``SearchQuery`` to completion."""

    def __init__(self, query: SearchQuery, top_k: int = DEFAULT_TOP_K) -> None:
        self.query = query
        self.top_k = top_k

    def _template_model(self):
        app_label, model_name = _TEMPLATE_MODELS[self.query.modality]
        return apps.get_model(app_label, model_name)

    def _probe_embedding(self) -> list[float] | None:
        """The probe sample's own template embedding, if extracted."""
        template_model = self._template_model()
        template = template_model.objects.filter(sample=self.query.probe_sample).first()
        return list(template.embedding) if template is not None else None

    @transaction.atomic
    def run(self) -> SearchQuery:
        query = self.query
        query.status = SearchStatus.RUNNING
        query.started_at = timezone.now()
        query.save(update_fields=["status", "started_at"])

        probe = self._probe_embedding()
        if probe is None:
            query.status = SearchStatus.FAILED
            query.completed_at = timezone.now()
            query.save(update_fields=["status", "completed_at"])
            return query

        template_model = self._template_model()
        # Gallery = same agency, excluding the probe's own sample. Cosine
        # distance d in [0, 2]; similarity = 1 - d.
        candidates = (
            template_model.objects.filter(agency_id=query.agency_id)
            .exclude(sample=query.probe_sample)
            .annotate(distance=CosineDistance("embedding", probe))
            .order_by("distance")[: self.top_k]
        )

        SearchMatch.objects.filter(query=query).delete()
        best_score: float | None = None
        best_subject_id = None
        count = 0
        for rank, template in enumerate(candidates, start=1):
            score = 1.0 - float(template.distance)
            above = score >= query.threshold
            SearchMatch.objects.create(
                query=query,
                subject_id=template.subject_id,
                score=score,
                rank=rank,
                is_above_threshold=above,
            )
            if best_score is None or score > best_score:
                best_score, best_subject_id = score, template.subject_id
            count += 1

        exists = best_score is not None and best_score >= query.threshold
        query.candidate_count = count
        query.best_score = best_score
        query.best_match_id = best_subject_id if exists else None
        query.exists = exists
        query.status = SearchStatus.COMPLETED
        query.completed_at = timezone.now()
        query.save(
            update_fields=[
                "candidate_count",
                "best_score",
                "best_match",
                "exists",
                "status",
                "completed_at",
            ]
        )
        return query
