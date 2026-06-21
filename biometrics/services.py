"""
Feature extraction — the pluggable ML seam.

Class-based per ``CLAUDE.md``. An abstract ``FeatureExtractor`` defines the
contract; concrete extractors implement it per modality and register
themselves in ``EXTRACTORS``. The real model wiring (a fingerprint/face model,
optionally driven by an OpenClaw-orchestrated pipeline) replaces the
``NotImplementedError`` bodies — everything downstream already speaks the
``extract() -> list[float]`` contract.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from biometrics.enums import BiometricModality
from biometrics.models import (
    BiometricSample,
    FaceTemplate,
    FingerprintTemplate,
)


class FeatureExtractor(ABC):
    """Turns a CLEAN ``BiometricSample`` into a normalized embedding vector."""

    name: str = "abstract"
    version: str = "0.0.0"
    modality: BiometricModality

    @abstractmethod
    def extract(self, sample: BiometricSample) -> list[float]:
        """Return the embedding for ``sample.image``.

        Must return a unit-normalized vector of the modality's configured
        dimension so cosine distance is meaningful at search time.
        """
        raise NotImplementedError

    def template_model(self) -> type:
        """The concrete template model this extractor populates."""
        return {
            BiometricModality.FACE: FaceTemplate,
            BiometricModality.FINGERPRINT: FingerprintTemplate,
        }[self.modality]


class FaceFeatureExtractor(FeatureExtractor):
    name = "face-extractor"
    version = "0.1.0-stub"
    modality = BiometricModality.FACE

    def extract(self, sample: BiometricSample) -> list[float]:
        # TODO: run the real facial-embedding model on sample.image.
        raise NotImplementedError("Wire the facial feature model here.")


class FingerprintFeatureExtractor(FeatureExtractor):
    name = "fingerprint-extractor"
    version = "0.1.0-stub"
    modality = BiometricModality.FINGERPRINT

    def extract(self, sample: BiometricSample) -> list[float]:
        # TODO: run the real fingerprint feature model on sample.image.
        raise NotImplementedError("Wire the fingerprint feature model here.")


EXTRACTORS: dict[str, FeatureExtractor] = {
    BiometricModality.FACE.value: FaceFeatureExtractor(),
    BiometricModality.FINGERPRINT.value: FingerprintFeatureExtractor(),
}


def get_extractor(modality: str) -> FeatureExtractor:
    """Resolve the extractor for a modality value, or raise ``KeyError``."""
    return EXTRACTORS[modality]
