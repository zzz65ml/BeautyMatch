from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError

from app.catalog.candidate_adapter import adapt_synthetic_tutorial_candidate
from app.catalog.importing import (
    expire_stale_youtube_metadata,
    import_catalog_payload,
    revoke_authorization,
)
from app.catalog.models import (
    Creator,
    CreatorAuthorization,
    ProductPriceObservation,
    Tutorial,
    TutorialMakeupStyle,
    YouTubeDiscoveryCandidate,
)
from app.catalog.schemas import CatalogImportPayload
from app.catalog.youtube_discovery import (
    expire_stale_youtube_candidates,
    list_youtube_candidates,
    save_youtube_candidates,
    update_youtube_candidate_review,
)
from app.catalog.youtube import (
    MAX_DAILY_SEARCH_CALLS,
    YOUTUBE_SEARCH_QUOTA_COST,
    YouTubeLocalQuotaLimitError,
    YouTubeDataAPI,
    YouTubeNotConfiguredError,
    YouTubeProviderError,
    YouTubeQuotaExceededError,
    YouTubeVideo,
)
from app.catalog import youtube as youtube_module
from app.main import create_app
from app.recommendations.synthetic_dataset import get_default_synthetic_dataset
from app.storage import dispose_session_factory
from scripts.discover_youtube import _print_json
from scripts.import_catalog import _has_postgresql_url


def _catalog_payload() -> CatalogImportPayload:
    now = datetime.now(timezone.utc)
    creator_id = uuid4()
    tutorial_id = uuid4()
    product_id = uuid4()
    alternative_product_id = uuid4()
    return CatalogImportPayload.model_validate(
        {
            "creators": [
                {
                    "id": str(creator_id),
                    "display_name": "Authorized Test Creator",
                    "bio": "Local fixture only.",
                    "locale": "en",
                    "public_url": "https://example.com/creator",
                    "status": "published",
                    "data_source": "editorial",
                    "authorization": {
                        "evidence_reference": "local-test-consent-001",
                        "scopes": [
                            "directory_listing",
                            "tutorial_listing",
                            "product_mentions",
                        ],
                        "granted_at": now.isoformat(),
                        "expires_at": (now + timedelta(days=30)).isoformat(),
                    },
                }
            ],
            "tutorials": [
                {
                    "id": str(tutorial_id),
                    "creator_id": str(creator_id),
                    "provider": "youtube",
                    "provider_video_id": "testVideo001",
                    "title": "Authorized sample tutorial",
                    "description": "Catalog test fixture.",
                    "locale": "en",
                    "canonical_url": "https://www.youtube.com/watch?v=testVideo001",
                    "makeup_style_tags": ["natural", "neutral"],
                    "status": "published",
                    "data_source": "editorial",
                    "verified_at": now.isoformat(),
                }
            ],
            "products": [
                {
                    "id": str(product_id),
                    "brand": "Example Studio",
                    "name": "Sample Lip Color",
                    "category": "lipstick",
                    "shade": "Rose",
                    "locale": "en",
                    "tags": ["rose", "cream"],
                    "status": "published",
                    "data_source": "editorial",
                    "source_url": "https://example.com/products/rose",
                    "shopping_links": [
                        {
                            "id": str(uuid4()),
                            "merchant": "Example Shop",
                            "url": "https://shop.example.com/rose",
                            "region": "US",
                        }
                    ],
                    "reference_prices": [
                        {
                            "amount": "12.50",
                            "currency": "USD",
                            "source_name": "Published price listing",
                            "source_url": "https://example.com/products/rose/price",
                            "observed_at": now.isoformat(),
                        }
                    ],
                },
                {
                    "id": str(alternative_product_id),
                    "brand": "Example Studio",
                    "name": "Sample Lip Color Alternative",
                    "category": "lipstick",
                    "shade": "Rosewood",
                    "locale": "en",
                    "status": "published",
                    "data_source": "editorial",
                    "source_url": "https://example.com/products/rosewood",
                    "reference_prices": [
                        {
                            "amount": "22.00",
                            "currency": "USD",
                            "source_name": "Published price listing",
                            "source_url": "https://example.com/products/rosewood/price",
                            "observed_at": now.isoformat(),
                        }
                    ],
                }
            ],
            "tutorial_products": [
                {
                    "tutorial_id": str(tutorial_id),
                    "product_id": str(product_id),
                    "relation": "creator_confirmed",
                    "evidence_url": "https://example.com/evidence",
                }
            ],
            "product_alternatives": [
                {
                    "product_id": str(product_id),
                    "alternative_product_id": str(alternative_product_id),
                    "rationale": "Similar shade family based on editorial review.",
                    "source_url": "https://example.com/editorial/alternatives",
                }
            ],
        }
    )


