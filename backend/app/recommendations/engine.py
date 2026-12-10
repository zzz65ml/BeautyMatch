from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

from app.recommendations.config import MatchingConfig, load_matching_config
from app.recommendations.profile_adapter import AdaptedProfile
from app.recommendations.scoring import (
    ExcludedFeature,
    FeatureMatch,
    FeatureGroupScore,
    FacialFeatureScore,
    score_facial_features,
)


@dataclass(frozen=True)
class RecommendationCandidate:
    creator_id: str
    tutorial_id: str
    creator_display_name: str
    tutorial_title: str
    makeup_style_tags: tuple[str, ...] | None
    profile: AdaptedProfile
    data_source: str
    is_synthetic: bool


@dataclass(frozen=True)
class RecommendationReason:
    code: str
    feature_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class CandidateExclusion:
    tutorial_id: str
    reason: str


@dataclass(frozen=True)
class Recommendation:
    creator_id: str
    tutorial_id: str
    creator_display_name: str
    tutorial_title: str
    makeup_style: str
    makeup_style_tags: tuple[str, ...]
    facial_feature_similarity: float
    makeup_style_similarity: float
    overall_matching_score: float
    feature_coverage: float
    quality_weighted_coverage: float
    comparable_feature_count: int
    comparable_group_count: int
    feature_matches: tuple[FeatureMatch, ...]
    feature_groups: tuple[FeatureGroupScore, ...]
    matched_features: tuple[str, ...]
    excluded_features: tuple[ExcludedFeature, ...]
    explanation: tuple[RecommendationReason, ...]
    reliability_warnings: tuple[str, ...]
    data_source: str
    is_synthetic: bool
    config_version: str


@dataclass(frozen=True)
class RecommendationBatch:
    selected_style: str
    config_version: str
    recommendations: tuple[Recommendation, ...]
    eligible_candidate_count: int
    excluded_candidates: tuple[CandidateExclusion, ...]


def makeup_style_similarity(
    selected_style: str,
    tutorial_style_tags: Sequence[str] | None,
    config: MatchingConfig | None = None,
) -> float | None:
    config = config or load_matching_config()
    if selected_style not in config.styles.supported:
        raise ValueError(f"Unsupported makeup style: {selected_style}.")
    if tutorial_style_tags is None or not tutorial_style_tags:
        return None
    supported = set(config.styles.supported)
    if any(tag not in supported for tag in tutorial_style_tags):
        raise ValueError("Tutorial contains an unsupported makeup style tag.")
    return max(config.styles.compatibility[selected_style][tag] for tag in tutorial_style_tags)


