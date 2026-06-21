"""
Embedding dimensions per modality.

Defaults are overridable via settings so the extractor model can change
without a code edit. The ``VectorField`` columns are sized from these at
model-definition time, so changing them requires a migration.
"""

from __future__ import annotations

from django.conf import settings

# ArcFace-style face embeddings are commonly 512-d; fingerprint embedding size
# depends on the extractor. Both default to 512 and are settings-overridable.
FACE_EMBEDDING_DIM: int = getattr(settings, "FACE_EMBEDDING_DIM", 512)
FINGERPRINT_EMBEDDING_DIM: int = getattr(settings, "FINGERPRINT_EMBEDDING_DIM", 512)