@pytest.mark.anyio
async def test_catalog_lists_only_published_records_with_active_scopes() -> None:
    app = create_app(database_url="sqlite:///:memory:")
    factory = app.state.session_factory
    payload = _catalog_payload()
    with factory.begin() as session:
        counts = import_catalog_payload(session, payload)
        session.add(
            ProductPriceObservation(
                id="ffffffff-ffff-ffff-ffff-ffffffffffff",
                product_id=str(payload.products[0].id),
                amount="18.00",
                currency="USD",
                source_name="Later indexed observation",
                source_url="https://example.com/products/rose/later-price",
                observed_at=payload.products[0].reference_prices[0].observed_at,
            )
        )
    assert counts == {
        "creators": 1,
        "tutorials": 1,
        "products": 2,
        "product_feature_profiles": 0,
        "synthetic_products": 0,
        "shopping_links": 1,
        "tutorial_product_links": 1,
        "reference_prices": 2,
        "product_alternatives": 1,
    }

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        creators = await client.get("/api/v1/catalog/creators")
        tutorials = await client.get(
            "/api/v1/catalog/tutorials?makeup_style=natural&locale=en"
        )
        filtered_tutorials = await client.get(
            "/api/v1/catalog/tutorials?makeup_style=party"
        )
        products = await client.get(
            "/api/v1/catalog/products?category=lipstick&locale=en"
        )
        budget_products = await client.get(
            "/api/v1/catalog/products?max_price=15&currency=USD"
        )
        invalid_budget = await client.get("/api/v1/catalog/products?max_price=15")

    assert creators.status_code == 200
    assert creators.json()["total"] == 1
    assert creators.json()["items"][0]["display_name"] == "Authorized Test Creator"
    assert tutorials.status_code == 200
    assert tutorials.json()["total"] == 1
    assert tutorials.json()["items"][0]["makeup_style_tags"] == ["natural", "neutral"]
    assert filtered_tutorials.json()["total"] == 0
    assert products.status_code == 200
    assert products.json()["total"] == 2
    product = next(
        item
        for item in products.json()["items"]
        if item["name"] == "Sample Lip Color"
    )
    assert "price" not in product
    assert product["shopping_links"][0]["url"] == "https://shop.example.com/rose"
    assert product["reference_prices"][0]["amount"] == "18.00"
    assert product["reference_prices"][0]["currency"] == "USD"
    assert product["alternatives"][0]["name"] == "Sample Lip Color Alternative"
    assert budget_products.json()["total"] == 0
    assert invalid_budget.status_code == 422

    with factory.begin() as session:
        authorization = session.query(CreatorAuthorization).one()
        revoke_authorization(session, authorization.id, "Test revocation.")

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        hidden_creators = await client.get("/api/v1/catalog/creators")
        hidden_tutorials = await client.get("/api/v1/catalog/tutorials")
    assert hidden_creators.json()["total"] == 0
    assert hidden_tutorials.json()["total"] == 0


def test_catalog_import_rejects_face_data_and_insecure_links() -> None:
    payload = _catalog_payload().model_dump(mode="json")
    payload["creators"][0]["face_profile"] = {"schema_version": "2.0"}
    with pytest.raises(ValidationError):
        CatalogImportPayload.model_validate(payload)

    for unsafe_url in (
        "http://example.com/item",
        "https://127.0.0.1/item",
        "https://user:password@example.com/item",
        "https://localhost/item",
        "https://service.example.test/item",
    ):
        payload = _catalog_payload().model_dump(mode="json")
        payload["products"][0]["shopping_links"][0]["url"] = unsafe_url
        with pytest.raises(ValidationError):
            CatalogImportPayload.model_validate(payload)


