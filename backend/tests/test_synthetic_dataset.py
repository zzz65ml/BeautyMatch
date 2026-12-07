from __future__ import annotations

from app.recommendations.config import load_matching_config
from app.recommendations.engine import rank_recommendations
from app.recommendations.profile_adapter import adapt_profile
from app.recommendations.synthetic_dataset import (
    CREATOR_COUNT,
    DATASET_VERSION,
    DEFAULT_SEED,
    TUTORIALS_PER_CREATOR,
    load_synthetic_dataset,
    recommendation_candidates,
)


def test_synthetic_dataset_has_reproducible_creator_and_tutorial_records() -> None:
    first = load_synthetic_dataset()
    second = load_synthetic_dataset()

    assert first == second
    assert first.version == DATASET_VERSION == "synthetic-catalog-v1"
    assert first.seed == DEFAULT_SEED
    assert len(first.creators) == CREATOR_COUNT == 20
    assert len(first.tutorials) == CREATOR_COUNT * TUTORIALS_PER_CREATOR == 100
    assert len({creator.creator_id for creator in first.creators}) == 20
    assert len({tutorial.tutorial_id for tutorial in first.tutorials}) == 100
    assert {
        style
        for tutorial in first.tutorials
        for style in tutorial.makeup_style_tags
    } == set(load_matching_config().styles.supported)
    assert all(
        creator.is_synthetic and creator.data_source == "synthetic"
        for creator in first.creators
    )
    assert all(
        tutorial.is_synthetic and tutorial.data_source == "synthetic"
        for tutorial in first.tutorials
    )
    assert all(
        tutorial.creator_id in {creator.creator_id for creator in first.creators}
        for tutorial in first.tutorials
    )
    assert all(creator.profile.schema_version == "2.0" for creator in first.creators)
    assert all(
        "not derived from real photographs" in creator.profile.warnings[0]
        for creator in first.creators
    )


def test_profiles_have_schema_consistent_values_and_explicit_missing_quality_cases() -> None:
    dataset = load_synthetic_dataset()
    missing_hair_profiles = [
        creator
        for creator in dataset.creators
        if creator.profile.feature_availability["colors.hair"].status == "unavailable"
    ]
    low_quality_skin_profiles = [
        creator
        for creator in dataset.creators
        if creator.profile.feature_availability["colors.skin"].quality == 0.2
    ]

    assert missing_hair_profiles
    assert low_quality_skin_profiles
    for creator in dataset.creators:
        profile = creator.profile
        assert profile.image_quality.format == "not_applicable_synthetic"
        assert profile.analysis_model == DATASET_VERSION
        assert profile.geometry.face_length_width_ratio.value is not None
        assert profile.feature_availability["geometry.face_length_width_ratio"].unit == "ratio"
        assert profile.colors.skin.lab is not None
        assert 0 <= profile.colors.skin.lab[0] <= 100
        assert all(-128 <= component <= 127 for component in profile.colors.skin.lab[1:])
        assert profile.colors.skin.hex is not None
        assert profile.colors.skin.reliability == "not_assessed"
        adapted = adapt_profile(profile)
        assert adapted.schema_version == "2.0"
        assert set(adapted.features) >= {
            "geometry.face_length_width_ratio",
            "colors.skin",
            "colors.eyes",
            "colors.hair",
        }


def test_candidates_are_linked_to_synthetic_creators_and_rankable() -> None:
    dataset = load_synthetic_dataset()
    candidates = recommendation_candidates(dataset)
    user_profile = adapt_profile(dataset.creators[0].profile)
    result = rank_recommendations(user_profile, candidates, "natural")

    assert len(candidates) == 100
    assert all(candidate.is_synthetic and candidate.data_source == "synthetic" for candidate in candidates)
    assert all(candidate.profile.schema_version == "2.0" for candidate in candidates)
    assert result.eligible_candidate_count >= len(result.recommendations)
    assert 1 <= len(result.recommendations) <= 5
    assert all(recommendation.is_synthetic for recommendation in result.recommendations)


def test_seed_changes_generated_records_without_changing_dataset_contract() -> None:
    first = load_synthetic_dataset(seed=DEFAULT_SEED)
    second = load_synthetic_dataset(seed=DEFAULT_SEED + 1)

    assert first.creators[0].profile != second.creators[0].profile
    assert len(second.creators) == 20
    assert len(second.tutorials) == 100
