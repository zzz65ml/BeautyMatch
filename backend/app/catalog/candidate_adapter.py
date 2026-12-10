from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import distinct, exists, func, or_, select
from sqlalchemy.orm import Session

from app.analysis.schemas import FacialFeatureProfile
from app.catalog.models import (
    Creator,
    CreatorAuthorization,
    CreatorAuthorizationScope,
    Tutorial,
    TutorialMakeupStyle,
)
from app.recommendations.engine import RecommendationCandidate
from app.recommendations.profile_adapter import ProfileAdapterError, adapt_profile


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


def creator_submitted_tutorial_candidates(
    session: Session,
) -> list[RecommendationCandidate]:
    now = datetime.now(timezone.utc)
    required_scopes = (
        "directory_listing",
        "tutorial_listing",
        "feature_profile",
    )
    authorized_scope_grants = (
        select(CreatorAuthorizationScope.authorization_id)
        .where(CreatorAuthorizationScope.scope.in_(required_scopes))
        .group_by(CreatorAuthorizationScope.authorization_id)
        .having(
            func.count(distinct(CreatorAuthorizationScope.scope))
            == len(required_scopes)
        )
    )
    has_valid_authorization = exists(
        select(1).where(
            CreatorAuthorization.creator_id == Creator.id,
            CreatorAuthorization.status == "active",
            CreatorAuthorization.granted_at <= now,
            or_(
                CreatorAuthorization.expires_at.is_(None),
                CreatorAuthorization.expires_at > now,
            ),
            CreatorAuthorization.id.in_(authorized_scope_grants),
        )
    )
    rows = session.execute(
        select(Tutorial, Creator)
        .join(Creator, Creator.id == Tutorial.creator_id)
        .where(
            Creator.status == "published",
            Creator.data_source == "creator_submitted",
            Creator.feature_profile_json.is_not(None),
            Tutorial.status == "published",
            Tutorial.data_source == "creator_submitted",
            Tutorial.verified_at.is_not(None),
            has_valid_authorization,
        )
        .order_by(Creator.id, Tutorial.id)
    ).all()
    tutorial_ids = [tutorial.id for tutorial, _ in rows]
    styles_by_tutorial: dict[str, list[str]] = {
        tutorial_id: [] for tutorial_id in tutorial_ids
    }
    if tutorial_ids:
        style_rows = session.execute(
            select(TutorialMakeupStyle.tutorial_id, TutorialMakeupStyle.style_key)
            .where(TutorialMakeupStyle.tutorial_id.in_(tutorial_ids))
            .order_by(TutorialMakeupStyle.style_key)
        )
        for tutorial_id, style_key in style_rows:
            styles_by_tutorial[tutorial_id].append(style_key)

    candidates: list[RecommendationCandidate] = []
    for tutorial, creator in rows:
        if not styles_by_tutorial[tutorial.id]:
            continue
        try:
            profile = FacialFeatureProfile.model_validate(
                creator.feature_profile_json
            )
            adapted_profile = adapt_profile(profile)
        except (ValueError, TypeError) as exc:
            raise ProfileAdapterError(
                "Stored creator profile does not satisfy schema 2.0."
            ) from exc
        candidates.append(
            RecommendationCandidate(
                creator_id=creator.id,
                tutorial_id=tutorial.id,
                creator_display_name=creator.display_name,
                tutorial_title=tutorial.title,
                makeup_style_tags=tuple(styles_by_tutorial[tutorial.id]),
                profile=adapted_profile,
                data_source="creator_submitted",
                is_synthetic=False,
            )
        )
    return candidates
