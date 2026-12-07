from __future__ import annotations

import numpy as np
import pytest
from pathlib import Path

from app.analysis.errors import AnalysisError
from app.analysis.service import FacialAnalysisService
from app.analysis.schemas import Landmark
from conftest import textured_png


class FixtureDetector:
    def __init__(self, faces: list[list[Landmark]]) -> None:
        self.faces = faces

    def detect(self, rgb: np.ndarray, width: int, height: int) -> list[list[Landmark]]:
        return self.faces


def test_reports_no_face_using_explicit_test_detector() -> None:
    service = FacialAnalysisService(FixtureDetector([]))
    with pytest.raises(AnalysisError) as error:
        service.validate(textured_png(), "scene.png", "image/png")
    assert error.value.code == "no_face_detected"


def test_rejects_multiple_faces_using_explicit_test_detector(
    synthetic_landmarks: list[Landmark],
) -> None:
    service = FacialAnalysisService(FixtureDetector([synthetic_landmarks, synthetic_landmarks]))
    with pytest.raises(AnalysisError) as error:
        service.validate(textured_png(), "scene.png", "image/png")
    assert error.value.code == "multiple_faces_detected"


def test_missing_model_asset_returns_service_unavailable() -> None:
    from app.analysis.landmarks import MediaPipeLandmarker

    detector = MediaPipeLandmarker(Path("missing-face-model.task"))
    with pytest.raises(AnalysisError) as error:
        detector.detect(np.zeros((512, 512, 3), dtype=np.uint8), 512, 512)
    assert error.value.code == "model_not_configured"
    assert error.value.status_code == 503


@pytest.mark.integration
def test_real_mediapipe_model_runs_and_rejects_a_non_face_scene() -> None:
    from app.analysis.landmarks import MediaPipeLandmarker, configured_model_path

    if not configured_model_path().is_file():
        pytest.skip("Run backend/scripts/download_face_model.py to fetch the official model.")
    detector = MediaPipeLandmarker()
    try:
        service = FacialAnalysisService(detector)
        with pytest.raises(AnalysisError) as error:
            service.validate(textured_png(), "geometric-scene.png", "image/png")
        assert error.value.code == "no_face_detected"
    finally:
        detector.close()
