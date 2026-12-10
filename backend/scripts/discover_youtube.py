from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Sequence

from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from app.catalog.youtube import (
    YouTubeDataAPI,
    YouTubeProviderError,
    YouTubeVideo,
)
from app.catalog.youtube_discovery import (
    DiscoveryReviewStatus,
    DiscoveryStyle,
    expire_stale_youtube_candidates,
    list_youtube_candidates,
    save_youtube_candidates,
    search_tutorial_candidates,
    update_youtube_candidate_review,
)
from app.storage import dispose_session_factory, get_session_factory


BACKEND_ROOT = Path(__file__).resolve().parents[1]
DISCOVERY_STYLES: dict[str, DiscoveryStyle] = {
    style: style for style in ("natural", "neutral", "party", "cute")
}
REVIEW_STATUS_VALUES: dict[str, DiscoveryReviewStatus] = {
    status: status for status in ("pending", "approved", "rejected")
}


def main(argv: Sequence[str] | None = None) -> int:
    load_dotenv(BACKEND_ROOT / ".env", override=False)
    parser = argparse.ArgumentParser(
        description="Discover public YouTube tutorial metadata for local review."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    discover = commands.add_parser("discover", help="Search one makeup style.")
    discover.add_argument(
        "--style",
        choices=tuple(DISCOVERY_STYLES),
        required=True,
    )
    discover.add_argument("--max-results", type=int, default=10)
    discover.add_argument(
        "--persist",
        action="store_true",
        help="Save returned API metadata to the local PostgreSQL review queue.",
    )

    listing = commands.add_parser("list", help="List unexpired review candidates.")
    listing.add_argument("--status", choices=tuple(REVIEW_STATUS_VALUES))
    listing.add_argument("--limit", type=int, default=100)

    review = commands.add_parser("review", help="Set a candidate's editorial status.")
    review.add_argument("video_id")
    review.add_argument(
        "--status",
        choices=tuple(REVIEW_STATUS_VALUES),
        required=True,
    )
    review.add_argument("--note", default=None)

    commands.add_parser("expire", help="Delete candidates at least 30 days old.")
    args = parser.parse_args(argv)

    if args.command == "discover":
        if not 1 <= args.max_results <= 50:
            parser.error("--max-results must be between 1 and 50.")
        return _discover(
            DISCOVERY_STYLES[args.style],
            args.max_results,
            args.persist,
        )
    if not _has_local_postgresql_url():
        print(
            "DATABASE_URL must target the local beautymatch_dev PostgreSQL database.",
            file=sys.stderr,
        )
        return 2
    if args.command == "list":
        if not 1 <= args.limit <= 500:
            parser.error("--limit must be between 1 and 500.")
        status = (
            REVIEW_STATUS_VALUES[args.status]
            if args.status is not None
            else None
        )
        return _list_candidates(status, args.limit)
    if args.command == "review":
        return _review_candidate(
            args.video_id,
            REVIEW_STATUS_VALUES[args.status],
            args.note,
        )
    return _expire_candidates()


def _discover(style: DiscoveryStyle, max_results: int, persist: bool) -> int:
    api = YouTubeDataAPI()
    try:
        videos = search_tutorial_candidates(api, style, max_results)
    except (YouTubeProviderError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    finally:
        api.close()

    saved_counts = {"inserted": 0, "refreshed": 0}
    if persist:
        if not _has_local_postgresql_url():
            print(
                "DATABASE_URL must target the local beautymatch_dev PostgreSQL database.",
                file=sys.stderr,
            )
            return 2
        factory = get_session_factory()
        try:
            with factory.begin() as session:
                save_result = save_youtube_candidates(session, videos)
                saved_counts = {
                    "inserted": save_result.inserted,
                    "refreshed": save_result.refreshed,
                }
        finally:
            dispose_session_factory(factory)

    response = {
        "style": style,
        "query": f"{style} makeup tutorial",
        "data_source": "youtube_data_api",
        "review_status": "pending" if persist else "not_persisted",
        "candidate_count": len(videos),
        "saved": saved_counts,
        "candidates": [_video_data(video) for video in videos],
    }
    _print_json(response)
    if not persist:
        print("Metadata was not saved; pass --persist after review to queue it.")
    return 0


def _list_candidates(status: DiscoveryReviewStatus | None, limit: int) -> int:
    factory = get_session_factory()
    try:
        with factory() as session:
            candidates = list_youtube_candidates(
                session,
                status,
                limit,
            )
            response = [
                {
                    "video_id": candidate.video_id,
                    "title": candidate.title,
                    "channel_id": candidate.channel_id,
                    "channel_title": candidate.channel_title,
                    "thumbnail_url": candidate.thumbnail_url,
                    "published_at": _datetime_value(candidate.published_at),
                    "metadata_fetched_at": _datetime_value(
                        candidate.metadata_fetched_at
                    ),
                    "review_status": candidate.review_status,
                    "reviewed_at": _datetime_value(candidate.reviewed_at),
                    "review_note": candidate.review_note,
                    "canonical_url": (
                        f"https://www.youtube.com/watch?v={candidate.video_id}"
                    ),
                }
                for candidate in candidates
            ]
    finally:
        dispose_session_factory(factory)
    _print_json(response)
    return 0


def _review_candidate(
    video_id: str,
    status: DiscoveryReviewStatus,
    note: str | None,
) -> int:
    factory = get_session_factory()
    try:
        with factory.begin() as session:
            update_youtube_candidate_review(
                session,
                video_id,
                status,
                note,
            )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    finally:
        dispose_session_factory(factory)
    print(f"Updated review status for YouTube video {video_id}.")
    return 0


def _expire_candidates() -> int:
    factory = get_session_factory()
    try:
        with factory.begin() as session:
            deleted_count = expire_stale_youtube_candidates(session)
    finally:
        dispose_session_factory(factory)
    print(f"Deleted {deleted_count} expired YouTube discovery candidates.")
    return 0


def _video_data(video: YouTubeVideo) -> dict[str, object]:
    result = asdict(video)
    result.pop("description", None)
    result["published_at"] = _datetime_value(video.published_at)
    result["metadata_fetched_at"] = _datetime_value(video.metadata_fetched_at)
    result["canonical_url"] = video.canonical_url
    return result


def _datetime_value(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _print_json(value: object) -> None:
    print(json.dumps(value, ensure_ascii=True, indent=2))


def _has_local_postgresql_url() -> bool:
    try:
        database_url = make_url(os.getenv("DATABASE_URL", ""))
    except ArgumentError:
        return False
    return (
        database_url.drivername == "postgresql+psycopg"
        and database_url.host in {"localhost", "127.0.0.1", "::1"}
        and database_url.port in {None, 5432}
        and database_url.database == "beautymatch_dev"
        and database_url.username == "beautymatch_app"
    )


if __name__ == "__main__":
    raise SystemExit(main())
