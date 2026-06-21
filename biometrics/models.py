"""
Biometric data model.

A ``Subject`` is an enrolled person. A ``BiometricSample`` is a single uploaded
image (enrollment or probe). Feature extraction turns a CLEAN sample into a
``FaceTemplate`` or ``FingerprintTemplate`` whose ``embedding`` (pgvector) is
what the search actually matches against.

Templates are split per modality because the two embeddings have different
dimensions and different HNSW indexes — a single table can't hold two vector
columns of different sizes cleanly.
"""

from __future__ import annotations

from django.db import models
from django.utils.text import get_valid_filename
from pgvector.django import HnswIndex, VectorField

from base.models import (
    AuditModel,
    SoftDeleteModel,
    TimeStampedModel,
    UUIDPrimaryKeyModel,
)
from biometrics.constants import FACE_EMBEDDING_DIM, FINGERPRINT_EMBEDDING_DIM
from biometrics.enums import (
    BiometricModality,
    ExtractionStatus,
    FingerPosition,
    Gender,
    SamplePurpose,
    ScanStatus,
)
from biometrics.managers import SampleManager, SubjectManager


def sample_image_upload_to(instance: "BiometricSample", filename: str) -> str:
    """Agency-partitioned, modality-segmented, sanitized storage path.

    Layout:  biometrics/<agency_code>/<modality_lower>/<safe_filename>

    Partitioning by agency code lets a shared bucket be isolated per agency
    with IAM path rules.
    """
    name = get_valid_filename(filename)[:120] or "sample"
    agency_code = instance.agency.code if instance.agency_id else "unknown"
    modality = (instance.modality or "unknown").lower()
    return f"biometrics/{agency_code}/{modality}/{name}"


class Subject(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel, SoftDeleteModel):
    """A person enrolled in an agency's gallery."""

    agency = models.ForeignKey(
        "agencies.Agency",
        on_delete=models.PROTECT,
        related_name="subjects",
        db_index=True,
    )
    external_reference = models.CharField(
        max_length=128,
        help_text="The agency's own identifier for this person (case number, ID, etc.).",
    )
    gender = models.CharField(max_length=6, choices=Gender.choices, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    objects = SubjectManager()

    class Meta:
        db_table = "biometrics_subject"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["agency", "external_reference"],
                name="uniq_subject_agency_external_reference",
            )
        ]
        indexes = [
            models.Index(fields=["agency", "external_reference"]),
            models.Index(fields=["agency", "-created_at"]),
        ]

    def __str__(self) -> str:
        return self.external_reference


class BiometricSample(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel, SoftDeleteModel):
    """A single uploaded biometric image — enrollment or probe."""

    agency = models.ForeignKey(
        "agencies.Agency",
        on_delete=models.PROTECT,
        related_name="samples",
        db_index=True,
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="samples",
        help_text="Null for a probe that is not (yet) attached to an enrolled subject.",
    )
    modality = models.CharField(max_length=20, choices=BiometricModality.choices, db_index=True)
    purpose = models.CharField(
        max_length=20,
        choices=SamplePurpose.choices,
        default=SamplePurpose.ENROLLMENT,
        db_index=True,
    )
    image = models.FileField(upload_to=sample_image_upload_to)
    finger_position = models.CharField(
        max_length=20,
        choices=FingerPosition.choices,
        blank=True,
        help_text="Fingerprint samples only.",
    )
    quality_score = models.FloatField(null=True, blank=True)
    scan_status = models.CharField(
        max_length=20,
        choices=ScanStatus.choices,
        default=ScanStatus.PENDING,
        db_index=True,
    )
    captured_at = models.DateTimeField(null=True, blank=True)

    objects = SampleManager()

    class Meta:
        db_table = "biometrics_sample"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["agency", "modality", "purpose"]),
            models.Index(fields=["agency", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.get_modality_display()} sample {self.pk}"


class BiometricTemplate(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel):
    """Abstract base for an extracted, matchable feature template.

    Concrete subclasses add the modality-specific ``embedding`` VectorField
    (different dimensions per modality) and their own HNSW index.
    """

    agency = models.ForeignKey(
        "agencies.Agency",
        on_delete=models.PROTECT,
        related_name="%(class)ss",
        db_index=True,
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="%(class)ss",
    )
    sample = models.OneToOneField(
        BiometricSample,
        on_delete=models.CASCADE,
        related_name="%(class)s",
    )
    extractor_name = models.CharField(max_length=100)
    extractor_version = models.CharField(max_length=50)
    quality_score = models.FloatField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=ExtractionStatus.choices,
        default=ExtractionStatus.EXTRACTED,
        db_index=True,
    )

    objects = SubjectManager()  # agency-scoped

    class Meta:
        abstract = True


class FaceTemplate(BiometricTemplate):
    """A facial feature embedding (reverse accessor: ``subject.facetemplates``)."""

    embedding = VectorField(dimensions=FACE_EMBEDDING_DIM)

    class Meta:
        db_table = "biometrics_face_template"
        ordering = ["-created_at"]
        indexes = [
            HnswIndex(
                name="face_template_embedding_hnsw",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
            models.Index(fields=["agency", "subject"]),
        ]

    def __str__(self) -> str:
        return f"FaceTemplate<{self.subject_id}>"


class FingerprintTemplate(BiometricTemplate):
    """A fingerprint feature embedding (+ optional classical minutiae)."""

    embedding = VectorField(dimensions=FINGERPRINT_EMBEDDING_DIM)
    finger_position = models.CharField(
        max_length=20,
        choices=FingerPosition.choices,
        default=FingerPosition.UNKNOWN,
    )
    minutiae = models.JSONField(
        null=True,
        blank=True,
        help_text="Optional classical minutiae template, if the extractor emits one.",
    )

    class Meta:
        db_table = "biometrics_fingerprint_template"
        ordering = ["-created_at"]
        indexes = [
            HnswIndex(
                name="fp_template_embedding_hnsw",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
            models.Index(fields=["agency", "subject"]),
        ]

    def __str__(self) -> str:
        return f"FingerprintTemplate<{self.subject_id}>"
