from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal, Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.catalog.models import YouTubeDiscoveryCandidate
from app.catalog.youtube import YouTubeDataAPI, YouTubeVideo


DiscoveryStyle = Literal["natural", "neutral", "party", "cute"]
DiscoveryReviewStatus = Literal["pending", "approved", "rejected"]
YOUTUBE_METADATA_RETENTION = timedelta(days=30)
STYLE_SEARCH_QUERIES: dict[DiscoveryStyle, str] = {
    "natural": "natural makeup tutorial",
    "neutral": "neutral makeup tutorial",
    "party": "party makeup tutorial",
    "cute": "cute makeup tutorial",
}


@dataclass(frozen=True)
class DiscoverySaveResult:
    inserted: int
    refreshed: int


def search_tutorial_candidates(
    api: YouTubeDataAPI,
    style: DiscoveryStyle,
    max_results: int,
) -> list[YouTubeVideo]:
    try:
        query = STYLE_SEARCH_QUERIES[style]
    except KeyError as exc:
        raise ValueError(f"Unsupported YouTube discovery style: {style}.") from exc
    return api.search_videos(query, max_results=max_results)


def save_youtube_candidates(
    session: Session,
    videos: Sequence[YouTubeVideo],
) -> DiscoverySaveResult:
    inserted = 0
    refreshed = 0
    candidates_by_video_id: dict[str, YouTubeDiscoveryCandidate] = {}
    for video in videos:
        candidate = candidates_by_video_id.get(video.video_id)
        if candidate is None:
            candidate = session.get(YouTubeDiscoveryCandidate, video.video_id)
        if candidate is None:
            candidate = YouTubeDiscoveryCandidate(
                video_id=video.video_id,
                title=video.title,
                description=None,
                channel_id=video.channel_id,
                channel_title=video.channel_title,
                thumbnail_url=video.thumbnail_url,
                published_at=_as_utc(video.published_at),
                metadata_fetched_at=video.metadata_fetched_at,
            )
            session.add(candidate)
            inserted += 1
        else:
            metadata_changed = any(
                (
                    candidate.title != video.title,
                    candidate.description is not None,
                    candidate.channel_id != video.channel_id,
                    candidate.channel_title != video.channel_title,
                    candidate.thumbnail_url != video.thumbnail_url,
                    not _same_instant(candidate.published_at, video.published_at),
                )
            )
            candidate.title = video.title
            candidate.description = None
            candidate.channel_id = video.channel_id
            candidate.channel_title = video.channel_title
            candidate.thumbnail_url = video.thumbnail_url
            candidate.published_at = _as_utc(video.published_at)
            candidate.metadata_fetched_at = video.metadata_fetched_at
            if metadata_changed:
                candidate.review_status = "pending"
                candidate.reviewed_at = None
                candidate.review_note = None
            refreshed += 1
        candidates_by_video_id[video.video_id] = candidate
    return DiscoverySaveResult(inserted=inserted, refreshed=refreshed)


def _same_instant(left: datetime | None, right: datetime | None) -> bool:
    if left is None or right is None:
        return left is right
    return _as_utc(left) == _as_utc(right)


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def list_youtube_candidates(
    session: Session,
    review_status: DiscoveryReviewStatus | None = None,
    limit: int = 100,
) -> list[YouTubeDiscoveryCandidate]:
    if not 1 <= limit <= 500:
        raise ValueError("Candidate list limit must be between 1 and 500.")
    statement = select(YouTubeDiscoveryCandidate)
    if review_status is not None:
        statement = statement.where(
            YouTubeDiscoveryCandidate.review_status == review_status
        )
    statement = statement.where(
        YouTubeDiscoveryCandidate.metadata_fetched_at
        > datetime.now(timezone.utc) - YOUTUBE_METADATA_RETENTION
    )
    return list(
        session.scalars(
            statement.order_by(
                YouTubeDiscoveryCandidate.metadata_fetched_at.desc(),
                YouTubeDiscoveryCandidate.video_id,
            ).limit(limit)
        )
    )


def update_youtube_candidate_review(
    session: Session,
    video_id: str,
    status: DiscoveryReviewStatus,
    note: str | None = None,
    now: datetime | None = None,
) -> None:
    normalized_note = note.strip() if note else None
    if normalized_note is not None and len(normalized_note) > 500:
        raise ValueError("Review notes cannot exceed 500 characters.")
    candidate = session.get(YouTubeDiscoveryCandidate, video_id)
    if candidate is None:
        raise ValueError("YouTube discovery candidate was not found.")
    candidate.review_status = status
    candidate.reviewed_at = (
        None if status == "pending" else now or datetime.now(timezone.utc)
    )
    candidate.review_note = normalized_note


def expire_stale_youtube_candidates(
    session: Session,
    now: datetime | None = None,
) -> int:
    cutoff = (now or datetime.now(timezone.utc)) - YOUTUBE_METADATA_RETENTION
    result = session.execute(
        delete(YouTubeDiscoveryCandidate).where(
            YouTubeDiscoveryCandidate.metadata_fetched_at <= cutoff
        ).execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0)
