from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from app.analysis.hair import MediaPipeHairSegmenter, _estimate_mask_color
from app.analysis.schemas import Landmark


def test_hair_color_uses_mask_pixels_and_returns_rgb_hex_lab_and_reliability() -> None:
    pixels = np.full((32 * 32, 3), (92, 58, 42), dtype=np.uint8)
    confidence = np.full(len(pixels), 0.9, dtype=np.float32)

    estimate = _estimate_mask_color(pixels, confidence)

    assert estimate.status == "estimated"
    assert estimate.rgb == [92, 58, 42]
    assert estimate.hex == "#5C3A2A"
    assert len(estimate.lab) == 3
    assert estimate.category == "Dark brown"
    assert estimate.quality is not None
    assert estimate.reliability in {"low", "moderate", "usable"}


def test_hair_estimate_is_unknown_when_no_segmentation_model_is_configured(
    synthetic_landmarks: list[Landmark],
    tmp_path: Path,
) -> None:
    estimate = MediaPipeHairSegmenter(tmp_path / "missing.tflite").estimate(
        np.zeros((512, 512, 3), dtype=np.uint8),
        synthetic_landmarks,
    )

    assert estimate.status == "unknown"
    assert estimate.source == "unavailable"
    assert "manually" in estimate.note


@pytest.mark.integration
def test_actual_hair_model_does_not_force_hair_color_for_a_blank_scene(
    synthetic_landmarks: list[Landmark],
) -> None:
    model_path = Path(__file__).parents[1] / "models" / "hair_segmenter.tflite"
    if not model_path.is_file():
        pytest.skip("Run backend/scripts/download_hair_model.py to fetch the pinned model.")
    estimate = MediaPipeHairSegmenter(model_path).estimate(
        np.zeros((512, 512, 3), dtype=np.uint8),
        synthetic_landmarks,
    )
    assert estimate.status == "unknown"
    assert estimate.source == "unavailable"
