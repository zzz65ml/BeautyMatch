from __future__ import annotations

import math
from collections.abc import Mapping, Sequence


_UNMATCHABLE_CATEGORIES = {"unknown", "uncertain", "unconfirmed"}


def numeric_similarity(
    left: float,
    right: float,
    *,
    tolerance: float,
    valid_range: tuple[float, float],
    circular_period: float | None = None,
) -> float:
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        for value in (left, right)
    ) or not math.isfinite(left) or not math.isfinite(right):
        raise ValueError("Numeric feature values must be finite.")
    if (
        isinstance(tolerance, bool)
        or not isinstance(tolerance, (int, float))
        or tolerance <= 0
        or not math.isfinite(tolerance)
    ):
        raise ValueError("Numeric similarity tolerance must be positive and finite.")
    if (
        len(valid_range) != 2
        or not all(math.isfinite(value) for value in valid_range)
        or valid_range[0] >= valid_range[1]
    ):
        raise ValueError("Numeric feature range is invalid.")
    if not all(valid_range[0] <= value <= valid_range[1] for value in (left, right)):
        raise ValueError("Numeric feature value is outside its configured range.")
    if circular_period is not None:
        if circular_period <= 0 or not math.isfinite(circular_period):
            raise ValueError("Circular period must be positive and finite.")
        distance = abs(
            (left - right + circular_period / 2) % circular_period
            - circular_period / 2
        )
    else:
        distance = abs(left - right)
    return max(0.0, min(1.0, 1.0 - distance / tolerance))


def cielab_delta_e(left: Sequence[float], right: Sequence[float]) -> float:
    left_values = _validated_lab(left)
    right_values = _validated_lab(right)
    return math.sqrt(
        sum((a - b) ** 2 for a, b in zip(left_values, right_values, strict=True))
    )


def color_similarity(
    left_lab: Sequence[float],
    right_lab: Sequence[float],
    *,
    tolerance: float,
) -> float:
    if tolerance <= 0 or not math.isfinite(tolerance):
        raise ValueError("CIELAB Delta E tolerance must be positive and finite.")
    return max(0.0, min(1.0, 1.0 - cielab_delta_e(left_lab, right_lab) / tolerance))


def categorical_similarity(
    left: str,
    right: str,
    *,
    compatibility_key: str,
    matrices: Mapping[str, Mapping[str, Mapping[str, float]]],
) -> float | None:
    if left.casefold() in _UNMATCHABLE_CATEGORIES or right.casefold() in _UNMATCHABLE_CATEGORIES:
        return None
    matrix = matrices.get(compatibility_key)
    if matrix is None:
        raise ValueError(f"No compatibility matrix configured for {compatibility_key}.")
    if left not in matrix or right not in matrix[left]:
        raise ValueError(
            f"Unsupported category pair for {compatibility_key}: {left!r}, {right!r}."
        )
    score = matrix[left][right]
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError("Categorical compatibility score must be finite and in [0, 1].")
    return score


def _validated_lab(value: Sequence[float]) -> tuple[float, float, float]:
    try:
        if any(isinstance(component, bool) for component in value):
            raise ValueError
        components = tuple(float(component) for component in value)
    except (TypeError, ValueError) as exc:
        raise ValueError("CIELAB values must contain three finite components.") from exc
    if len(components) != 3 or any(
        not math.isfinite(component) for component in components
    ):
        raise ValueError("CIELAB values must contain three finite components.")
    if not 0 <= components[0] <= 100 or any(
        not -128 <= component <= 127 for component in components[1:]
    ):
        raise ValueError("CIELAB values are outside the configured channel ranges.")
    return components
