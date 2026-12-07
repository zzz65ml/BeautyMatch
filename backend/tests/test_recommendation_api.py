from __future__ import annotations

import httpx
import numpy as np
import pytest

from app.analysis.schemas import Landmark
from app.main import create_app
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
        if rgb.shape[:2] != (height, width) or width <= 0 or height <= 0:
            raise ValueError("Fixture detector received inconsistent image dimensions.")
        return self.faces


@pytest.mark.anyio
async def test_recommendation_routes_expose_styles_and_only_synthetic_demo_records() -> None:
    app = create_app(database_url="sqlite:///:memory:", detector=FixtureDetector([]))
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        styles = await client.get("/api/v1/recommendations/styles")
        demo = await client.get("/api/v1/recommendations/demo-candidates")

    assert styles.status_code == 200
    assert styles.json()["styles"] == ["natural", "neutral", "party", "cute"]
    assert styles.json()["config_version"] == "matching-experimental-v1"
    assert demo.status_code == 200
    assert demo.json()["data_source"] == "synthetic"
    assert demo.json()["creator_count"] == 20
    assert demo.json()["tutorial_count"] == 100
    assert all(
        tutorial["is_synthetic"] and tutorial["data_source"] == "synthetic"
        for tutorial in demo.json()["tutorials"]
    )
    assert all("profile" not in tutorial for tutorial in demo.json()["tutorials"])


@pytest.mark.anyio
async def test_matching_uses_only_owned_schema_two_analysis_and_returns_scored_results(
    synthetic_landmarks: list[Landmark],
) -> None:
    app = create_app(
        database_url="sqlite:///:memory:",
        detector=FixtureDetector([synthetic_landmarks]),
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as owner:
        unauthenticated = await owner.post(
            "/api/v1/recommendations/match",
            json={
                "analysis_id": "00000000-0000-4000-8000-000000000001",
                "selected_style": "natural",
            },
        )
        assert unauthenticated.status_code == 401

        created = await owner.post(
            "/api/v1/analysis/face",
            data={"consent": "true"},
            files={"file": ("sample.png", textured_png(), "image/png")},
        )
        assert created.status_code == 200
        analysis_id = created.json()["id"]

        corrected = await owner.patch(
            f"/api/v1/analysis/{analysis_id}",
            json={"corrections": {"skin_color_hex": "#C08040"}},
        )
        assert corrected.status_code == 200
        assert corrected.json()["profile"]["feature_availability"]["colors.skin"][
            "source"
        ] == "manual"

        matched = await owner.post(
            "/api/v1/recommendations/match",
            json={"analysis_id": analysis_id, "selected_style": "natural"},
        )
        assert matched.status_code == 200
        assert matched.headers["cache-control"] == "no-store"
        result = matched.json()
        assert result["analysis_id"] == analysis_id
        assert result["profile_schema_version"] == "2.0"
        assert result["selected_style"] == "natural"
        assert result["config_version"] == "matching-experimental-v1"
        assert 0 < result["eligible_candidate_count"] <= 100
        assert len(result["recommendations"]) <= 5
        assert result["recommendations"]
        assert all(
            recommendation["is_synthetic"]
            and recommendation["data_source"] == "synthetic"
            for recommendation in result["recommendations"]
        )
        assert all(
            0 <= recommendation["overall_matching_score"] <= 1
            for recommendation in result["recommendations"]
        )
        assert any(
            match["identifier"] == "colors.skin" and match["user_source"] == "manual"
            for recommendation in result["recommendations"]
            for match in recommendation["feature_matches"]
        )

        invalid_style = await owner.post(
            "/api/v1/recommendations/match",
            json={"analysis_id": analysis_id, "selected_style": "glam"},
        )
        assert invalid_style.status_code == 422
        assert invalid_style.json()["error"]["code"] == "validation_error"

        supplied_profile = await owner.post(
            "/api/v1/recommendations/match",
            json={
                "analysis_id": analysis_id,
                "selected_style": "natural",
                "profile": {"schema_version": "2.0"},
            },
        )
        assert supplied_profile.status_code == 422

        owner_cookies = owner.cookies

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as other:
        inaccessible = await other.post(
            "/api/v1/recommendations/match",
            json={"analysis_id": analysis_id, "selected_style": "natural"},
        )
        assert inaccessible.status_code == 401
        assert inaccessible.json()["error"]["code"] == "unauthorized"

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
        cookies=owner_cookies,
    ) as owner:
        missing = await owner.post(
            "/api/v1/recommendations/match",
            json={
                "analysis_id": "00000000-0000-4000-8000-000000000002",
                "selected_style": "natural",
            },
        )
        assert missing.status_code == 404
