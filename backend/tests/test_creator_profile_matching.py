from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import numpy as np
import pytest
from pydantic import ValidationError
from sqlalchemy import delete, select

from app.analysis.schemas import Landmark
from app.catalog.candidate_adapter import creator_submitted_tutorial_candidates
from app.catalog.importing import import_catalog_payload, revoke_authorization
from app.catalog.models import (
    Creator,
    CreatorAuthorization,
    CreatorAuthorizationScope,
    Tutorial,
    YouTubeDiscoveryCandidate,
)
from app.catalog.schemas import CatalogImportPayload
from app.main import create_app
from app.recommendations.synthetic_dataset import get_default_synthetic_dataset
from app.storage import dispose_session_factory
from conftest import textured_png


class FixtureDetector:
    def __init__(self, faces: list[list[Landmark]]) -> None:
        self.faces = faces

    def detect(
        self,
        rgb: np.ndarray,
        width: int,
        height: int,
    ) -> list[list[Landmark]]:
        return self.faces


def _creator_tutorial_payload(
    *,
    profile: dict[str, object] | None = None,
    scopes: list[str] | None = None,
    expires_at: datetime | None = None,
) -> CatalogImportPayload:
    now = datetime.now(timezone.utc)
    creator_id = uuid4()
    return CatalogImportPayload.model_validate(
        {
            "creators": [
                {
                    "id": str(creator_id),
                    "display_name": "Creator Profile Test Fixture",
                    "locale": "en",
                    "status": "published",
                    "data_source": "creator_submitted",
                    "feature_profile": profile,
                    "authorization": {
                        "evidence_reference": "local-test-consent",
                        "scopes": scopes or [
                            "directory_listing",
                            "tutorial_listing",
                            "feature_profile",
                        ],
                        "granted_at": (now - timedelta(minutes=1)).isoformat(),
                        "expires_at": (
                            expires_at or now + timedelta(days=1)
                        ).isoformat(),
                    },
                }
            ],
            "tutorials": [
                {
                    "id": str(uuid4()),
                    "creator_id": str(creator_id),
                    "provider": "manual",
                    "title": "Creator Profile Test Tutorial",
                    "locale": "en",
                    "canonical_url": "https://example.com/tutorial",
                    "makeup_style_tags": ["natural"],
                    "status": "published",
                    "data_source": "creator_submitted",
                    "verified_at": now.isoformat(),
                }
            ],
        }
    )


def _profile_json() -> dict[str, object]:
    profile = get_default_synthetic_dataset().creators[0].profile
    return profile.model_dump(mode="json")


def test_creator_profile_import_requires_schema_and_matching_authorization() -> None:
    profile = _profile_json()
    valid_payload = _creator_tutorial_payload(profile=profile)
    assert valid_payload.creators[0].feature_profile is not None
    assert valid_payload.creators[0].feature_profile.schema_version == "2.0"

    with pytest.raises(ValidationError, match="feature_profile authorization"):
        _creator_tutorial_payload(
            profile=profile,
            scopes=["directory_listing", "tutorial_listing"],
        )

    payload = _creator_tutorial_payload(profile=profile).model_dump(mode="json")
    payload["creators"][0]["data_source"] = "editorial"
    with pytest.raises(ValidationError, match="creator-submitted"):
        CatalogImportPayload.model_validate(payload)

    profile["schema_version"] = "1.0"
    with pytest.raises(ValidationError, match="schema version 2.0"):
        _creator_tutorial_payload(profile=profile)


def test_candidate_loader_requires_one_current_grant_with_all_required_scopes() -> None:
    app = create_app(database_url="sqlite:///:memory:")
    factory = app.state.session_factory
    try:
        with factory.begin() as session:
            import_catalog_payload(
                session,
                _creator_tutorial_payload(profile=_profile_json()),
            )
        with factory() as session:
            candidates = creator_submitted_tutorial_candidates(session)
        assert len(candidates) == 1
        assert candidates[0].data_source == "creator_submitted"
        assert not candidates[0].is_synthetic
        assert candidates[0].makeup_style_tags == ("natural",)

        with factory.begin() as session:
            session.add(
                YouTubeDiscoveryCandidate(
                    video_id="discovery-candidate-1",
                    title="Unreviewed discovery result",
                    channel_id="channel-1",
                    channel_title="Discovery channel",
                    thumbnail_url=None,
                    published_at=None,
                    metadata_fetched_at=datetime.now(timezone.utc),
                    review_status="pending",
                )
            )
            authorization = session.query(CreatorAuthorization).one()
            authorization.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        with factory() as session:
            assert creator_submitted_tutorial_candidates(session) == []

        with factory.begin() as session:
            authorization = session.query(CreatorAuthorization).one()
            authorization.expires_at = datetime.now(timezone.utc) + timedelta(days=1)
            revoke_authorization(session, authorization.id, "Test revocation.")
            split_scopes = (
                "directory_listing",
                "tutorial_listing",
                "feature_profile",
            )
            for scope in split_scopes:
                grant = CreatorAuthorization(
                    id=str(uuid4()),
                    creator_id=authorization.creator_id,
                    status="active",
                    evidence_reference="separate-test-grant",
                    granted_at=datetime.now(timezone.utc) - timedelta(minutes=1),
                    expires_at=datetime.now(timezone.utc) + timedelta(days=1),
                )
                session.add(grant)
                session.flush()
                session.add(
                    CreatorAuthorizationScope(
                        authorization_id=grant.id,
                        scope=scope,
                    )
                )
        with factory() as session:
            assert creator_submitted_tutorial_candidates(session) == []
    finally:
        dispose_session_factory(factory)


