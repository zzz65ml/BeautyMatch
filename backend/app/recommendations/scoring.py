from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

from app.recommendations.config import FeatureGroup, FeatureRule, MatchingConfig, load_matching_config
from app.recommendations.profile_adapter import AdaptedFeature, AdaptedProfile
from app.recommendations.similarity import (
    categorical_similarity,
    color_similarity,
    numeric_similarity,
)

FeatureValue: TypeAlias = float | str | tuple[float, ...] | None


@dataclass(frozen=True)
class FeatureMatch:
    identifier: str
    similarity: float
    configured_weight: float
    group_weight: float
    effective_quality: float
    user_source: str
    candidate_source: str
    comparison: str

    @property
    def effective_weight(self) -> float:
        return self.configured_weight * self.group_weight * self.effective_quality


@dataclass(frozen=True)
class ExcludedFeature:
    identifier: str
    reason: str


@dataclass(frozen=True)
class FeatureGroupScore:
    group_id: str
    group_weight: float
    similarity: float | None
    feature_coverage: float
    quality_weighted_coverage: float
    matches: tuple[FeatureMatch, ...]
    excluded: tuple[ExcludedFeature, ...]


@dataclass(frozen=True)
class FacialFeatureScore:
    similarity: float | None
    feature_coverage: float
    quality_weighted_coverage: float
    comparable_feature_count: int
    comparable_group_count: int
    eligible: bool
    groups: tuple[FeatureGroupScore, ...]
    matched_features: tuple[FeatureMatch, ...]
    excluded_features: tuple[ExcludedFeature, ...]
    reliability_warnings: tuple[str, ...]


@dataclass(frozen=True)
class _FeatureEvaluation:
    match: FeatureMatch | None
    excluded: ExcludedFeature | None
    is_numeric: bool = False


def score_facial_features(
    user: AdaptedProfile,
    candidate: AdaptedProfile,
    config: MatchingConfig | None = None,
) -> FacialFeatureScore:
    config = config or load_matching_config()
    group_scores: list[FeatureGroupScore] = []
    all_matches: list[FeatureMatch] = []
    all_excluded: list[ExcludedFeature] = []
    weighted_similarity_total = 0.0
    effective_weight_total = 0.0
    feature_coverage = 0.0
    quality_weighted_coverage = 0.0

    for group_id, group in config.feature_groups.items():
        evaluations = [
            _evaluate_rule(user, candidate, group_id, group, rule, config)
            for rule in group.features
        ]
        has_numeric_match = any(
            result.match is not None and result.is_numeric for result in evaluations
        )
        if has_numeric_match:
            evaluations.extend(
                _excluded(
                    rule.id,
                    "not_used_to_avoid_duplicate_evidence",
                )
                for rule in group.fallback_categories
            )
        else:
            evaluations.extend(
                _evaluate_rule(user, candidate, group_id, group, rule, config)
                for rule in group.fallback_categories
            )

        matches = tuple(
            result.match for result in evaluations if result.match is not None
        )
        excluded = tuple(
            result.excluded for result in evaluations if result.excluded is not None
        )
        group_coverage = sum(match.configured_weight for match in matches)
        group_quality_coverage = sum(
            match.configured_weight * match.effective_quality for match in matches
        )
        group_effective_weight = sum(match.effective_weight for match in matches)
        group_similarity = (
            sum(match.effective_weight * match.similarity for match in matches)
            / group_effective_weight
            if group_effective_weight > 0
            else None
        )
        group_scores.append(
            FeatureGroupScore(
                group_id=group_id,
                group_weight=group.weight,
                similarity=group_similarity,
                feature_coverage=group_coverage,
                quality_weighted_coverage=group_quality_coverage,
                matches=matches,
                excluded=excluded,
            )
        )
        all_matches.extend(matches)
        all_excluded.extend(excluded)
        feature_coverage += group.weight * group_coverage
        quality_weighted_coverage += group.weight * group_quality_coverage
        weighted_similarity_total += sum(
            match.effective_weight * match.similarity for match in matches
        )
        effective_weight_total += group_effective_weight

    similarity = (
        weighted_similarity_total / effective_weight_total
        if effective_weight_total > 0
        else None
    )
    comparable_groups = sum(group.similarity is not None for group in group_scores)
    eligibility = config.eligibility
    eligible = (
        similarity is not None
        and feature_coverage >= eligibility.minimum_feature_coverage
        and quality_weighted_coverage
        >= eligibility.minimum_quality_weighted_coverage
        and len(all_matches) >= eligibility.minimum_comparable_features
        and comparable_groups >= eligibility.minimum_comparable_groups
    )
    warnings: list[str] = []
    if similarity is None:
        warnings.append("no_comparable_facial_features")
    elif not eligible:
        warnings.append("insufficient_feature_coverage_or_quality")
    if any(match.user_source == "rule_estimate" or match.candidate_source == "rule_estimate" for match in all_matches):
        warnings.append("rule_estimated_features_participated")
    if any(match.user_source == "manual" or match.candidate_source == "manual" for match in all_matches):
        warnings.append("user_corrected_or_confirmed_features_participated")

    return FacialFeatureScore(
        similarity=similarity,
        feature_coverage=feature_coverage,
        quality_weighted_coverage=quality_weighted_coverage,
        comparable_feature_count=len(all_matches),
        comparable_group_count=comparable_groups,
        eligible=eligible,
        groups=tuple(group_scores),
        matched_features=tuple(all_matches),
        excluded_features=tuple(all_excluded),
        reliability_warnings=tuple(warnings),
    )


