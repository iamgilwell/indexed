"""
API URL routing — all endpoints under ``/api/v1/``.

Per ``CLAUDE.md``, this is the single place REST routes are declared.
"""

from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apis.views import (
    AgencyViewSet,
    BiometricSampleViewSet,
    SearchViewSet,
    SubjectViewSet,
)

app_name = "apis"

router = DefaultRouter()
router.register("agencies", AgencyViewSet, basename="agency")
router.register("subjects", SubjectViewSet, basename="subject")
router.register("samples", BiometricSampleViewSet, basename="sample")
router.register("search", SearchViewSet, basename="search")

urlpatterns = [
    path("v1/", include((router.urls, "v1"))),
]
