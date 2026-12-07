from __future__ import annotations

from typing import Protocol

import numpy as np

from app.analysis.errors import AnalysisError
from app.analysis.features import extract_profile
from app.analysis.hair import MediaPipeHairSegmenter
from app.analysis.image import DecodedImage, decode_image
from app.analysis.landmarks import MODEL_NAME
from app.analysis.schemas import AnalysisResult, ColorEstimate, ImageValidationResult, Landmark


class LandmarkDetector(Protocol):
    def detect(
        self, rgb: np.ndarray, width: int, height: int
    ) -> list[list[Landmark]]: ...


class HairSegmenter(Protocol):
    def estimate(self, rgb: np.ndarray, points: list[Landmark]) -> ColorEstimate: ...


class FacialAnalysisService:
    def __init__(
        self,
        detector: LandmarkDetector,
        hair_segmenter: HairSegmenter | None = None,
    ) -> None:
        self.detector = detector
        self.hair_segmenter = hair_segmenter or MediaPipeHairSegmenter()

    def close(self) -> None:
        for component in (self.detector, self.hair_segmenter):
            close = getattr(component, "close", None)
            if close is not None:
                close()

    def validate(
        self,
        payload: bytes,
        filename: str | None,
        content_type: str | None,
    ) -> ImageValidationResult:
        decoded = decode_image(payload, filename, content_type)
        height, width = decoded.rgb.shape[:2]
        faces = self.detector.detect(decoded.rgb, width, height)
        if not faces:
            raise AnalysisError(
                "no_face_detected",
                "No face was detected. Use a clear, front-facing selfie and try again.",
            )
        if len(faces) > 1:
            raise AnalysisError(
                "multiple_faces_detected",
                "More than one face was detected. Upload a photo with only you in frame.",
            )
        profile = extract_profile(decoded.rgb, decoded.quality, faces[0], MODEL_NAME)
        return ImageValidationResult(
            valid=True,
            image_quality=decoded.quality,
            face_count=len(faces),
            detected_landmark_count=len(faces[0]),
            warnings=profile.warnings,
        )

    def analyze(
        self,
        payload: bytes,
        filename: str | None,
        content_type: str | None,
    ) -> tuple[DecodedImage, AnalysisResult]:
        decoded = decode_image(payload, filename, content_type)
        height, width = decoded.rgb.shape[:2]
        faces = self.detector.detect(decoded.rgb, width, height)
        if not faces:
            raise AnalysisError(
                "no_face_detected",
                "No face was detected. Use a clear, front-facing selfie and try again.",
            )
        if len(faces) > 1:
            raise AnalysisError(
                "multiple_faces_detected",
                "More than one face was detected. Upload a photo with only you in frame.",
            )
        from datetime import datetime, timezone
        from uuid import uuid4

        hair = self.hair_segmenter.estimate(decoded.rgb, faces[0])
        profile = extract_profile(
            decoded.rgb,
            decoded.quality,
            faces[0],
            MODEL_NAME,
            hair_color=hair,
        )
        result = AnalysisResult(
            id=str(uuid4()),
            created_at=datetime.now(timezone.utc),
            profile=profile,
            landmarks=faces[0],
        )
        return decoded, result
