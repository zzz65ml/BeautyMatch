from __future__ import annotations

import pytest

from app.recommendations.engine import (
    RecommendationCandidate,
    makeup_style_similarity,
    rank_recommendations,
)
from app.recommendations.profile_adapter import AdaptedProfile
from test_matching_scoring import fill_comparable_features, make_profile, set_feature


def candidate(
    tutorial_id: str,
    profile: AdaptedProfile,
    styles: tuple[str, ...] | None = ("natural",),
) -> RecommendationCandidate:
    return RecommendationCandidate(
        creator_id=f"synthetic-{tutorial_id}",
        tutorial_id=tutorial_id,
        creator_display_name=f"Synthetic Creator {tutorial_id}",
        tutorial_title=f"Synthetic Tutorial {tutorial_id}",
        makeup_style_tags=styles,
        profile=profile,
        data_source="synthetic",
        is_synthetic=True,
    )


def test_style_matching_handles_exact_multiple_compatible_incompatible_and_missing() -> None:
    assert makeup_style_similarity("natural", ("natural",)) == 1
    assert makeup_style_similarity("natural", ("party",)) == 0
    assert makeup_style_similarity("natural", ("party", "neutral")) == 0.7
    assert makeup_style_similarity("cute", ("neutral",)) == 0.4
    assert makeup_style_similarity("natural", None) is None
    assert makeup_style_similarity("natural", ()) is None


def test_style_matching_rejects_unsupported_styles() -> None:
    with pytest.raises(ValueError, match="Unsupported makeup style"):
        makeup_style_similarity("glam", ("natural",))
    with pytest.raises(ValueError, match="unsupported makeup style tag"):
        makeup_style_similarity("natural", ("natural", "glam"))


def test_engine_rejects_non_synthetic_candidates() -> None:
    user = make_profile()
    profile = make_profile()
    fill_comparable_features(user)
    fill_comparable_features(profile)
    real_candidate = RecommendationCandidate(
        creator_id="creator-1",
        tutorial_id="tutorial-1",
        creator_display_name="Unverified Creator",
        tutorial_title="Tutorial",
        makeup_style_tags=("natural",),
        profile=profile,
        data_source="external",
        is_synthetic=False,
    )

    with pytest.raises(ValueError, match="only explicitly synthetic"):
        rank_recommendations(user, [real_candidate], "natural")


def test_overall_score_uses_required_seventy_thirty_formula() -> None:
    user = make_profile()
    candidate_profile = make_profile()
    fill_comparable_features(user)
    fill_comparable_features(candidate_profile)

    result = rank_recommendations(
        user,
        [candidate("same", candidate_profile, ("natural",))],
        "natural",
    )
    recommendation = result.recommendations[0]

    assert recommendation.facial_feature_similarity == 1
    assert recommendation.makeup_style_similarity == 1
    assert recommendation.overall_matching_score == 0.7 * 1 + 0.3 * 1
    assert recommendation.is_synthetic
    assert recommendation.data_source == "synthetic"
    assert recommendation.config_version == "matching-experimental-v1"


def test_creator_submitted_mode_accepts_only_explicitly_sourced_candidates() -> None:
    user = make_profile()
    candidate_profile = make_profile()
    fill_comparable_features(user)
    fill_comparable_features(candidate_profile)
    creator_candidate = RecommendationCandidate(
        creator_id="creator-submitted-1",
        tutorial_id="creator-tutorial-1",
        creator_display_name="Authorized Creator",
        tutorial_title="Creator-submitted tutorial",
        makeup_style_tags=("natural",),
        profile=candidate_profile,
        data_source="creator_submitted",
        is_synthetic=False,
    )

    result = rank_recommendations(
        user,
        [creator_candidate],
        "natural",
        candidate_mode="creator_submitted",
    )

    assert len(result.recommendations) == 1
    assert result.recommendations[0].overall_matching_score == 1
    assert result.recommendations[0].data_source == "creator_submitted"
    assert not result.recommendations[0].is_synthetic
    with pytest.raises(ValueError, match="only creator-submitted candidates"):
        rank_recommendations(
            user,
            [candidate("synthetic", candidate_profile)],
            "natural",
            candidate_mode="creator_submitted",
        )


def test_multiple_style_tags_choose_best_explicit_compatibility() -> None:
    user = make_profile()
    profile = make_profile()
    fill_comparable_features(user)
    fill_comparable_features(profile)

    result = rank_recommendations(
        user,
        [candidate("multi", profile, ("party", "neutral"))],
        "natural",
    )

    assert result.recommendations[0].makeup_style_similarity == 0.7
    assert result.recommendations[0].overall_matching_score == pytest.approx(0.91)


def test_missing_style_is_excluded_and_incompatible_style_scores_zero() -> None:
    user = make_profile()
    available = make_profile()
    missing = make_profile()
    fill_comparable_features(user)
    fill_comparable_features(available)
    fill_comparable_features(missing)

    result = rank_recommendations(
        user,
        [candidate("no-style", missing, None), candidate("party", available, ("party",))],
        "natural",
    )

    assert len(result.recommendations) == 1
    assert result.recommendations[0].makeup_style_similarity == 0
    assert result.recommendations[0].overall_matching_score == pytest.approx(0.7)
    assert result.recommendations[0].reliability_warnings[-1] == (
        "tutorial_style_is_incompatible_with_selection"
    )
    assert result.excluded_candidates[0].reason == "missing_tutorial_style_tags"


def test_ranking_ties_are_stable_and_top_five_is_enforced() -> None:
    user = make_profile()
    fill_comparable_features(user)
    candidates = []
    for identifier in ("id-09", "id-03", "id-07", "id-01", "id-05", "id-02"):
        profile = make_profile()
        fill_comparable_features(profile)
        candidates.append(candidate(identifier, profile))

    first = rank_recommendations(user, candidates, "natural")
    second = rank_recommendations(user, list(reversed(candidates)), "natural")

    assert len(first.recommendations) == 5
    assert first.eligible_candidate_count == 6
    assert [item.tutorial_id for item in first.recommendations] == [
        item.tutorial_id for item in second.recommendations
    ]
    assert [item.tutorial_id for item in first.recommendations] == [
        "id-01",
        "id-02",
        "id-03",
        "id-05",
        "id-07",
    ]


def test_explanations_reference_only_features_that_participated() -> None:
    user = make_profile()
    profile = make_profile()
    fill_comparable_features(user)
    fill_comparable_features(profile)
    set_feature(profile, "geometry.lip_width_ratio", 0.7)

    result = rank_recommendations(user, [candidate("explain", profile)], "natural")
    recommendation = result.recommendations[0]
    reason_ids = {
        feature_id
        for reason in recommendation.explanation
        for feature_id in reason.feature_ids
    }

    assert set(recommendation.matched_features) == {
        match.identifier for match in recommendation.feature_matches
    }
    assert reason_ids <= set(recommendation.matched_features)
    assert any(reason.code == "selected_makeup_style_exact" for reason in recommendation.explanation)
    assert any(
        warning == "photo_color_estimates_are_lighting_sensitive"
        for warning in recommendation.reliability_warnings
    )
