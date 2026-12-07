from __future__ import annotations

import numpy as np
import pytest

from app.analysis.errors import AnalysisError
from app.analysis.features import extract_profile, migrate_profile_data
from app.analysis.schemas import Landmark


def test_extracts_normalized_feature_ratios_and_profile(
    synthetic_face_rgb: np.ndarray,
    synthetic_landmarks: list[Landmark],
    quality,
) -> None:
    profile = extract_profile(
        synthetic_face_rgb,
        quality,
        synthetic_landmarks,
        "MediaPipe Face Landmarker test fixture",
    )
    assert profile.schema_version == "2.0"
    assert profile.geometry.face_length_width_ratio.value == pytest.approx(360 / 272, rel=0.01)
    assert profile.geometry.cheekbone_width_ratio.value == pytest.approx(202 / 272, rel=0.02)
    assert profile.proportions.upper_face_fraction.value is not None
    assert profile.proportions.middle_face_fraction.value is not None
    assert profile.proportions.lower_face_fraction.value is not None
    assert sum(
        (
            profile.proportions.upper_face_fraction.value,
            profile.proportions.middle_face_fraction.value,
            profile.proportions.lower_face_fraction.value,
        )
    ) == pytest.approx(1.0, abs=0.01)
    assert profile.categories.face_shape == "Oval"
    assert profile.categories.left_eye_shape == "Unknown"
    assert profile.categories.left_eye_opening == "Round eye opening"
    assert profile.categories.left_eyelid_type == "Unconfirmed"
    assert profile.colors.skin.status == "estimated"
    assert profile.colors.skin.hex is not None
    assert profile.colors.eyes.status == "estimated"
    assert profile.colors.eyes.rgb is not None
    assert profile.colors.eyes.category == "blue"
    assert profile.colors.hair.status == "unknown"
    assert "hair_color" in profile.missing_features
    assert profile.makeup_color_recommendations.lipstick
    assert profile.makeup_color_recommendations.blush
    assert profile.makeup_color_recommendations.eyeshadow
    assert all(
        len(items) == 3
        for items in (
            profile.makeup_color_recommendations.lipstick,
            profile.makeup_color_recommendations.blush,
            profile.makeup_color_recommendations.eyeshadow,
        )
    )
    assert all(
        item.name_zh and item.reason_zh and item.relevant_features
        for items in (
            profile.makeup_color_recommendations.lipstick,
            profile.makeup_color_recommendations.blush,
            profile.makeup_color_recommendations.eyeshadow,
        )
        for item in items
    )
    assert profile.feature_availability["proportions.upper_face_fraction"].source == "rule_estimate"
    assert profile.feature_availability["true_upper_face_fraction"].status == "unavailable"
    face_shape_availability = profile.feature_availability["categories.face_shape"]
    assert face_shape_availability.status == "estimated"
    assert face_shape_availability.source == "rule_estimate"
    assert face_shape_availability.quality is not None
    assert profile.feature_availability["categories.chin_geometry"].status == "estimated"
    assert profile.feature_availability["categories.left_eye_opening"].quality == (
        profile.geometry.left_eye_aspect_ratio.confidence
    )
    assert profile.feature_availability["categories.left_eye_shape"].status == "unavailable"


def test_missing_iris_and_hair_are_unknown_not_forced(
    synthetic_face_rgb: np.ndarray,
    synthetic_landmarks: list[Landmark],
    quality,
) -> None:
    landmarks = list(synthetic_landmarks)
    center = landmarks[468]
    for index in range(469, 478):
        source = landmarks[index]
        landmarks[index] = Landmark(
            index=index,
            x=center.x,
            y=center.y,
            z=source.z,
            pixel_x=center.pixel_x,
            pixel_y=center.pixel_y,
        )
    profile = extract_profile(
        synthetic_face_rgb,
        quality,
        landmarks,
        "explicit unit-test fixture",
    )
    assert profile.colors.eyes.status == "unknown"
    assert profile.colors.hair.category == "unknown"
    assert "eye_color" in profile.missing_features
    assert "hair_color" in profile.missing_features