def rank_recommendations(
    user_profile: AdaptedProfile,
    candidates: Sequence[RecommendationCandidate],
    selected_style: str,
    config: MatchingConfig | None = None,
    candidate_mode: Literal["synthetic", "creator_submitted"] = "synthetic",
) -> RecommendationBatch:
    config = config or load_matching_config()
    if selected_style not in config.styles.supported:
        raise ValueError(f"Unsupported makeup style: {selected_style}.")
    if candidate_mode not in {"synthetic", "creator_submitted"}:
        raise ValueError(f"Unsupported candidate mode: {candidate_mode}.")

    ranked: list[Recommendation] = []
    excluded: list[CandidateExclusion] = []
    for candidate in candidates:
        if candidate_mode == "synthetic":
            valid_source = candidate.is_synthetic and candidate.data_source == "synthetic"
        elif candidate_mode == "creator_submitted":
            valid_source = (
                not candidate.is_synthetic
                and candidate.data_source == "creator_submitted"
            )
        else:
            raise ValueError(f"Unsupported candidate mode: {candidate_mode}.")
        if not valid_source:
            if candidate_mode == "synthetic":
                raise ValueError(
                    "This prototype accepts only explicitly synthetic candidates."
                )
            raise ValueError(
                "Creator-submitted mode accepts only creator-submitted candidates."
            )
        style_score = makeup_style_similarity(
            selected_style,
            candidate.makeup_style_tags,
            config,
        )
        if style_score is None:
            excluded.append(
                CandidateExclusion(candidate.tutorial_id, "missing_tutorial_style_tags")
            )
            continue
        facial_score = score_facial_features(
            user_profile,
            candidate.profile,
            config,
        )
        if not facial_score.eligible or facial_score.similarity is None:
            excluded.append(
                CandidateExclusion(
                    candidate.tutorial_id,
                    "insufficient_facial_feature_coverage_or_quality",
                )
            )
            continue
        overall = (
            config.overall_weights.facial_feature_similarity * facial_score.similarity
            + config.overall_weights.makeup_style_similarity * style_score
        )
        ranked.append(
            Recommendation(
                creator_id=candidate.creator_id,
                tutorial_id=candidate.tutorial_id,
                creator_display_name=candidate.creator_display_name,
                tutorial_title=candidate.tutorial_title,
                makeup_style=selected_style,
                makeup_style_tags=candidate.makeup_style_tags or (),
                facial_feature_similarity=facial_score.similarity,
                makeup_style_similarity=style_score,
                overall_matching_score=overall,
                feature_coverage=facial_score.feature_coverage,
                quality_weighted_coverage=facial_score.quality_weighted_coverage,
                comparable_feature_count=facial_score.comparable_feature_count,
                comparable_group_count=facial_score.comparable_group_count,
                feature_matches=facial_score.matched_features,
                feature_groups=facial_score.groups,
                matched_features=tuple(
                    match.identifier for match in facial_score.matched_features
                ),
                excluded_features=facial_score.excluded_features,
                explanation=_explanations(facial_score, style_score, config),
                reliability_warnings=_recommendation_warnings(
                    facial_score,
                    style_score,
                ),
                data_source=candidate.data_source,
                is_synthetic=candidate.is_synthetic,
                config_version=config.config_version,
            )
        )

    ranked.sort(
        key=lambda recommendation: (
            -recommendation.overall_matching_score,
            -recommendation.quality_weighted_coverage,
            -recommendation.feature_coverage,
            recommendation.creator_id,
            recommendation.tutorial_id,
        )
    )
    return RecommendationBatch(
        selected_style=selected_style,
        config_version=config.config_version,
        recommendations=tuple(
            ranked[: config.eligibility.maximum_recommendations]
        ),
        eligible_candidate_count=len(ranked),
        excluded_candidates=tuple(excluded),
    )


def _explanations(
    facial_score: FacialFeatureScore,
    style_score: float,
    config: MatchingConfig,
) -> tuple[RecommendationReason, ...]:
    threshold = config.explanations.matched_feature_similarity_threshold
    reasons: list[RecommendationReason] = []
    group_reason_codes = {
        "face_geometry": "similar_face_proportions",
        "eye_geometry": "compatible_eye_geometry",
        "facial_proportions": "similar_facial_proportions",
        "skin_color": "similar_skin_color_sample",
        "lip_features": "similar_lip_geometry",
        "nose_features": "similar_nose_proportions",
        "iris_color": "similar_iris_color_sample",
        "hair_color": "similar_hair_color_estimate",
    }
    for group in facial_score.groups:
        matches = tuple(
            match.identifier
            for match in group.matches
            if match.similarity >= threshold
        )
        if matches and group.group_id in group_reason_codes:
            reasons.append(
                RecommendationReason(
                    code=group_reason_codes[group.group_id],
                    feature_ids=matches,
                )
            )
    if any(
        item.identifier == "colors.hair" for item in facial_score.excluded_features
    ):
        reasons.append(
            RecommendationReason(
                code="hair_color_excluded_unavailable",
                feature_ids=("colors.hair",),
            )
        )
    reasons.append(
        RecommendationReason(
            code=(
                "selected_makeup_style_exact"
                if style_score == 1
                else "selected_makeup_style_compatible"
                if style_score > 0
                else "selected_makeup_style_incompatible"
            )
        )
    )
    return tuple(reasons)


def _recommendation_warnings(
    facial_score: FacialFeatureScore,
    style_score: float,
) -> tuple[str, ...]:
    warnings = list(facial_score.reliability_warnings)
    if any(
        match.identifier.startswith("colors.")
        for match in facial_score.matched_features
    ):
        warnings.append("photo_color_estimates_are_lighting_sensitive")
    if style_score == 0:
        warnings.append("tutorial_style_is_incompatible_with_selection")
    return tuple(dict.fromkeys(warnings))
