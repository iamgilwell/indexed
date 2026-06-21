"""
DRF serializers for every domain model.

Per ``CLAUDE.md``, ALL API code lives in the ``apis`` app. This is the
composition root, so importing across domain apps here is expected and
allowed.
"""

from __future__ import annotations

from rest_framework import serializers

from agencies.models import Agency
from biometrics.enums import BiometricModality, FingerPosition
from biometrics.models import BiometricSample, Subject
from search.models import SearchMatch, SearchQuery


class AgencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Agency
        fields = ["id", "name", "code", "contact_email", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = [
            "id",
            "external_reference",
            "gender",
            "date_of_birth",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class SubjectSummarySerializer(serializers.ModelSerializer):
    """Compact subject representation embedded in a search result."""

    class Meta:
        model = Subject
        fields = ["id", "external_reference", "gender"]


class BiometricSampleSerializer(serializers.ModelSerializer):
    class Meta:
        model = BiometricSample
        fields = [
            "id",
            "subject",
            "modality",
            "purpose",
            "image",
            "finger_position",
            "quality_score",
            "scan_status",
            "captured_at",
            "created_at",
        ]
        read_only_fields = ["id", "scan_status", "created_at"]


class SearchMatchSerializer(serializers.ModelSerializer):
    subject = SubjectSummarySerializer(read_only=True)

    class Meta:
        model = SearchMatch
        fields = ["subject", "score", "rank", "is_above_threshold"]


class SearchRequestSerializer(serializers.Serializer):
    """Inbound payload for ``POST /api/v1/search/`` (a probe)."""

    modality = serializers.ChoiceField(choices=BiometricModality.choices)
    image = serializers.ImageField()
    threshold = serializers.FloatField(required=False, min_value=0.0, max_value=1.0)
    finger_position = serializers.ChoiceField(
        choices=FingerPosition.choices, required=False, allow_blank=True
    )


class SearchResultSerializer(serializers.ModelSerializer):
    """The exists-check answer."""

    request_id = serializers.UUIDField(source="id", read_only=True)
    match = SubjectSummarySerializer(source="best_match", read_only=True)
    score = serializers.FloatField(source="best_score", read_only=True)
    modality = serializers.CharField(read_only=True)

    class Meta:
        model = SearchQuery
        fields = [
            "request_id",
            "modality",
            "exists",
            "match",
            "score",
            "threshold",
            "candidate_count",
            "status",
            "created_at",
        ]
        read_only_fields = fields


class SearchQuerySerializer(SearchResultSerializer):
    """Detailed search record including the ranked candidate list."""

    matches = SearchMatchSerializer(many=True, read_only=True)

    class Meta(SearchResultSerializer.Meta):
        fields = SearchResultSerializer.Meta.fields + ["matches"]
        read_only_fields = fields
