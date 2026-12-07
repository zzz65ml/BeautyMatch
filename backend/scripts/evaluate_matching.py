from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace

from app.recommendations.config import load_matching_config
from app.recommendations.engine import rank_recommendations
from app.recommendations.profile_adapter import AdaptedFeature, adapt_profile
from app.recommendations.synthetic_dataset import (
    DEFAULT_SEED,
    load_synthetic_dataset,
    recommendation_candidates,
)


@dataclass(frozen=True)
class FeatureAblation:
    feature_id: str
    eligible_candidate_count: int
    eligible_candidate_delta: int
    top_five_overlap: int
    top_five_jaccard: float
    mean_absolute_score_delta: float | None


@dataclass(frozen=True)
class MatchingEvaluation:
    evaluation_type: str
    dataset_version: str
    seed: int
    user_profile_seed: int
    config_version: str
    selected_style: str
    candidate_count: int
    baseline_eligible_candidate_count: int
    baseline_top_five: tuple[str, ...]
    feature_ablations: tuple[FeatureAblation, ...]
    limitations: tuple[str, ...]


def run_evaluation(seed: int = DEFAULT_SEED) -> MatchingEvaluation:
    config = load_matching_config()
    dataset = load_synthetic_dataset(seed=seed, config=config)
    user_dataset = load_synthetic_dataset(seed=seed + 1, config=config)
    candidates = recommendation_candidates(dataset)
    user_profile = adapt_profile(user_dataset.creators[0].profile, config)
    style = "natural"
    baseline = rank_recommendations(user_profile, candidates, style, config)
    baseline_ids = tuple(item.tutorial_id for item in baseline.recommendations)
    baseline_scores = {
        item.tutorial_id: item.overall_matching_score
        for item in baseline.recommendations
    }

    comparisons: list[FeatureAblation] = []
    for identifier, feature in user_profile.features.items():
        ablated_features = dict(user_profile.features)
        ablated_features[identifier] = _unavailable(feature)
        ablated_profile = replace(user_profile, features=ablated_features)
        ablated = rank_recommendations(ablated_profile, candidates, style, config)
        ablated_ids = tuple(item.tutorial_id for item in ablated.recommendations)
        shared_ids = set(baseline_ids) & set(ablated_ids)
        union_ids = set(baseline_ids) | set(ablated_ids)
        score_deltas = [
            abs(
                baseline_scores[tutorial_id]
                - next(
                    item.overall_matching_score
                    for item in ablated.recommendations
                    if item.tutorial_id == tutorial_id
                )
            )
            for tutorial_id in shared_ids
        ]
        comparisons.append(
            FeatureAblation(
                feature_id=identifier,
                eligible_candidate_count=ablated.eligible_candidate_count,
                eligible_candidate_delta=(
                    ablated.eligible_candidate_count - baseline.eligible_candidate_count
                ),
                top_five_overlap=len(shared_ids),
                top_five_jaccard=(
                    len(shared_ids) / len(union_ids)
                    if union_ids
                    else 1.0
                ),
                mean_absolute_score_delta=(
                    sum(score_deltas) / len(score_deltas)
                    if score_deltas
                    else None
                ),
            )
        )

    return MatchingEvaluation(
        evaluation_type="single-feature ablation; synthetic logic check only",
        dataset_version=dataset.version,
        seed=dataset.seed,
        user_profile_seed=user_dataset.seed,
        config_version=config.config_version,
        selected_style=style,
        candidate_count=len(candidates),
        baseline_eligible_candidate_count=baseline.eligible_candidate_count,
        baseline_top_five=baseline_ids,
        feature_ablations=tuple(comparisons),
        limitations=(
            "Synthetic profiles are generated fixtures, not observations of people.",
            "Ablation deltas measure implementation sensitivity, not recommendation accuracy.",
            "This run is not statistically meaningful and does not establish real-world suitability.",
        ),
    )


def _unavailable(feature: AdaptedFeature) -> AdaptedFeature:
    return replace(
        feature,
        value=None,
        category_value=None,
        status="unavailable",
        source="missing",
        quality=None,
        missing_reason="evaluation_feature_ablation",
        user_corrected=False,
    )


def main() -> None:
    print(json.dumps(asdict(run_evaluation()), indent=2))


if __name__ == "__main__":
    main()
