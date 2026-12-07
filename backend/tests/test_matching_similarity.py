from __future__ import annotations

import pytest

from app.recommendations.config import load_matching_config
from app.recommendations.similarity import (
    categorical_similarity,
    cielab_delta_e,
    color_similarity,
    numeric_similarity,
)


def test_numeric_similarity_handles_identical_and_tolerance_boundary() -> None:
    assert numeric_similarity(0.42, 0.42, tolerance=0.1, valid_range=(0, 1)) == 1
    assert numeric_similarity(0.4, 0.5, tolerance=0.1, valid_range=(0, 1)) == pytest.approx(0)
    assert numeric_similarity(0.4, 0.45, tolerance=0.1, valid_range=(0, 1)) == pytest.approx(0.5)
    assert numeric_similarity(0.4, 0.8, tolerance=0.1, valid_range=(0, 1)) == 0


@pytest.mark.parametrize(
    ("left", "right", "tolerance", "valid_range"),
    [
        (float("nan"), 0.5, 0.1, (0, 1)),
        (0.5, float("inf"), 0.1, (0, 1)),
        (-0.1, 0.5, 0.1, (0, 1)),
        (0.5, 0.6, 0.0, (0, 1)),
    ],
)
def test_numeric_similarity_rejects_invalid_values(
    left: float,
    right: float,
    tolerance: float,
    valid_range: tuple[float, float],
) -> None:
    with pytest.raises(ValueError):
        numeric_similarity(left, right, tolerance=tolerance, valid_range=valid_range)


def test_angle_similarity_uses_180_degree_periodicity() -> None:
    score = numeric_similarity(
        -89,
        89,
        tolerance=10,
        valid_range=(-90, 90),
        circular_period=180,
    )
    assert score == pytest.approx(0.8)
    assert numeric_similarity(
        -90,
        90,
        tolerance=8,
        valid_range=(-90, 90),
        circular_period=180,
    ) == 1


def test_cielab_delta_e_and_color_similarity() -> None:
    left = (50.0, 0.0, 0.0)
    right = (53.0, 4.0, 0.0)
    assert cielab_delta_e(left, right) == pytest.approx(5.0)
    assert color_similarity(left, right, tolerance=20) == pytest.approx(0.75)
    assert color_similarity(left, right, tolerance=5) == pytest.approx(0.0)


@pytest.mark.parametrize(
    "value",
    [
        (50.0, 1.0),
        (float("nan"), 0.0, 0.0),
        (-1.0, 0.0, 0.0),
        (50.0, 0.0, 128.0),
    ],
)
def test_cielab_rejects_invalid_vectors(value: tuple[float, ...]) -> None:
    with pytest.raises(ValueError):
        cielab_delta_e(value, (50.0, 0.0, 0.0))


def test_categorical_compatibility_is_explicit_and_unknown_is_excluded() -> None:
    matrices = load_matching_config().category_compatibility
    assert categorical_similarity(
        "Oval",
        "Round",
        compatibility_key="face_shape",
        matrices=matrices,
    ) == pytest.approx(0.55)
    assert categorical_similarity(
        "Oval",
        "Unknown",
        compatibility_key="face_shape",
        matrices=matrices,
    ) is None
    assert categorical_similarity(
        "Double eyelid",
        "Inner double eyelid",
        compatibility_key="eyelid_type",
        matrices=matrices,
    ) == pytest.approx(0.75)


def test_categorical_similarity_rejects_unconfigured_values() -> None:
    with pytest.raises(ValueError, match="Unsupported category pair"):
        categorical_similarity(
            "Oval",
            "Unlisted",
            compatibility_key="face_shape",
            matrices=load_matching_config().category_compatibility,
        )
