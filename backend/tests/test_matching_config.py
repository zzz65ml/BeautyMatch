from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.recommendations.config import MatchingConfig, load_matching_config


def test_experimental_configuration_has_required_weights_and_schema_feature_ids() -> None:
    config = load_matching_config()

    assert config.config_version == "matching-experimental-v1"
    assert config.experimental_parameters is True
    assert config.overall_weights.facial_feature_similarity == 0.7
    assert config.overall_weights.makeup_style_similarity == 0.3
    assert sum(group.weight for group in config.feature_groups.values()) == pytest.approx(1.0)
    assert config.eligibility.minimum_feature_coverage == 0.6
    assert config.eligibility.minimum_quality_weighted_coverage == 0.5

    profile_feature_ids = set(config.feature_rules())
    assert "geometry.face_length_width_ratio" in profile_feature_ids
    assert "proportions.nose_tip_y" in profile_feature_ids
    assert "categories.left_eyelid_type" in profile_feature_ids
    assert "colors.skin" in profile_feature_ids
    assert "proportions.upper_face_fraction" not in profile_feature_ids
    assert "true_upper_face_fraction" not in profile_feature_ids


def test_configuration_rejects_non_required_overall_formula() -> None:
    config_path = Path(__file__).parents[1] / "app" / "recommendations" / "matching_config_v1.json"
    data = json.loads(config_path.read_text(encoding="utf-8"))
    data["overall_weights"]["facial_feature_similarity"] = 0.6

    with pytest.raises(ValidationError, match="fixed at 0.7/0.3"):
        MatchingConfig.model_validate(data)


def test_configuration_rejects_group_weights_that_do_not_sum_to_one() -> None:
    config_path = Path(__file__).parents[1] / "app" / "recommendations" / "matching_config_v1.json"
    data = json.loads(config_path.read_text(encoding="utf-8"))
    data["feature_groups"]["hair_color"]["weight"] = 0.03

    with pytest.raises(ValidationError, match="must sum to 1"):
        MatchingConfig.model_validate(data)