def test_catalog_import_validates_currency_price_and_alternative_contracts() -> None:
    payload = _catalog_payload().model_dump(mode="json")
    payload["products"][0]["reference_prices"][0]["currency"] = "US"
    with pytest.raises(ValidationError):
        CatalogImportPayload.model_validate(payload)

    payload = _catalog_payload().model_dump(mode="json")
    payload["product_alternatives"][0]["alternative_product_id"] = (
        payload["product_alternatives"][0]["product_id"]
    )
    with pytest.raises(ValidationError):
        CatalogImportPayload.model_validate(payload)


@pytest.mark.parametrize(
    "database_url,expected",
    [
        (
            "postgresql+psycopg://beautymatch_app@127.0.0.1:5432/beautymatch_dev",
            True,
        ),
        (
            "postgresql+psycopg://beautymatch_app@db.example.com:5432/beautymatch_dev",
            False,
        ),
        (
            "postgresql+psycopg://postgres@localhost:5432/postgres",
            False,
        ),
        ("sqlite:///./beautymatch.sqlite3", False),
        ("", False),
    ],
)
def test_catalog_cli_only_allows_the_dedicated_local_database(
    monkeypatch: pytest.MonkeyPatch,
    database_url: str,
    expected: bool,
) -> None:
    monkeypatch.setenv("DATABASE_URL", database_url)
    assert _has_postgresql_url() is expected


def test_catalog_import_requires_verification_for_published_tutorials() -> None:
    payload = _catalog_payload().model_dump(mode="json")
    payload["tutorials"][0]["verified_at"] = None
    with pytest.raises(ValidationError):
        CatalogImportPayload.model_validate(payload)


def test_youtube_metadata_requires_recent_fetch_provenance() -> None:
    payload = _catalog_payload().model_dump(mode="json")
    tutorial = payload["tutorials"][0]
    tutorial["data_source"] = "youtube_data_api"
    tutorial["provider_metadata_fetched_at"] = (
        datetime.now(timezone.utc) - timedelta(days=31)
    ).isoformat()
    with pytest.raises(ValidationError):
        CatalogImportPayload.model_validate(payload)


def test_youtube_adapter_requires_key_and_maps_mock_response() -> None:
    client = YouTubeDataAPI(api_key=None, transport=httpx.MockTransport(lambda _request: httpx.Response(200)))
    with pytest.raises(YouTubeNotConfiguredError):
        client.search_videos("makeup tutorial")
    client.close()

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["type"] == "video"
        assert request.url.params["maxResults"] == "2"
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": {"videoId": "video123456"},
                        "snippet": {
                            "title": "Sample tutorial",
                            "description": "Metadata fixture.",
                            "channelId": "channel123",
                            "channelTitle": "Authorized channel",
                            "publishedAt": "2025-01-02T03:04:05Z",
                            "thumbnails": {
                                "medium": {
                                    "url": (
                                        "https://i.ytimg.com/vi/video123456/"
                                        "mqdefault.jpg"
                                    )
                                }
                            },
                        },
                    }
                ]
            },
        )

    client = YouTubeDataAPI(
        api_key="unit-test-key-not-secret",
        transport=httpx.MockTransport(handler),
    )
    try:
        videos = client.search_videos("sample", max_results=2)
    finally:
        client.close()
    assert len(videos) == 1
    assert videos[0].canonical_url == (
        "https://www.youtube.com/watch?v=video123456"
    )
    assert videos[0].published_at == datetime(
        2025, 1, 2, 3, 4, 5, tzinfo=timezone.utc
    )
    assert videos[0].thumbnail_url == (
        "https://i.ytimg.com/vi/video123456/mqdefault.jpg"
    )
    assert videos[0].description is None
    assert videos[0].metadata_warnings == ()


def test_youtube_adapter_reports_quota_errors_without_leaking_provider_payload() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            json={
                "error": {
                    "errors": [{"reason": "quotaExceeded"}],
                    "message": "Do not propagate provider error payloads.",
                }
            },
        )

    client = YouTubeDataAPI(
        api_key="unit-test-key-not-secret",
        transport=httpx.MockTransport(handler),
    )
    try:
        with pytest.raises(YouTubeQuotaExceededError, match="quota"):
            client.search_videos("sample")
    finally:
        client.close()


