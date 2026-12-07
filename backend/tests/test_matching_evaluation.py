from __future__ import annotations

from app.recommendations.config import load_matching_config
from scripts.evaluate_matching import run_evaluation


def test_synthetic_ablation_evaluation_is_reproducible_and_covers_configured_features() -> None:
    report = run_evaluation()
    feature_ids = set(load_matching_config().feature_rules())

    assert report == run_evaluation()
    assert report.evaluation_type.startswith("single-feature ablation")
    assert report.candidate_count == 100
    assert report.user_profile_seed == report.seed + 1
    assert report.baseline_top_five
    assert len(report.baseline_top_five) <= 5
    assert {item.feature_id for item in report.feature_ablations} == feature_ids
    assert all(0 <= item.top_five_jaccard <= 1 for item in report.feature_ablations)
    assert all(0 <= item.top_five_overlap <= 5 for item in report.feature_ablations)
    assert any(
        item.top_five_overlap < 5
        or (item.mean_absolute_score_delta is not None and item.mean_absolute_score_delta > 0)
        for item in report.feature_ablations
    )
    assert "not statistically meaningful" in report.limitations[-1]
