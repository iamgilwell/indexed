"""Celery task for asynchronous search execution."""

from __future__ import annotations

from celery import shared_task

from search.models import SearchQuery
from search.services import SubjectSearchService


@shared_task
def run_search(query_id: str) -> bool | None:
    """Execute a queued ``SearchQuery``; returns its boolean ``exists`` answer."""
    query = SearchQuery.objects.select_related("probe_sample", "agency").get(pk=query_id)
    SubjectSearchService(query).run()
    return query.exists
