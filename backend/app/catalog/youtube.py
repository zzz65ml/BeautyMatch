from __future__ import annotations

import os
import hashlib
import re
import threading
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import httpx


YOUTUBE_SEARCH_URL = "https://youtube.googleapis.com/youtube/v3/search"
YOUTUBE_SEARCH_QUOTA_COST = 1
MAX_DAILY_SEARCH_CALLS = 100
SEARCH_CACHE_TTL = timedelta(minutes=15)
SEARCH_CACHE_CAPACITY = 128
YOUTUBE_QUOTA_TIMEZONE = ZoneInfo("America/Los_Angeles")
_VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")
_quota_lock = threading.Lock()
_daily_search_calls: dict[tuple[str, str], int] = {}
_search_cache: OrderedDict[
    tuple[str, str, int],
    tuple[datetime, tuple["YouTubeVideo", ...]],
] = OrderedDict()


class YouTubeProviderError(RuntimeError):
    pass


class YouTubeNotConfiguredError(YouTubeProviderError):
    pass


class YouTubeQuotaExceededError(YouTubeProviderError):
    pass


class YouTubeLocalQuotaLimitError(YouTubeProviderError):
    pass


@dataclass(frozen=True)
class YouTubeVideo:
    video_id: str
    title: str
    description: str | None
    channel_id: str
    channel_title: str
    thumbnail_url: str | None
    published_at: datetime | None
    metadata_fetched_at: datetime
    metadata_warnings: tuple[str, ...] = ()

    @property
    def canonical_url(self) -> str:
        return f"https://www.youtube.com/watch?v={self.video_id}"


class YouTubeDataAPI:
    def __init__(
        self,
        api_key: str | None = None,
        transport: httpx.BaseTransport | None = None,
        daily_search_limit: int = MAX_DAILY_SEARCH_CALLS,
    ) -> None:
        if not 1 <= daily_search_limit <= MAX_DAILY_SEARCH_CALLS:
            raise ValueError(
                f"daily_search_limit must be between 1 and {MAX_DAILY_SEARCH_CALLS}."
            )
        self._api_key = api_key if api_key is not None else os.getenv("YOUTUBE_API_KEY")
        self._client = httpx.Client(transport=transport, timeout=8.0)
        self._daily_search_limit = daily_search_limit

    def search_videos(self, query: str, max_results: int = 10) -> list[YouTubeVideo]:
        if not self._api_key:
            raise YouTubeNotConfiguredError(
                "YOUTUBE_API_KEY is not configured; live YouTube search is unavailable."
            )
        if not query.strip():
            raise ValueError("A non-empty YouTube search query is required.")
        if len(query) > 500:
            raise ValueError("YouTube search queries cannot exceed 500 characters.")
        if not 1 <= max_results <= 50:
            raise ValueError("max_results must be between 1 and 50.")
        api_key_hash = hashlib.sha256(self._api_key.encode("utf-8")).hexdigest()
        cache_key = (api_key_hash, query.strip(), max_results)
        cached = _get_cached_search(cache_key)
        if cached is not None:
            return list(cached)
        _reserve_search_quota(self._api_key, self._daily_search_limit)

        fetched_at = datetime.now(timezone.utc)
        try:
            response = self._client.get(
                YOUTUBE_SEARCH_URL,
                params={
                    "part": "snippet",
                    "type": "video",
                    "q": query.strip(),
                    "maxResults": max_results,
                    "key": self._api_key,
                },
            )
        except httpx.TimeoutException:
            raise YouTubeProviderError("YouTube search timed out.") from None
        except httpx.RequestError:
            raise YouTubeProviderError("YouTube search request failed.") from None

        if response.status_code == 403 and _is_quota_error(response):
            raise YouTubeQuotaExceededError(
                "YouTube Data API quota is exhausted or unavailable."
            )
        if response.status_code == 429:
            raise YouTubeProviderError(
                "YouTube Data API rate limit is temporarily unavailable."
            )
        if not 200 <= response.status_code < 300:
            raise YouTubeProviderError(
                f"YouTube search failed with HTTP status {response.status_code}."
            )

        try:
            payload = response.json()
        except ValueError:
            raise YouTubeProviderError("YouTube returned an invalid response.") from None
        videos = _parse_search_results(payload, fetched_at)
        _cache_search(cache_key, videos, fetched_at)
        return videos

    def close(self) -> None:
        self._client.close()


