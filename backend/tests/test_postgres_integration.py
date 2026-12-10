from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import numpy as np
import pytest
from sqlalchemy import create_engine

from app.analysis.schemas import Landmark
from app.catalog.importing import import_catalog_payload, revoke_authorization
from app.catalog.models import (
    Creator,
    CreatorAuthorization,
    CreatorAuthorizationScope,
    Product,
    ShoppingLink,
    Tutorial,
    TutorialMakeupStyle,
    YouTubeDiscoveryCandidate,
)
from app.catalog.schemas import CatalogImportPayload
from app.catalog.youtube_discovery import (
    list_youtube_candidates,
    save_youtube_candidates,
    update_youtube_candidate_review,
)
from app.catalog.youtube import YouTubeVideo
from app.main import create_app
from app.storage import dispose_session_factory
from conftest import textured_png


class FixtureDetector:
    def __init__(self, landmarks: list[Landmark]) -> None:
        self.landmarks = landmarks

    def detect(
        self,
        rgb: np.ndarray,
        width: int,
        height: int,
    ) -> list[list[Landmark]]:
        return [self.landmarks]


@pytest.mark.postgresql
@pytest.mark.anyio
async def test_fastapi_persists_and_deletes_analysis_in_postgresql(
    synthetic_landmarks: list[Landmark],
) -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set TEST_DATABASE_URL to a migrated local PostgreSQL database.")
    if not database_url.startswith("postgresql+psycopg://"):
        pytest.fail("TEST_DATABASE_URL must use the postgresql+psycopg driver.")

    verification_engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with verification_engine.connect() as connection:
            version_number = int(
                connection.exec_driver_sql("SHOW server_version_num").scalar_one()
            )
            database_name = connection.exec_driver_sql(
                "SELECT current_database()"
            ).scalar_one()
            role_name = connection.exec_driver_sql(
                "SELECT current_user"
            ).scalar_one()
        assert version_number >= 100000
        assert database_name == "beautymatch_dev"
        assert role_name == "beautymatch_app"
    finally:
        verification_engine.dispose()

    app = create_app(
        database_url=database_url,
        detector=FixtureDetector(synthetic_landmarks),
    )
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            created = await client.post(
                "/api/v1/analysis/face",
                data={"consent": "true"},
                files={"file": ("sample.png", textured_png(), "image/png")},
            )
            assert created.status_code == 200
            analysis_id = created.json()["id"]

            retrieved = await client.get(f"/api/v1/analysis/{analysis_id}")
            assert retrieved.status_code == 200
            assert retrieved.json()["id"] == analysis_id

            deleted = await client.delete(f"/api/v1/analysis/{analysis_id}")
            assert deleted.status_code == 204
            assert (
                await client.get(f"/api/v1/analysis/{analysis_id}")
            ).status_code == 404
    finally:
        dispose_session_factory(app.state.session_factory)


