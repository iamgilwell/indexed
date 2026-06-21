"""
Enrollment samples trigger feature extraction once they pass the scan gate.

Kept deliberately thin: the signal only enqueues the Celery task; all the
real work lives in ``biometrics.tasks.extract_template``.
"""

from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import receiver

from biometrics.enums import SamplePurpose, ScanStatus
from biometrics.models import BiometricSample


@receiver(post_save, sender=BiometricSample, dispatch_uid="biometrics.extract_on_clean")
def enqueue_extraction(sender, instance: BiometricSample, **kwargs) -> None:
    """Queue extraction for a CLEAN enrollment sample.

    Probes are searched synchronously by the API flow, so they're skipped
    here to avoid double extraction.
    """
    if instance.purpose != SamplePurpose.ENROLLMENT:
        return
    if instance.scan_status != ScanStatus.CLEAN:
        return

    from biometrics.tasks import extract_template

    extract_template.delay(str(instance.pk))