def _is_quota_error(response: httpx.Response) -> bool:
    try:
        errors: Any = response.json()["error"]["errors"]
        reason = errors[0]["reason"]
    except (IndexError, KeyError, TypeError, ValueError):
        return False
    return reason in {"quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"}


def _reserve_search_quota(api_key: str, daily_limit: int) -> None:
    _reserve_search_quota_at(api_key, daily_limit, datetime.now(timezone.utc))


def _reserve_search_quota_at(
    api_key: str,
    daily_limit: int,
    now: datetime,
) -> None:
    key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Quota reservation time must be timezone-aware.")
    day = now.astimezone(YOUTUBE_QUOTA_TIMEZONE).date().isoformat()
    bucket = (key_hash, day)
    with _quota_lock:
        used = _daily_search_calls.get(bucket, 0)
        if used >= daily_limit:
            raise YouTubeLocalQuotaLimitError(
                "Local daily YouTube search request limit has been reached."
            )
        _daily_search_calls[bucket] = used + 1
        expired = [item for item in _daily_search_calls if item[1] != day]
        for item in expired:
            del _daily_search_calls[item]


def _get_cached_search(
    cache_key: tuple[str, str, int],
) -> tuple[YouTubeVideo, ...] | None:
    now = datetime.now(timezone.utc)
    with _quota_lock:
        cached = _search_cache.get(cache_key)
        if cached is None:
            return None
        fetched_at, videos = cached
        if now - fetched_at >= SEARCH_CACHE_TTL:
            del _search_cache[cache_key]
            return None
        _search_cache.move_to_end(cache_key)
        return videos


def _cache_search(
    cache_key: tuple[str, str, int],
    videos: list[YouTubeVideo],
    fetched_at: datetime,
) -> None:
    with _quota_lock:
        _search_cache[cache_key] = (fetched_at, tuple(videos))
        _search_cache.move_to_end(cache_key)
        while len(_search_cache) > SEARCH_CACHE_CAPACITY:
            _search_cache.popitem(last=False)


def _parse_search_results(
    payload: Any,
    fetched_at: datetime,
) -> list[YouTubeVideo]:
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise YouTubeProviderError("YouTube returned an unexpected search response.")

    videos: list[YouTubeVideo] = []
    seen_video_ids: set[str] = set()
    for item in payload["items"]:
        if not isinstance(item, dict):
            continue
        video_identifier = item.get("id")
        snippet = item.get("snippet")
        if not isinstance(video_identifier, dict) or not isinstance(snippet, dict):
            continue
        video_id = video_identifier.get("videoId")
        if (
            not isinstance(video_id, str)
            or not _VIDEO_ID_PATTERN.fullmatch(video_id)
            or video_id in seen_video_ids
        ):
            continue
        title = snippet.get("title")
        channel_id = snippet.get("channelId")
        channel_title = snippet.get("channelTitle")
        if not all(
            isinstance(value, str) and value.strip()
            for value in (title, channel_id, channel_title)
        ):
            continue
        seen_video_ids.add(video_id)
        published_at = snippet.get("publishedAt")
        try:
            published = (
                datetime.fromisoformat(published_at.replace("Z", "+00:00"))
                if isinstance(published_at, str)
                else None
            )
        except ValueError:
            published = None
        if published is not None and (
            published.tzinfo is None or published.utcoffset() is None
        ):
            published = None
        thumbnail_url = _select_thumbnail_url(
            snippet.get("thumbnails"),
            video_id,
        )
        warnings: list[str] = []
        if thumbnail_url is None:
            warnings.append("missing_thumbnail")
        if published is None:
            warnings.append("missing_or_invalid_published_at")
        videos.append(
            YouTubeVideo(
                video_id=video_id,
                title=title,
                description=None,
                channel_id=channel_id,
                channel_title=channel_title,
                thumbnail_url=thumbnail_url,
                published_at=published,
                metadata_fetched_at=fetched_at,
                metadata_warnings=tuple(warnings),
            )
        )
    return videos


def _select_thumbnail_url(thumbnails: Any, video_id: str) -> str | None:
    if not isinstance(thumbnails, dict):
        return None
    for size in ("maxres", "standard", "high", "medium", "default"):
        thumbnail = thumbnails.get(size)
        if not isinstance(thumbnail, dict):
            continue
        url = thumbnail.get("url")
        if not isinstance(url, str):
            continue
        parsed = urlsplit(url)
        if (
            parsed.scheme == "https"
            and parsed.hostname == "i.ytimg.com"
            and parsed.path.startswith(f"/vi/{video_id}/")
        ):
            return url
    return None