@pytest.mark.parametrize(
    ("error_type", "expected_message"),
    [
        (httpx.ConnectError, "request failed"),
        (httpx.ReadTimeout, "timed out"),
    ],
)
def test_youtube_adapter_sanitizes_network_errors(
    error_type: type[httpx.RequestError],
    expected_message: str,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise error_type("simulated network failure", request=request)

    client = YouTubeDataAPI(
        api_key="unit-test-key-not-secret",
        transport=httpx.MockTransport(handler),
    )
    try:
        with pytest.raises(YouTubeProviderError, match=expected_message):
            client.search_videos("sample")
    finally:
        client.close()


def test_youtube_adapter_enforces_local_daily_search_limit() -> None:
    client = YouTubeDataAPI(
        api_key=f"test-key-{uuid4()}",
        transport=httpx.MockTransport(
            lambda _request: httpx.Response(200, json={"items": []})
        ),
        daily_search_limit=1,
    )
    try:
        assert client.search_videos("first search") == []
        with pytest.raises(
            YouTubeLocalQuotaLimitError,
            match="(?i)local daily",
        ):
            client.search_videos("second search")
    finally:
        client.close()


def test_youtube_search_quota_uses_current_request_cost_and_pacific_day() -> None:
    assert YOUTUBE_SEARCH_QUOTA_COST == 1
    assert MAX_DAILY_SEARCH_CALLS == 100
    api_key = f"pacific-boundary-{uuid4()}"
    youtube_module._daily_search_calls.clear()
    youtube_module._reserve_search_quota_at(
        api_key,
        1,
        datetime(2025, 1, 16, 7, 59, tzinfo=timezone.utc),
    )
    youtube_module._reserve_search_quota_at(
        api_key,
        1,
        datetime(2025, 1, 16, 8, 1, tzinfo=timezone.utc),
    )


def test_youtube_search_uses_short_lived_cache() -> None:
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"items": []})

    client = YouTubeDataAPI(
        api_key=f"cache-test-{uuid4()}",
        transport=httpx.MockTransport(handler),
    )
    try:
        assert client.search_videos("cache sample") == []
        assert client.search_videos("cache sample") == []
    finally:
        client.close()
    assert calls == 1


def test_discovery_cli_json_output_handles_non_ascii_titles(
    capsys: pytest.CaptureFixture[str],
) -> None:
    _print_json({"title": "Glow ✨"})
    output = capsys.readouterr().out
    assert output.isascii()
    assert json.loads(output) == {"title": "Glow ✨"}


def test_stale_youtube_metadata_cleanup_removes_only_expired_records() -> None:
    app = create_app(database_url="sqlite:///:memory:")
    factory = app.state.session_factory
    creator_id = str(uuid4())
    stale_id = str(uuid4())
    recent_id = str(uuid4())
    untimestamped_id = str(uuid4())
    now = datetime.now(timezone.utc)
    with factory.begin() as session:
        session.add(
            Creator(
                id=creator_id,
                display_name="Local fixture creator",
                bio=None,
                locale="en",
                public_url=None,
                status="draft",
                data_source="editorial",
                created_at=now,
                updated_at=now,
            )
        )
        session.flush()
        for tutorial_id, fetched_at in (
            (stale_id, now - timedelta(days=31)),
            (recent_id, now - timedelta(days=29)),
            (untimestamped_id, None),
        ):
            session.add(
                Tutorial(
                    id=tutorial_id,
                    creator_id=creator_id,
                    provider="youtube",
                    provider_video_id=f"video-{tutorial_id}",
                    title="Metadata retention fixture",
                    description=None,
                    locale="en",
                    canonical_url=f"https://www.youtube.com/watch?v=video-{tutorial_id}",
                    status="draft",
                    data_source="youtube_data_api",
                    verified_at=None,
                    provider_metadata_fetched_at=fetched_at,
                    created_at=now,
                    updated_at=now,
                )
            )
            session.add(
                TutorialMakeupStyle(
                    tutorial_id=tutorial_id,
                    style_key="natural",
                )
            )
        session.flush()
        assert expire_stale_youtube_metadata(session, now) == 2
        assert session.get(Tutorial, stale_id) is None
        assert session.get(Tutorial, recent_id) is not None
        assert session.get(Tutorial, untimestamped_id) is None
        assert (
            session.get(TutorialMakeupStyle, (stale_id, "natural")) is None
        )


