from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class OverallWeights(StrictModel):
    facial_feature_similarity: float = Field(ge=0, le=1)
    makeup_style_similarity: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def preserve_required_formula(self) -> OverallWeights:
        if not math.isclose(self.facial_feature_similarity, 0.7) or not math.isclose(
            self.makeup_style_similarity, 0.3
        ):
            raise ValueError("The required overall score weights are fixed at 0.7/0.3.")
        return self


class EligibilityConfig(StrictModel):
    minimum_feature_coverage: float = Field(ge=0, le=1)
    minimum_quality_weighted_coverage: float = Field(ge=0, le=1)
    minimum_comparable_features: int = Field(ge=1)
    minimum_comparable_groups: int = Field(ge=1)
    maximum_recommendations: int = Field(ge=1, le=5)


class QualityConfig(StrictModel):
    minimum_automatic_quality: float = Field(ge=0, le=1)
    minimum_estimated_quality: float = Field(ge=0, le=1)
    minimum_color_quality: float = Field(ge=0, le=1)
    manual_default_quality: float = Field(gt=0, le=1)
    estimated_source_multiplier: float = Field(ge=0, le=1)
    expression_sensitive_multiplier: float = Field(ge=0, le=1)


class ExplanationConfig(StrictModel):
    matched_feature_similarity_threshold: float = Field(ge=0, le=1)


class FeatureRule(StrictModel):
    id: str
    kind: Literal["numeric", "category", "color"]
    weight: float = Field(gt=0, le=1)
    tolerance: float | None = Field(default=None, gt=0)
    valid_range: tuple[float, float] | None = None
    circular_period: float | None = Field(default=None, gt=0)
    compatibility_key: str | None = None
    category_compatibility_key: str | None = None
    allowed_values: tuple[str, ...] = ()
    expression_sensitive: bool = False

    @model_validator(mode="after")
    def validate_rule_shape(self) -> FeatureRule:
        if self.kind == "numeric":
            if self.tolerance is None or self.valid_range is None:
                raise ValueError(f"{self.id} needs a tolerance and valid range.")
            if self.valid_range[0] >= self.valid_range[1]:
                raise ValueError(f"{self.id} has an invalid numeric range.")
            if self.compatibility_key or self.category_compatibility_key:
                raise ValueError(f"{self.id} cannot declare category compatibility.")
        elif self.kind == "category":
            if not self.compatibility_key or self.tolerance is not None:
                raise ValueError(f"{self.id} needs a compatibility key, not a tolerance.")
            if not self.allowed_values:
                raise ValueError(f"{self.id} must declare allowed category values.")
        elif self.kind == "color":
            if self.tolerance is None:
                raise ValueError(f"{self.id} needs a CIELAB Delta E tolerance.")
            if self.compatibility_key:
                raise ValueError(f"{self.id} cannot declare a category-only key.")
        return self


class FeatureGroup(StrictModel):
    weight: float = Field(gt=0, le=1)
    features: tuple[FeatureRule, ...] = Field(min_length=1)
    fallback_categories: tuple[FeatureRule, ...] = ()

    @model_validator(mode="after")
    def validate_feature_weights(self) -> FeatureGroup:
        feature_total = sum(rule.weight for rule in self.features)
        if not math.isclose(feature_total, 1.0, abs_tol=1e-9):
            raise ValueError("Feature weights in each group must sum to 1.")
        fallback_total = sum(rule.weight for rule in self.fallback_categories)
        if self.fallback_categories and not math.isclose(
            fallback_total, 1.0, abs_tol=1e-9
        ):
            raise ValueError("Fallback category weights must sum to 1.")
        if any(rule.kind != "category" for rule in self.fallback_categories):
            raise ValueError("Only categorical features can be group fallbacks.")
        identifiers = [rule.id for rule in (*self.features, *self.fallback_categories)]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("Feature identifiers must be unique within a group.")
        return self


class StylesConfig(StrictModel):
    supported: tuple[Literal["natural", "neutral", "party", "cute"], ...] = Field(
        min_length=1
    )
    compatibility: dict[str, dict[str, float]]

    @model_validator(mode="after")
    def validate_matrix(self) -> StylesConfig:
        supported = set(self.supported)
        if set(self.compatibility) != supported:
            raise ValueError("Style matrix rows must cover every supported style.")
        for left in supported:
            row = self.compatibility[left]
            if set(row) != supported:
                raise ValueError(f"Style matrix row {left} is incomplete.")
            if not math.isclose(row[left], 1.0):
                raise ValueError(f"Exact style match for {left} must score 1.")
            for right in supported:
                if not 0 <= row[right] <= 1:
                    raise ValueError("Style compatibility must be in [0, 1].")
                if not math.isclose(row[right], self.compatibility[right][left]):
                    raise ValueError("Style compatibility must be symmetric.")
        return self


class MatchingConfig(StrictModel):
    config_version: str
    experimental_parameters: bool
    overall_weights: OverallWeights
    eligibility: EligibilityConfig
    quality: QualityConfig
    explanations: ExplanationConfig
    feature_groups: dict[str, FeatureGroup]
    category_compatibility: dict[str, dict[str, dict[str, float]]]
    styles: StylesConfig

    @model_validator(mode="after")
    def validate_group_weights_and_ids(self) -> MatchingConfig:
        if not self.experimental_parameters:
            raise ValueError("Matching parameters must be marked experimental.")
        if not math.isclose(
            sum(group.weight for group in self.feature_groups.values()),
            1.0,
            abs_tol=1e-9,
        ):
            raise ValueError("Feature-group weights must sum to 1.")
        rule_ids = [
            rule.id
            for group in self.feature_groups.values()
            for rule in (*group.features, *group.fallback_categories)
        ]
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("Feature identifiers must be unique across groups.")
        for compatibility_name, matrix in self.category_compatibility.items():
            categories = set(matrix)
            for left, row in matrix.items():
                if set(row) != categories:
                    raise ValueError(
                        f"Category compatibility matrix {compatibility_name} is incomplete."
                    )
                for right, score in row.items():
                    if not 0 <= score <= 1 or not math.isclose(score, matrix[right][left]):
                        raise ValueError(
                            f"Category compatibility matrix {compatibility_name} must be "
                            "symmetric and bounded."
                        )
        return self

    def feature_rules(self) -> dict[str, FeatureRule]:
        return {
            rule.id: rule
            for group in self.feature_groups.values()
            for rule in (*group.features, *group.fallback_categories)
        }


@lru_cache(maxsize=1)
def load_matching_config() -> MatchingConfig:
    config_path = Path(__file__).with_name("matching_config_v1.json")
    with config_path.open(encoding="utf-8") as config_file:
        return MatchingConfig.model_validate(json.load(config_file))
