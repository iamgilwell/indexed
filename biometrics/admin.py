from django.contrib import admin

from biometrics.models import (
    BiometricSample,
    FaceTemplate,
    FingerprintTemplate,
    Subject,
)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("external_reference", "agency", "gender", "is_deleted", "created_at")
    list_filter = ("agency", "gender", "is_deleted")
    search_fields = ("external_reference", "notes")
    readonly_fields = ("created_at", "updated_at", "deleted_at", "deleted_by")
    raw_id_fields = ("agency",)


@admin.register(BiometricSample)
class BiometricSampleAdmin(admin.ModelAdmin):
    list_display = ("id", "agency", "subject", "modality", "purpose", "scan_status", "created_at")
    list_filter = ("agency", "modality", "purpose", "scan_status", "is_deleted")
    search_fields = ("id",)
    readonly_fields = ("created_at", "updated_at", "deleted_at", "deleted_by")
    raw_id_fields = ("agency", "subject")


class BaseTemplateAdmin(admin.ModelAdmin):
    """Shared admin config for the per-modality template tables."""

    list_display = ("id", "agency", "subject", "extractor_name", "extractor_version", "status", "created_at")
    list_filter = ("agency", "status", "extractor_name")
    search_fields = ("id",)
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("agency", "subject", "sample")
    # The embedding vector is large and not human-meaningful — hide it.
    exclude = ("embedding",)


@admin.register(FaceTemplate)
class FaceTemplateAdmin(BaseTemplateAdmin):
    pass


@admin.register(FingerprintTemplate)
class FingerprintTemplateAdmin(BaseTemplateAdmin):
    list_filter = BaseTemplateAdmin.list_filter + ("finger_position",)