def test_youtube_adapter_skips_malformed_items() -> None:
        client = YouTubeDataAPI(
            api_key=f"malformed-test-{uuid4()}",
            transport=httpx.MockTransport(
                lambda _request: httpx.Response(
                    200,
                    json={
                        "items": [
                            {"id": None, "snippet": {}},
                            {
                                "id": {"videoId": "valid123456"},
                                "snippet": "unexpected",
                            },
                            {
                                "id": {"videoId": "bad/id"},
                                "snippet": {
                                    "title": "Invalid ID",
                                    "channelId": "channel",
                                    "channelTitle": "Channel",
                                },
                            },
                            {
                                "id": {"videoId": "valid456789"},
                                "snippet": {
                                    "title": "Valid item",
                                    "channelId": "channel456",
                                    "channelTitle": "Channel 456",
                                },
                            },
                            {
                                "id": {"videoId": "valid456789"},
                                "snippet": {
                                    "title": "Duplicate item",
                                    "channelId": "channel456",
                                    "channelTitle": "Channel 456",
                                },
                            },
                        ]
                    },
                )
            ),
        )
        try:
            videos = client.search_videos("malformed fixture")
        finally:
            client.close()
        assert [video.video_id for video in videos] == ["valid456789"]
        assert videos[0].metadata_warnings == (
            "missing_thumbnail",
            "missing_or_invalid_published_at",
        )


def test_youtube_candidate_storage_refreshes_metadata_and_expires() -> None:
    app = create_app(database_url="sqlite:///:memory:")
    factory = app.state.session_factory
    now = datetime.now(timezone.utc)
    video = YouTubeVideo(
        video_id="cand1234567",
        title="Fresh title",
        description="API description",
        channel_id="channel123",
        channel_title="Channel",
        thumbnail_url="https://i.ytimg.com/vi/cand1234567/hqdefault.jpg",
        published_at=now,
        metadata_fetched_at=now,
    )
    try:
        with factory.begin() as session:
            result = save_youtube_candidates(session, [video, video])
            assert result.inserted == 1
            assert result.refreshed == 1
        with factory.begin() as session:
            update_youtube_candidate_review(
                session,
                video.video_id,
                "approved",
                "Reviewed against the actual public video.",
                now,
            )
        refreshed_video = replace(
            video,
            metadata_fetched_at=now + timedelta(minutes=1),
        )
        with factory.begin() as session:
            result = save_youtube_candidates(session, [refreshed_video])
            assert result.inserted == 0
            assert result.refreshed == 1
        with factory() as session:
            candidates = list_youtube_candidates(session, "approved")
            assert len(candidates) == 1
            assert candidates[0].title == "Fresh title"
            assert candidates[0].description is None
            assert candidates[0].review_status == "approved"
            assert candidates[0].review_note == (
                "Reviewed against the actual public video."
            )
        changed_video = replace(
            refreshed_video,
            title="Updated title",
            metadata_fetched_at=now + timedelta(minutes=2),
        )
        with factory.begin() as session:
            save_youtube_candidates(session, [changed_video])
        with factory() as session:
            candidate = session.get(YouTubeDiscoveryCandidate, video.video_id)
            assert candidate is not None
            assert candidate.review_status == "pending"
            assert candidate.reviewed_at is None
            assert candidate.review_note is None
        with factory.begin() as session:
            assert expire_stale_youtube_candidates(
                session,
                now=now + timedelta(days=31),
            ) == 1
        with factory() as session:
            assert session.get(YouTubeDiscoveryCandidate, video.video_id) is None
    finally:
        dispose_session_factory(factory)


def test_candidate_adapter_preserves_synthetic_only_matching_boundary() -> None:
    dataset = get_default_synthetic_dataset()
    creator = dataset.creators[0]
    tutorial = dataset.tutorials[0]
    adapted = adapt_synthetic_tutorial_candidate(
        creator_id=creator.creator_id,
        tutorial_id=tutorial.tutorial_id,
        creator_display_name=creator.display_name,
        tutorial_title=tutorial.title,
        makeup_style_tags=tutorial.makeup_style_tags,
        profile=creator.profile,
        data_source="synthetic",
        is_synthetic=True,
    )
    assert adapted.data_source == "synthetic"
    assert adapted.is_synthetic is True
    with pytest.raises(ValueError, match="only explicitly synthetic"):
        adapt_synthetic_tutorial_candidate(
            creator_id="real-creator",
            tutorial_id="real-tutorial",
            creator_display_name="Not a synthetic profile",
            tutorial_title="Unavailable real profile",
            makeup_style_tags=("natural",),
            profile=creator.profile,
            data_source="editorial",
            is_synthetic=False,
        )
