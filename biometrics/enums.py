"""
Biometric domain vocabulary.

This app *owns* these enums. Other apps must not import them: ``search``
derives modality from a sample relation, and the ``apis`` composition layer is
the only place allowed to import across domain apps.
"""

from __future__ import annotations

from django.db import models


class Gender(models.TextChoices):
    MALE = "MALE", "Male"
    FEMALE = "FEMALE", "Female"


class BiometricModality(models.TextChoices):
    """The kinds of biometric the platform can extract and match."""

    FINGERPRINT = "FINGERPRINT", "Fingerprint"
    FACE = "FACE", "Face"


class SamplePurpose(models.TextChoices):
    """Why an image was captured."""

    ENROLLMENT = "ENROLLMENT", "Enrollment"  # added to the gallery
    PROBE = "PROBE", "Probe"  # a one-off search query, not enrolled


class ScanStatus(models.TextChoices):
    """Malware/quality gate. Only CLEAN samples may be extracted or served."""

    PENDING = "PENDING", "Pending"
    CLEAN = "CLEAN", "Clean"
    QUARANTINED = "QUARANTINED", "Quarantined"


class ExtractionStatus(models.TextChoices):
    """Lifecycle of a feature-extraction job for a sample."""

    PENDING = "PENDING", "Pending"
    EXTRACTED = "EXTRACTED", "Extracted"
    FAILED = "FAILED", "Failed"


class FingerPosition(models.TextChoices):
    """ANSI/NIST finger position codes (1-10), plus UNKNOWN."""

    RIGHT_THUMB = "RIGHT_THUMB", "Right thumb"
    RIGHT_INDEX = "RIGHT_INDEX", "Right index"
    RIGHT_MIDDLE = "RIGHT_MIDDLE", "Right middle"
    RIGHT_RING = "RIGHT_RING", "Right ring"
    RIGHT_LITTLE = "RIGHT_LITTLE", "Right little"
    LEFT_THUMB = "LEFT_THUMB", "Left thumb"
    LEFT_INDEX = "LEFT_INDEX", "Left index"
    LEFT_MIDDLE = "LEFT_MIDDLE", "Left middle"
    LEFT_RING = "LEFT_RING", "Left ring"
    LEFT_LITTLE = "LEFT_LITTLE", "Left little"
    UNKNOWN = "UNKNOWN", "Unknown"
