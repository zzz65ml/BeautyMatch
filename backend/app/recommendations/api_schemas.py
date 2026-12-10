from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

MakeupStyle = Literal["natural", "neutral", "party", "cute"]


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class RecommendationMatchRequest(APIModel):
    analysis_id: UUID
    selected_style: MakeupStyle
    candidate_mode: Literal["synthetic", "creator_submitted"] = "synthetic"


class MakeupStylesResponse(APIModel):
    config_version: str
    styles: list[MakeupStyle]


class DemoTutorial(APIModel):
    tutorial_id: str
    creator_id: str
    creator_display_name: str
    title: str
    makeup_style_tags: list[MakeupStyle]
    data_source: Literal["synthetic"]
    is_synthetic: Literal[True]


class DemoCandidatesResponse(APIModel):
    dataset_version: str
    data_source: Literal["synthetic"]
    creator_count: int
    tutorial_count: int
    tutorials: list[DemoTutorial]


class FeatureMatchResponse(APIModel):
    identifier: str
    similarity: float
    configured_weight: float
    group_weight: float
    effective_quality: float
    user_source: str
    candidate_source: str
    comparison: str


class ExcludedFeatureResponse(APIModel):
    identifier: str
    reason: str


class FeatureGroupScoreResponse(APIModel):
    group_id: str
    group_weight: float
    similarity: float | None
    feature_coverage: float
    quality_weighted_coverage: float
    matches: list[FeatureMatchResponse]
    excluded: list[ExcludedFeatureResponse]


class RecommendationReasonResponse(APIModel):
    code: str
    feature_ids: list[str]


class CandidateExclusionResponse(APIModel):
    tutorial_id: str
    reason: str


class RecommendationResponse(APIModel):
    creator_id: str
    tutorial_id: str
    creator_display_name: str
    tutorial_title: str
    makeup_style: MakeupStyle
    makeup_style_tags: list[MakeupStyle]
    facial_feature_similarity: float
    makeup_style_similarity: float
    overall_matching_score: float
    feature_coverage: float
    quality_weighted_coverage: float
    comparable_feature_count: int
    comparable_group_count: int
    feature_matches: list[FeatureMatchResponse]
    feature_groups: list[FeatureGroupScoreResponse]
    matched_features: list[str]
    excluded_features: list[ExcludedFeatureResponse]
    explanation: list[RecommendationReasonResponse]
    reliability_warnings: list[str]
    data_source: Literal["synthetic", "creator_submitted"]
    is_synthetic: bool
    config_version: str


class RecommendationMatchResponse(APIModel):
    analysis_id: UUID
    profile_schema_version: Literal["2.0"]
    selected_style: MakeupStyle
    candidate_mode: Literal["synthetic", "creator_submitted"]
    config_version: str
    eligible_candidate_count: int
    excluded_candidates: list[CandidateExclusionResponse]
    recommendations: list[RecommendationResponse]
