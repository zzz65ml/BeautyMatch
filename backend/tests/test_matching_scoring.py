from __future__ import annotations

import pytest

from app.recommendations.config import load_matching_config
from app.recommendations.profile_adapter import AdaptedFeature, AdaptedProfile
from app.recommendations.scoring import score_facial_features


def make_profile() -> AdaptedProfile:
    config = load_matching_config()
    features = {
        identifier: AdaptedFeature(
            identifier=identifier,
            kind=rule.kind,
            value=None,
            category_value=None,
            status="unavailable",
            source="missing",
            quality=None,
            unit=None,
            missing_reason="fixture_missing",
            user_corrected=False,
        )
        for identifier, rule in config.feature_rules().items()
    }
    return AdaptedProfile(schema_version="2.0", features=features)


def set_feature(
    profile: AdaptedProfile,
    identifier: str,
    value: float | str | tuple[float, ...],
    *,
    quality: float | None = 0.9,
    source: str = "automatic",
    status: str = "available",
) -> None:
    prior = profile.features[identifier]
    profile.features[identifier] = AdaptedFeature(
        identifier=identifier,
        kind=prior.kind,
        value=value,
        category_value=value if prior.kind == "color" and isinstance(value, str) else None,
        status=status,
        source=source,
        quality=quality,
        unit=prior.unit,
        missing_reason=None,
        user_corrected=source == "manual",
    )


def unset_feature(profile: AdaptedProfile, identifier: str) -> None:
    prior = profile.features[identifier]
    profile.features[identifier] = AdaptedFeature(
        identifier=identifier,
        kind=prior.kind,
        value=None,
        category_value=None,
        status="unavailable",
        source="missing",
        quality=None,
        unit=prior.unit,
        missing_reason="fixture_missing",
        user_corrected=False,
    )


def fill_comparable_features(profile: AdaptedProfile, value_shift: float = 0) -> None:
    set_feature(profile, "geometry.face_length_width_ratio", 1.3 + value_shift)
    set_feature(profile, "geometry.jaw_width_ratio", 0.7 + value_shift)
    set_feature(profile, "geometry.cheekbone_width_ratio", 0.8 + value_shift)
    set_feature(profile, "geometry.chin_width_ratio", 0.2 + value_shift)
    set_feature(profile, "geometry.left_eye_aspect_ratio", 0.25 + value_shift)
    set_feature(profile, "geometry.right_eye_aspect_ratio", 0.26 + value_shift)
    set_feature(profile, "geometry.eye_width_face_ratio", 0.3 + value_shift)
    set_feature(profile, "geometry.eye_spacing_ratio", 0.9 + value_shift)
    set_feature(profile, "geometry.eye_corner_angle_degrees", 2 + value_shift)
    set_feature(profile, "categories.left_eyelid_type", "Double eyelid", quality=None, source="manual")
    set_feature(profile, "categories.right_eyelid_type", "Hooded", quality=None, source="manual")
    set_feature(profile, "proportions.left_eye_center_x", 0.32 + value_shift)
    set_feature(profile, "proportions.right_eye_center_x", 0.68 + value_shift)
    set_feature(profile, "proportions.nose_tip_y", 0.58 + value_shift)
    set_feature(profile, "proportions.mouth_center_y", 0.72 + value_shift)
    set_feature(profile, "colors.skin", (50 + value_shift, 12, 18))
    set_feature(profile, "geometry.lip_width_ratio", 0.4 + value_shift)
    set_feature(profile, "geometry.upper_lip_thickness", 0.08 + value_shift)
    set_feature(profile, "geometry.lower_lip_thickness", 0.1 + value_shift)
    set_feature(profile, "geometry.nose_width_ratio", 0.2 + value_shift)
    set_feature(profile, "geometry.nose_length_ratio", 0.3 + value_shift)
    set_feature(profile, "colors.eyes", (25 + value_shift, 4, 12))
    set_feature(profile, "colors.hair", (35 + value_shift, 8, 12))


def test_identical_profiles_score_one_with_complete_feature_coverage() -> None:
    user = make_profile()
    candidate = make_profile()
    fill_comparable_features(user)
    fill_comparable_features(candidate)

    result = score_facial_features(user, candidate)

    assert result.similarity == 1
    assert result.feature_coverage == 1
    assert result.quality_weighted_coverage == pytest.approx(0.88185)
    assert result.eligible
    assert result.comparable_feature_count == 23


def test_numeric_distance_and_color_delta_reduce_similarity() -> None:
    user = make_profile()
    candidate = make_profile()
    fill_comparable_features(user)
    fill_comparable_features(candidate, value_shift=0.06)

    result = score_facial_features(user, candidate)

    assert result.similarity is not None
    assert result.similarity < 1
    assert next(
        match
        for match in result.matched_features
        if match.identifier == "geometry.face_length_width_ratio"
    ).similarity == pytest.approx(1 - 0.06 / 0.18)