@pytest.mark.anyio
async def test_real_mode_matches_only_authorized_creator_profiles_and_keeps_profiles_private(
    synthetic_landmarks: list[Landmark],
) -> None:
    app = create_app(
        database_url="sqlite:///:memory:",
        detector=FixtureDetector([synthetic_landmarks]),
    )
    factory = app.state.session_factory
    transport = httpx.ASGITransport(app=app)
    try:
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
            payload = _creator_tutorial_payload(
                profile=created.json()["profile"],
            )
            with factory.begin() as session:
                import_catalog_payload(session, payload)

            creator_catalog = await client.get("/api/v1/catalog/creators")
            assert creator_catalog.status_code == 200
            creator_json = creator_catalog.json()["items"][0]
            assert "feature_profile" not in creator_json
            assert "feature_profile_json" not in creator_json

            matched = await client.post(
                "/api/v1/recommendations/match",
                json={
                    "analysis_id": analysis_id,
                    "selected_style": "natural",
                    "candidate_mode": "creator_submitted",
                },
            )
            assert matched.status_code == 200
            result = matched.json()
            assert result["candidate_mode"] == "creator_submitted"
            assert result["eligible_candidate_count"] == 1
            assert result["recommendations"][0]["data_source"] == (
                "creator_submitted"
            )
            assert result["recommendations"][0]["is_synthetic"] is False
            assert result["recommendations"][0]["tutorial_id"] == str(
                payload.tutorials[0].id
            )

            synthetic = await client.post(
                "/api/v1/recommendations/match",
                json={
                    "analysis_id": analysis_id,
                    "selected_style": "natural",
                },
            )
            assert synthetic.status_code == 200
            assert synthetic.json()["candidate_mode"] == "synthetic"
            assert all(
                item["data_source"] == "synthetic"
                for item in synthetic.json()["recommendations"]
            )
    finally:
        dispose_session_factory(factory)


@pytest.mark.postgresql
def test_postgresql_persists_and_loads_creator_profiles_only_with_authorization() -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set TEST_DATABASE_URL to a migrated local PostgreSQL database.")
    if not database_url.startswith("postgresql+psycopg://"):
        pytest.fail("TEST_DATABASE_URL must use the postgresql+psycopg driver.")

    app = create_app(database_url=database_url)
    factory = app.state.session_factory
    payload = _creator_tutorial_payload(profile=_profile_json())
    creator_id = str(payload.creators[0].id)
    try:
        with factory.begin() as session:
            import_catalog_payload(session, payload)

        with factory() as session:
            stored_profile = session.scalar(
                select(Creator.feature_profile_json).where(Creator.id == creator_id)
            )
            candidates = creator_submitted_tutorial_candidates(session)
        assert stored_profile is not None
        assert stored_profile["schema_version"] == "2.0"
        assert len(candidates) == 1
        assert candidates[0].creator_id == creator_id
        assert candidates[0].data_source == "creator_submitted"

        with factory.begin() as session:
            authorization = session.query(CreatorAuthorization).filter_by(
                creator_id=creator_id
            ).one()
            revoke_authorization(session, authorization.id, "Integration test revoke.")
        with factory() as session:
            assert creator_submitted_tutorial_candidates(session) == []
    finally:
        with factory.begin() as session:
            session.execute(
                delete(Tutorial).where(Tutorial.creator_id == creator_id)
            )
            session.execute(
                delete(CreatorAuthorizationScope).where(
                    CreatorAuthorizationScope.authorization_id.in_(
                        select(CreatorAuthorization.id).where(
                            CreatorAuthorization.creator_id == creator_id
                        )
                    )
                )
            )
            session.execute(
                delete(CreatorAuthorization).where(
                    CreatorAuthorization.creator_id == creator_id
                )
            )
            session.execute(delete(Creator).where(Creator.id == creator_id))
        dispose_session_factory(factory)