@pytest.mark.postgresql
@pytest.mark.anyio
async def test_postgresql_catalog_scopes_import_and_outbound_links() -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set TEST_DATABASE_URL to a migrated local PostgreSQL database.")
    app = create_app(database_url=database_url)
    factory = app.state.session_factory
    creator_id = uuid4()
    tutorial_id = uuid4()
    product_id = uuid4()
    shopping_link_id = uuid4()
    authorization_id: str | None = None
    now = datetime.now(timezone.utc)
    payload = CatalogImportPayload.model_validate(
        {
            "creators": [
                {
                    "id": str(creator_id),
                    "display_name": "PostgreSQL Integration Fixture",
                    "locale": "en",
                    "status": "published",
                    "data_source": "editorial",
                    "authorization": {
                        "evidence_reference": "integration-test-only",
                        "scopes": ["directory_listing", "tutorial_listing"],
                        "granted_at": now.isoformat(),
                        "expires_at": (now + timedelta(days=1)).isoformat(),
                    },
                }
            ],
            "tutorials": [
                {
                    "id": str(tutorial_id),
                    "creator_id": str(creator_id),
                    "provider": "youtube",
                    "provider_video_id": "integration01",
                    "title": "PostgreSQL Integration Tutorial",
                    "locale": "en",
                    "canonical_url": (
                        "https://www.youtube.com/watch?v=integration01"
                    ),
                    "makeup_style_tags": ["natural"],
                    "status": "published",
                    "data_source": "editorial",
                    "verified_at": now.isoformat(),
                }
            ],
            "products": [
                {
                    "id": str(product_id),
                    "brand": "Integration Fixture",
                    "name": "Sample Product",
                    "category": "lipstick",
                    "locale": "en",
                    "status": "published",
                    "data_source": "editorial",
                    "source_url": "https://example.com/product",
                    "shopping_links": [
                        {
                            "id": str(shopping_link_id),
                            "merchant": "Example Merchant",
                            "url": "https://shop.example.com/product",
                            "region": "US",
                            "last_checked_at": now.isoformat(),
                        }
                    ],
                    "reference_prices": [
                        {
                            "amount": "19.99",
                            "currency": "USD",
                            "source_name": "Integration fixture price",
                            "source_url": "https://example.com/product/price",
                            "observed_at": now.isoformat(),
                        }
                    ],
                }
            ],
        }
    )
    try:
        with factory.begin() as session:
            import_catalog_payload(session, payload)
            authorization_id = session.query(CreatorAuthorization.id).filter_by(
                creator_id=str(creator_id)
            ).scalar()

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            creators = await client.get("/api/v1/catalog/creators")
            tutorials = await client.get(
                "/api/v1/catalog/tutorials?makeup_style=natural"
            )
            products = await client.get("/api/v1/catalog/products?category=lipstick")
        assert creators.status_code == 200
        assert any(item["id"] == str(creator_id) for item in creators.json()["items"])
        assert tutorials.status_code == 200
        assert any(item["id"] == str(tutorial_id) for item in tutorials.json()["items"])
        assert products.status_code == 200
        listed_product = next(
            item for item in products.json()["items"] if item["id"] == str(product_id)
        )
        assert listed_product["shopping_links"][0]["url"] == (
            "https://shop.example.com/product"
        )
        assert listed_product["shopping_links"][0]["last_checked_at"] is not None
        assert listed_product["reference_prices"][0]["amount"] == "19.99"
        assert listed_product["reference_prices"][0]["currency"] == "USD"

        with factory.begin() as session:
            assert authorization_id is not None
            revoke_authorization(
                session,
                authorization_id,
                "PostgreSQL integration test cleanup.",
            )
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            creators_after_revoke = await client.get("/api/v1/catalog/creators")
            tutorials_after_revoke = await client.get("/api/v1/catalog/tutorials")
        assert all(
            item["id"] != str(creator_id)
            for item in creators_after_revoke.json()["items"]
        )
        assert all(
            item["id"] != str(tutorial_id)
            for item in tutorials_after_revoke.json()["items"]
        )
    finally:
        with factory.begin() as session:
            session.query(TutorialMakeupStyle).filter_by(
                tutorial_id=str(tutorial_id)
            ).delete()
            session.query(Tutorial).filter_by(id=str(tutorial_id)).delete()
            session.query(CreatorAuthorizationScope).filter(
                CreatorAuthorizationScope.authorization_id.in_(
                    session.query(CreatorAuthorization.id).filter_by(
                        creator_id=str(creator_id)
                    )
                )
            ).delete(synchronize_session=False)
            session.query(CreatorAuthorization).filter_by(
                creator_id=str(creator_id)
            ).delete()
            session.query(Creator).filter_by(id=str(creator_id)).delete()
            session.query(ShoppingLink).filter_by(
                id=str(shopping_link_id)
            ).delete()
            session.query(Product).filter_by(id=str(product_id)).delete()
        dispose_session_factory(factory)


@pytest.mark.postgresql
def test_postgresql_youtube_discovery_candidate_persistence() -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set TEST_DATABASE_URL to a migrated local PostgreSQL database.")
    if not database_url.startswith("postgresql+psycopg://"):
        pytest.fail("TEST_DATABASE_URL must use the postgresql+psycopg driver.")

    video_id = f"bmtest{uuid4().hex[:5]}"
    fetched_at = datetime.now(timezone.utc)
    video = YouTubeVideo(
        video_id=video_id,
        title="PostgreSQL discovery fixture",
        description="Test-only metadata.",
        channel_id="test-channel",
        channel_title="Integration Fixture",
        thumbnail_url=None,
        published_at=fetched_at,
        metadata_fetched_at=fetched_at,
        metadata_warnings=("missing_thumbnail",),
    )
    app = create_app(database_url=database_url)
    factory = app.state.session_factory
    try:
        with factory.begin() as session:
            result = save_youtube_candidates(session, [video])
            assert result.inserted == 1
            assert result.refreshed == 0
        with factory.begin() as session:
            update_youtube_candidate_review(
                session,
                video_id,
                "approved",
                "Integration test review.",
            )
        with factory() as session:
            candidates = list_youtube_candidates(session, "approved")
            candidate = next(item for item in candidates if item.video_id == video_id)
            assert candidate.title == video.title
            assert candidate.review_status == "approved"
            assert candidate.review_note == "Integration test review."
        with factory.begin() as session:
            candidate = session.get(YouTubeDiscoveryCandidate, video_id)
            if candidate is not None:
                session.delete(candidate)
    finally:
        dispose_session_factory(factory)