def test_rejects_excessive_head_roll(
    synthetic_face_rgb: np.ndarray,
    synthetic_landmarks: list[Landmark],
    quality,
) -> None:
    angle = np.deg2rad(22)
    rotation = np.array(
        [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
    )
    center = np.array([256, 256])
    rotated = []
    for point in synthetic_landmarks:
        xy = rotation @ (np.array([point.pixel_x, point.pixel_y]) - center) + center
        rotated.append(
            Landmark(
                index=point.index,
                x=float(xy[0] / 512),
                y=float(xy[1] / 512),
                z=point.z,
                pixel_x=float(xy[0]),
                pixel_y=float(xy[1]),
            )
        )
    with pytest.raises(AnalysisError) as error:
        extract_profile(synthetic_face_rgb, quality, rotated, "unit test")
    assert error.value.code == "head_rotation_too_large"


def test_rejects_incomplete_or_invalid_landmark_sets(
    synthetic_face_rgb: np.ndarray,
    synthetic_landmarks: list[Landmark],
    quality,
) -> None:
    with pytest.raises(AnalysisError, match="478"):
        extract_profile(synthetic_face_rgb, quality, synthetic_landmarks[:-1], "unit test")
    landmarks = list(synthetic_landmarks)
    landmarks[1] = landmarks[1].model_copy(update={"x": float("nan")})
    with pytest.raises(AnalysisError, match="invalid landmark"):
        extract_profile(synthetic_face_rgb, quality, landmarks, "unit test")


def test_low_quality_reduces_confidence_and_avoids_forced_categories(
    synthetic_face_rgb: np.ndarray,
    synthetic_landmarks: list[Landmark],
    quality,
) -> None:
    low_quality = quality.model_copy(update={"blur_score": 30})
    profile = extract_profile(
        synthetic_face_rgb,
        low_quality,
        synthetic_landmarks,
        "explicit unit-test fixture",
    )
    assert profile.categories.face_shape == "Unknown"
    assert profile.categories.left_eye_shape == "Unknown"
    assert profile.categories.left_eye_opening == "Uncertain"
    assert profile.geometry.face_length_width_ratio.confidence < 0.45


def test_color_and_eye_measurements_use_explicit_unknowns_for_dark_or_missing_regions(
    synthetic_face_rgb: np.ndarray,
    synthetic_landmarks: list[Landmark],
    quality,
) -> None:
    dark_image = np.zeros_like(synthetic_face_rgb)
    profile = extract_profile(
        dark_image,
        quality,
        synthetic_landmarks,
        "explicit unit-test fixture",
    )
    assert profile.colors.skin.status == "unknown"
    assert profile.colors.eyes.status == "unknown"
    assert profile.feature_availability["colors.skin"].status == "unavailable"
    assert profile.makeup_color_recommendations.lipstick
    assert "unavailable" in profile.makeup_color_recommendations.lipstick[0].reason.lower()


def test_v1_profile_migration_does_not_relabel_eye_opening_as_eye_shape(
    synthetic_face_rgb: np.ndarray,
    synthetic_landmarks: list[Landmark],
    quality,
) -> None:
    profile = extract_profile(
        synthetic_face_rgb,
        quality,
        synthetic_landmarks,
        "explicit unit-test fixture",
    )
    legacy = profile.model_dump(mode="json")
    legacy["schema_version"] = "1.0"
    legacy["categories"]["left_eye_shape"] = "Narrow eye opening"
    legacy["categories"]["right_eye_shape"] = "Average eye opening"
    for key in (
        "left_eye_opening",
        "right_eye_opening",
        "left_eyelid_type",
        "right_eyelid_type",
    ):
        legacy["categories"].pop(key)
    legacy["feature_availability"] = {}

    migrated = migrate_profile_data(legacy)

    assert migrated.schema_version == "2.0"
    assert migrated.categories.left_eye_shape == "Unknown"
    assert migrated.categories.left_eye_opening == "Narrow eye opening"
    assert migrated.categories.right_eye_opening == "Average eye opening"
    assert migrated.proportions.upper_face_fraction.source == "rule_estimate"
    assert migrated.feature_availability["categories.left_eye_shape"].status == "unavailable"
