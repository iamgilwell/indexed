"""Celery tasks for asynchronous feature extraction."""

from __future__ import annotations

from celery import shared_task

from biometrics.enums import ExtractionStatus, ScanStatus
from biometrics.models import BiometricSample
from biometrics.services import get_extractor


@shared_task
def extract_template(sample_id: str) -> str | None:
    """Extract and persist a feature template for a CLEAN sample.

    Returns the created template's id, or ``None`` if the sample isn't ready
    (e.g. not yet virus-scanned). Idempotent: skips if a template exists.
    """
    sample = BiometricSample.objects.select_related("agency", "subject").get(pk=sample_id)
    if sample.scan_status != ScanStatus.CLEAN:
        return None

    extractor = get_extractor(sample.modality)
    template_model = extractor.template_model()

    if template_model.objects.filter(sample=sample).exists():
        return None

    embedding = extractor.extract(sample)

    extra: dict = {}
    if hasattr(template_model, "finger_position"):
        extra["finger_position"] = sample.finger_position or None

    template = template_model.objects.create(
        agency=sample.agency,
        subject=sample.subject,
        sample=sample,
        embedding=embedding,
        extractor_name=extractor.name,
        extractor_version=extractor.version,
        quality_score=sample.quality_score,
        status=ExtractionStatus.EXTRACTED,
        **{k: v for k, v in extra.items() if v is not None},
    )
    return str(template.pk)
