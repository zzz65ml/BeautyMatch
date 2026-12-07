from __future__ import annotations

import numpy as np
import httpx
import pytest
from starlette.datastructures import UploadFile

from app.analysis.schemas import Landmark
from app.main import create_app
from conftest import textured_png


class FixtureDetector:
    def __init__(self, faces: list[list[Landmark]]) -> None:
        self.faces = faces

    def detect(self, rgb: np.ndarray, width: int, height: int) -> list[list[Landmark]]:
        return self.faces


@pytest.mark.anyio
async def test_analysis_crud_is_scoped_to_signed_browser_session(
    synthetic_landmarks: list[Landmark],
) -> None:
    app = create_app(
        database_url="sqlite:///:memory:",
        detector=FixtureDetector([synthetic_landmarks]),
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as owner:
        missing_consent = await owner.post(
            "/api/v1/analysis/face",
            files={"file": ("sample.png", textured_png(), "image/png")},
        )
        assert missing_consent.status_code == 422
        assert missing_consent.json()["error"]["code"] == "validation_error"

        rejected_consent = await owner.post(
            "/api/v1/analysis/face",
            data={"consent": "false"},
            files={"file": ("sample.png", textured_png(), "image/png")},
        )
        assert rejected_consent.status_code == 400
        assert rejected_consent.json()["error"]["code"] == "request_error"

        invalid_upload = await owner.post(
            "/api/v1/analysis/validate",
            data={"consent": "true"},
            files={"file": ("invalid.png", b"not an image", "image/png")},
        )
        assert invalid_upload.status_code == 400
        assert invalid_upload.json()["error"]["code"] == "invalid_image"

        created = await owner.post(
            "/api/v1/analysis/face",
            data={"consent": "true"},
            files={"file": ("sample.png", textured_png(), "image/png")},
        )
        assert created.status_code == 200
        assert created.headers["cache-control"] == "no-store"
        body = created.json()
        analysis_id = body["id"]
        assert len(body["landmarks"]) == 478
        assert body["landmarks_persisted"] is False
        assert "profile" in body
        initial_palette = body["profile"]["makeup_color_recommendations"]["lipstick"]
        assert len(initial_palette) == 3

        saved = await owner.get(f"/api/v1/analysis/{analysis_id}")
        assert saved.status_code == 200
        assert saved.headers["cache-control"] == "no-store"
        assert "landmarks" not in saved.json()

        corrected = await owner.patch(
            f"/api/v1/analysis/{analysis_id}",
            json={
                "corrections": {
                    "face_shape": "Heart",
                    "right_eye_opening": "Narrow eye opening",
                    "left_eyelid_type": "Monolid",
                    "skin_color_hex": "#C08040",
                    "eye_color_hex": "#A0A020",
                    "hair_color": "Brown",
                }
            },
        )
        assert corrected.status_code == 200
        assert corrected.headers["cache-control"] == "no-store"
        assert corrected.json()["profile"]["categories"]["face_shape"] == "Heart"
        assert corrected.json()["profile"]["categories"]["left_eyelid_type"] == "Monolid"
        assert corrected.json()["profile"]["categories"]["right_eye_opening"] == "Narrow eye opening"
        assert corrected.json()["profile"]["colors"]["skin"]["status"] == "user_corrected"
        assert corrected.json()["profile"]["colors"]["skin"]["lab"] is not None
        assert corrected.json()["profile"]["colors"]["eyes"]["status"] == "user_corrected"
        assert corrected.json()["profile"]["colors"]["hair"]["category"] == "Brown"
        assert corrected.json()["profile"]["feature_availability"][
            "categories.left_eyelid_type"
        ]["source"] == "manual"
        assert corrected.json()["profile"]["feature_availability"][
            "categories.face_shape"
        ]["source"] == "manual"
        assert corrected.json()["profile"]["feature_availability"][
            "categories.face_shape"
        ]["status"] == "available"
        assert corrected.json()["profile"]["feature_availability"][
            "categories.right_eye_opening"
        ]["source"] == "manual"
        assert "skin_color" not in corrected.json()["profile"]["missing_features"]
        assert "eyelid_type" not in corrected.json()["profile"]["missing_features"]
        assert corrected.json()["profile"]["user_corrected_features"][
            "left_eyelid_type"
        ] == "Monolid"
        assert (
            corrected.json()["profile"]["makeup_color_recommendations"]["lipstick"]
            != initial_palette
        )
        assert "colors.eyes.lab" in corrected.json()["profile"][
            "makeup_color_recommendations"
        ]["eyeshadow"][0]["relevant_features"]

        invalid_correction = await owner.patch(
            f"/api/v1/analysis/{analysis_id}",
            json={"corrections": {"face_shape": "attractive"}},
        )
        assert invalid_correction.status_code == 422
        assert invalid_correction.json()["error"]["code"] == "validation_error"
        owner_cookies = owner.cookies

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as other:
        isolated = await other.get(f"/api/v1/analysis/{analysis_id}")
        assert isolated.status_code == 401
        assert isolated.json()["error"]["code"] == "unauthorized"
        cannot_delete = await other.delete(f"/api/v1/analysis/{analysis_id}")
        assert cannot_delete.status_code == 401

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
        cookies=owner_cookies,
    ) as owner:
        deleted = await owner.delete(f"/api/v1/analysis/{analysis_id}")
        assert deleted.status_code == 204
        assert deleted.headers["cache-control"] == "no-store"
        missing = await owner.get(f"/api/v1/analysis/{analysis_id}")
        assert missing.status_code == 404


@pytest.mark.anyio
async def test_uploaded_spooled_file_is_closed_after_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed_states: list[bool] = []
    original_close = UploadFile.close

    async def close_and_record(upload: UploadFile) -> None:
        await original_close(upload)
        closed_states.append(upload.file.closed)

    monkeypatch.setattr(UploadFile, "close", close_and_record)
    app = create_app(database_url="sqlite:///:memory:", detector=FixtureDetector([]))
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/analysis/validate",
            data={"consent": "true"},
            files={"file": ("sample.png", textured_png(), "image/png")},
        )
    assert response.status_code == 422
    assert closed_states
    assert all(closed_states)


@pytest.mark.anyio
async def test_validate_rejects_multiple_faces(
    synthetic_landmarks: list[Landmark],
) -> None:
    app = create_app(
        database_url="sqlite:///:memory:",
        detector=FixtureDetector([synthetic_landmarks, synthetic_landmarks]),
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/analysis/validate",
            data={"consent": "true"},
            files={"file": ("sample.png", textured_png(), "image/png")},
        )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "multiple_faces_detected"


@pytest.mark.anyio
async def test_upload_content_length_is_rejected_before_multipart_parsing() -> None:
    app = create_app(database_url="sqlite:///:memory:", detector=FixtureDetector([]))
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/analysis/validate",
            headers={"content-length": str(11 * 1024 * 1024)},
            content=b"x",
        )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "image_too_large"


@pytest.mark.anyio
async def test_chunked_upload_body_is_capped_without_content_length() -> None:
    app = create_app(database_url="sqlite:///:memory:", detector=FixtureDetector([]))
    transport = httpx.ASGITransport(app=app)

    async def oversized_stream():
        for _ in range(11):
            yield b"x" * (1024 * 1024)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/analysis/validate",
            content=oversized_stream(),
            headers={"content-type": "multipart/form-data; boundary=beautymatch"},
        )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "image_too_large"
