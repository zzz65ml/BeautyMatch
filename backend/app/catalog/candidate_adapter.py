from __future__ import annotations

from typing import Sequence

from app.analysis.schemas import FacialFeatureProfile
from app.recommendations.engine import RecommendationCandidate
from app.recommendations.profile_adapter import adapt_profile


def adapt_synthetic_tutorial_candidate(
    *,
    creator_id: str,
    tutorial_id: str,
    creator_display_name: str,
    tutorial_title: str,
    makeup_style_tags: Sequence[str],
    profile: FacialFeatureProfile,
    data_source: str,
    is_synthetic: bool,
) -> RecommendationCandidate:
    if data_source != "synthetic" or not is_synthetic:
        raise ValueError(
            "The Phase 3 recommendation engine accepts only explicitly synthetic profiles."
        )
    return RecommendationCandidate(
        creator_id=creator_id,
        tutorial_id=tutorial_id,
        creator_display_name=creator_display_name,
        tutorial_title=tutorial_title,
        makeup_style_tags=tuple(makeup_style_tags),
        profile=adapt_profile(profile),
        data_source="synthetic",
        is_synthetic=True,
    )
