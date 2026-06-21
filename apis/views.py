"""
DRF viewsets — the platform's HTTP surface.

Composition root: imports models/services/tasks across domain apps, which is
allowed only here. Domain apps stay free of any DRF dependency.
"""

from __future__ import annotations

from django.conf import settings
from rest_framework import mixins, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.enums import AgencyRole
from agencies.models import Agency
from biometrics.enums import SamplePurpose, ScanStatus
from biometrics.models import BiometricSample, Subject
from biometrics.tasks import extract_template
from search.models import SearchQuery
from search.services import SubjectSearchService

from apis.permissions import IsAgencyAdmin, IsAgencyMember
from apis.serializers import (
    AgencySerializer,
    BiometricSampleSerializer,
    SearchQuerySerializer,
    SearchRequestSerializer,
    SearchResultSerializer,
    SubjectSerializer,
)


class AgencyViewSet(viewsets.ModelViewSet):
    """Agencies. System admins manage all; agency users see only their own."""

    serializer_class = AgencySerializer
    permission_classes = [IsAuthenticated, IsAgencyAdmin]

    def get_queryset(self):
        user = self.request.user
        qs = Agency.objects.alive()
        if user.role == AgencyRole.SYSTEM_ADMIN:
            return qs
        return qs.filter(pk=user.agency_id)


class AgencyScopedModelViewSet(viewsets.ModelViewSet):
    """Base viewset that scopes every queryset to the request user's agency
    and stamps ``agency``/``created_by`` on create."""

    permission_classes = [IsAuthenticated, IsAgencyMember]

    def get_queryset(self):
        return self.model.objects.for_user(self.request.user).alive()

    def perform_create(self, serializer) -> None:
        serializer.save(agency_id=self.request.user.agency_id, created_by=self.request.user)


class SubjectViewSet(AgencyScopedModelViewSet):
    model = Subject
    serializer_class = SubjectSerializer


class BiometricSampleViewSet(AgencyScopedModelViewSet):
    model = BiometricSample
    serializer_class = BiometricSampleSerializer


class SearchViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    """``POST /api/v1/search/`` — the exists-check.

    Creates a probe sample, extracts its template, runs the gallery match, and
    returns ``{exists, match, score, request_id}``.
    """

    permission_classes = [IsAuthenticated, IsAgencyMember]

    def get_queryset(self):
        return SearchQuery.objects.for_user(self.request.user).select_related(
            "probe_sample", "best_match"
        )

    def get_serializer_class(self):
        if self.action == "create":
            return SearchRequestSerializer
        if self.action == "retrieve":
            return SearchQuerySerializer
        return SearchResultSerializer

    def create(self, request, *args, **kwargs):
        payload = SearchRequestSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        data = payload.validated_data
        user = request.user

        probe = BiometricSample.objects.create(
            agency_id=user.agency_id,
            subject=None,
            modality=data["modality"],
            purpose=SamplePurpose.PROBE,
            image=data["image"],
            finger_position=data.get("finger_position", ""),
            scan_status=ScanStatus.CLEAN,  # probes are scanned inline upstream
            created_by=user,
        )

        # Extract the probe's template synchronously so we can answer now.
        try:
            extract_template(str(probe.pk))
        except NotImplementedError:
            return Response(
                {"detail": "Feature extractor for this modality is not configured."},
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        threshold = data.get("threshold", settings.MATCH_THRESHOLD)
        query = SearchQuery.objects.create(
            agency_id=user.agency_id,
            probe_sample=probe,
            threshold=threshold,
            created_by=user,
        )
        SubjectSearchService(query).run()

        result = SearchResultSerializer(query)
        return Response(result.data, status=status.HTTP_201_CREATED)