def _evaluate_rule(
    user: AdaptedProfile,
    candidate: AdaptedProfile,
    group_id: str,
    group: FeatureGroup,
    rule: FeatureRule,
    config: MatchingConfig,
) -> _FeatureEvaluation:
    user_feature = user.features.get(rule.id)
    candidate_feature = candidate.features.get(rule.id)
    if user_feature is None or candidate_feature is None:
        return _excluded(rule.id, "feature_not_in_profile_adapter")
    user_quality, user_reason = _effective_quality(user_feature, rule, config)
    candidate_quality, candidate_reason = _effective_quality(
        candidate_feature,
        rule,
        config,
    )
    if user_quality is None or candidate_quality is None:
        reasons = sorted({reason for reason in (user_reason, candidate_reason) if reason})
        return _excluded(rule.id, "+".join(reasons) or "feature_unavailable")
    quality = min(user_quality, candidate_quality)

    if rule.kind == "numeric":
        if not isinstance(user_feature.value, (int, float)) or not isinstance(
            candidate_feature.value, (int, float)
        ):
            return _excluded(rule.id, "invalid_numeric_value")
        score = numeric_similarity(
            float(user_feature.value),
            float(candidate_feature.value),
            tolerance=rule.tolerance or 0,
            valid_range=rule.valid_range or (0, 0),
            circular_period=rule.circular_period,
        )
        comparison = "circular_numeric" if rule.circular_period else "numeric"
    elif rule.kind == "category":
        if not isinstance(user_feature.value, str) or not isinstance(
            candidate_feature.value, str
        ):
            return _excluded(rule.id, "invalid_category_value")
        score = categorical_similarity(
            user_feature.value,
            candidate_feature.value,
            compatibility_key=rule.compatibility_key or "",
            matrices=config.category_compatibility,
        )
        if score is None:
            return _excluded(rule.id, "unknown_category")
        comparison = "categorical"
    else:
        if isinstance(user_feature.value, tuple) and isinstance(
            candidate_feature.value, tuple
        ):
            score = color_similarity(
                user_feature.value,
                candidate_feature.value,
                tolerance=rule.tolerance or 0,
            )
            comparison = "cielab_delta_e_76"
        elif (
            isinstance(user_feature.value, str)
            and isinstance(candidate_feature.value, str)
            and rule.category_compatibility_key
        ):
            score = categorical_similarity(
                user_feature.value,
                candidate_feature.value,
                compatibility_key=rule.category_compatibility_key,
                matrices=config.category_compatibility,
            )
            if score is None:
                return _excluded(rule.id, "unknown_color_category")
            comparison = "categorical_color_fallback"
        else:
            return _excluded(rule.id, "incompatible_color_representation")

    return _FeatureEvaluation(
        match=FeatureMatch(
            identifier=rule.id,
            similarity=score,
            configured_weight=rule.weight,
            group_weight=group.weight,
            effective_quality=quality,
            user_source=user_feature.source,
            candidate_source=candidate_feature.source,
            comparison=comparison,
        ),
        excluded=None,
        is_numeric=rule.kind == "numeric",
    )


def _effective_quality(
    feature: AdaptedFeature,
    rule: FeatureRule,
    config: MatchingConfig,
) -> tuple[float | None, str | None]:
    if not feature.is_available:
        return None, feature.missing_reason or "feature_unavailable"
    if feature.status == "unavailable" or feature.source == "missing":
        return None, feature.missing_reason or "feature_unavailable"
    if feature.source == "manual":
        quality = (
            config.quality.manual_default_quality
            if feature.quality is None
            else feature.quality
        )
    elif feature.source == "automatic":
        if feature.status != "available" or feature.quality is None:
            return None, "invalid_automatic_quality_metadata"
        minimum = (
            config.quality.minimum_color_quality
            if rule.kind == "color"
            else config.quality.minimum_automatic_quality
        )
        if feature.quality < minimum:
            return None, "quality_below_automatic_threshold"
        quality = feature.quality
    elif feature.source == "rule_estimate":
        if feature.status != "estimated" or feature.quality is None:
            return None, "invalid_estimated_quality_metadata"
        if feature.quality < config.quality.minimum_estimated_quality:
            return None, "quality_below_estimated_threshold"
        quality = feature.quality * config.quality.estimated_source_multiplier
    else:
        return None, "unsupported_feature_source"
    if quality <= 0:
        return None, "zero_quality"
    if rule.expression_sensitive:
        quality *= config.quality.expression_sensitive_multiplier
    return quality, None


def _excluded(identifier: str, reason: str) -> _FeatureEvaluation:
    return _FeatureEvaluation(
        match=None,
        excluded=ExcludedFeature(identifier=identifier, reason=reason),
    )
