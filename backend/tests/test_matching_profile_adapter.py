from __future__ import annotations

from app.analysis.features import extract_profile, refresh_profile_derived_data
from app.recommendations.profile_adapter import ProfileAdapterError, adapt_profile


def make_profile(
    synthetic_landmarks,
    synthetic_face_rgb,
    quality,
) -> dict[str, object]:
    profile = extract_profile(
        synthetic_face_rgb,
        quality,
        synthetic_landmarks,
        "local-test",
    )
    profile.categories.left_eyelid_type = "Double eyelid"
    profile.user_corrected_features["left_eyelid_type"] = "Double eyelid"
    refresh_profile_derived_data(profile)
    return profile.model_dump(mode="json")


def test_adapter_reads_schema_2_measurements_provenance_quality_and_corrections(
    synthetic_landmarks,
    synthetic_face_rgb,
    quality,
) -> None:
    raw = make_profile(synthetic_landmarks, synthetic_face_rgb, quality)
    adapted = adapt_profile(raw)

    face_ratio = adapted.features["geometry.face_length_width_ratio"]
    assert face_ratio.value == raw["geometry"]["face_length_width_ratio"]["value"]
    assert face_ratio.status == "available"
    assert face_ratio.source == "automatic"
    assert face_ratio.quality is not None
    assert face_ratio.quality <= 1
    assert face_ratio.unit == "ratio"

    eyelid = adapted.features["categories.left_eyelid_type"]
    assert eyelid.value == "Double eyelid"
    assert eyelid.source == "manual"
    assert eyelid.user_corrected

    skin = adapted.features["colors.skin"]
    assert skin.value == tuple(raw["colors"]["skin"]["lab"])
    assert skin.kind == "color"
    assert skin.quality is not None


def test_adapter_excludes_unavailable_unknown_and_missing_availability(
    synthetic_landmarks,
    synthetic_face_rgb,
    quality,
) -> None:
    raw = make_profile(synthetic_landmarks, synthetic_face_rgb, quality)
    raw["feature_availability"].pop("geometry.nose_width_ratio")
    raw["categories"]["left_eye_opening"] = "Uncertain"
    raw["feature_availability"]["categories.left_eye_opening"] = {
        "status": "unavailable",
        "source": "missing",
        "normalization": "opening category",
        "missing_value_handling": "exclude",
    }

    adapted = adapt_profile(raw)

    assert not adapted.features["geometry.nose_width_ratio"].is_available
    assert adapted.features["geometry.nose_width_ratio"].missing_reason
    assert not adapted.features["categories.left_eye_opening"].is_available


def test_adapter_excludes_inconsistent_status_and_provenance(
    synthetic_landmarks,
    synthetic_face_rgb,
    quality,
) -> None:
    raw = make_profile(synthetic_landmarks, synthetic_face_rgb, quality)
    raw["feature_availability"]["geometry.jaw_width_ratio"]["status"] = "estimated"

    adapted = adapt_profile(raw)
    jaw = adapted.features["geometry.jaw_width_ratio"]

    assert not jaw.is_available
    assert jaw.missing_reason == "availability_status_source_mismatch"


def test_adapter_rejects_wrong_schema_and_invalid_category(
    synthetic_landmarks,
    synthetic_face_rgb,
    quality,
) -> None:
    raw = make_profile(synthetic_landmarks, synthetic_face_rgb, quality)
    raw["schema_version"] = "1.0"
    try:
        adapt_profile(raw)
    except ProfileAdapterError as error:
        assert "Unsupported facial profile schema version" in str(error)
    else:
        raise AssertionError("A schema other than 2.0 must be rejected.")

    raw = make_profile(synthetic_landmarks, synthetic_face_rgb, quality)
    raw["categories"]["left_eyelid_type"] = "Unverified type"
    try:
        adapt_profile(raw)
    except ProfileAdapterError as error:
        assert "unsupported category" in str(error)
    else:
        raise AssertionError("Unsupported profile category should be rejected.")


def test_adapter_excludes_non_finite_and_out_of_range_geometry(
    synthetic_landmarks,
    synthetic_face_rgb,
    quality,
) -> None:
    raw = make_profile(synthetic_landmarks, synthetic_face_rgb, quality)
    raw["geometry"]["jaw_width_ratio"]["value"] = float("nan")
    raw["geometry"]["face_length_width_ratio"]["value"] = 4.0

    adapted = adapt_profile(raw)

    assert not adapted.features["geometry.jaw_width_ratio"].is_available
    assert not adapted.features["geometry.face_length_width_ratio"].is_available