def test_missing_features_reduce_group_coverage_instead_of_scoring_zero() -> None:
    user = make_profile()
    candidate = make_profile()
    for profile in (user, candidate):
        fill_comparable_features(profile)
        unset_feature(profile, "geometry.cheekbone_width_ratio")
        unset_feature(profile, "geometry.chin_width_ratio")

    result = score_facial_features(user, candidate)
    face_group = next(group for group in result.groups if group.group_id == "face_geometry")

    assert result.similarity == 1
    assert face_group.feature_coverage == 0.6
    assert result.feature_coverage == pytest.approx(0.9)
    assert result.eligible
    assert any(item.identifier == "geometry.cheekbone_width_ratio" for item in result.excluded_features)


def test_estimated_values_receive_conservative_quality_multiplier() -> None:
    user = make_profile()
    candidate = make_profile()
    for profile in (user, candidate):
        set_feature(
            profile,
            "geometry.face_length_width_ratio",
            1.3,
            quality=0.8,
            source="rule_estimate",
            status="estimated",
        )

    result = score_facial_features(user, candidate)
    match = result.matched_features[0]

    assert match.effective_quality == 0.8 * 0.75
    assert match.user_source == "rule_estimate"
    assert "rule_estimated_features_participated" in result.reliability_warnings


def test_expression_sensitive_eye_opening_receives_quality_penalty() -> None:
    user = make_profile()
    candidate = make_profile()
    for profile in (user, candidate):
        set_feature(profile, "geometry.left_eye_aspect_ratio", 0.25, quality=0.9)

    result = score_facial_features(user, candidate)
    match = next(
        feature
        for feature in result.matched_features
        if feature.identifier == "geometry.left_eye_aspect_ratio"
    )

    assert match.effective_quality == 0.9 * 0.6


def test_low_quality_values_are_excluded_and_quality_coverage_decreases() -> None:
    user = make_profile()
    candidate = make_profile()
    fill_comparable_features(user)
    fill_comparable_features(candidate)
    set_feature(candidate, "geometry.jaw_width_ratio", 0.7, quality=0.2)

    result = score_facial_features(user, candidate)

    assert result.quality_weighted_coverage < 0.9
    assert any(
        item.identifier == "geometry.jaw_width_ratio"
        and item.reason == "quality_below_automatic_threshold"
        for item in result.excluded_features
    )


def test_pair_quality_uses_the_lower_of_user_and_candidate_quality() -> None:
    user = make_profile()
    candidate = make_profile()
    set_feature(user, "geometry.face_length_width_ratio", 1.3, quality=0.9)
    set_feature(candidate, "geometry.face_length_width_ratio", 1.3, quality=0.6)

    result = score_facial_features(user, candidate)

    assert result.matched_features[0].effective_quality == 0.6


def test_hair_category_fallback_is_explicit_when_lab_is_missing() -> None:
    user = make_profile()
    candidate = make_profile()
    set_feature(user, "colors.hair", "Brown", quality=0.8)
    set_feature(candidate, "colors.hair", "Dark brown", quality=0.7)

    result = score_facial_features(user, candidate)
    hair_match = next(
        match for match in result.matched_features if match.identifier == "colors.hair"
    )

    assert hair_match.comparison == "categorical_color_fallback"
    assert hair_match.similarity == 0.65
    assert hair_match.effective_quality == 0.7


def test_manual_categories_use_configured_quality_and_category_fallback() -> None:
    user = make_profile()
    candidate = make_profile()
    for profile in (user, candidate):
        set_feature(
            profile,
            "categories.face_shape",
            "Oval",
            quality=None,
            source="manual",
        )
        set_feature(
            profile,
            "categories.chin_geometry",
            "Rounded/average chin",
            quality=None,
            source="manual",
        )

    result = score_facial_features(user, candidate)
    face_group = next(group for group in result.groups if group.group_id == "face_geometry")

    assert face_group.similarity == 1
    assert face_group.feature_coverage == 1
    assert all(match.effective_quality == 0.8 for match in face_group.matches)


def test_categories_do_not_duplicate_comparable_continuous_geometry() -> None:
    user = make_profile()
    candidate = make_profile()
    for profile in (user, candidate):
        set_feature(profile, "geometry.face_length_width_ratio", 1.3)
        set_feature(profile, "categories.face_shape", "Oval", quality=0.9, source="rule_estimate", status="estimated")

    result = score_facial_features(user, candidate)
    face_group = next(group for group in result.groups if group.group_id == "face_geometry")

    assert [match.identifier for match in face_group.matches] == [
        "geometry.face_length_width_ratio"
    ]


def test_low_coverage_and_no_valid_features_are_not_eligible() -> None:
    user = make_profile()
    candidate = make_profile()
    set_feature(user, "geometry.face_length_width_ratio", 1.3)
    set_feature(candidate, "geometry.face_length_width_ratio", 1.3)
    partial = score_facial_features(user, candidate)

    assert partial.similarity == 1
    assert partial.feature_coverage < 0.6
    assert not partial.eligible

    empty = score_facial_features(make_profile(), make_profile())
    assert empty.similarity is None
    assert empty.feature_coverage == 0
    assert empty.quality_weighted_coverage == 0
    assert not empty.eligible
    assert "no_comparable_facial_features" in empty.reliability_warnings
