from __future__ import annotations

import math
import os
from pathlib import Path
import re

import httpx
import pytest
from sqlalchemy import delete, text

from app.analysis.landmarks import configured_model_path
from app.analysis.hair import configured_model_path as configured_hair_model_path
from app.main import create_app
from app.storage import FacialAnalysisRecord, dispose_session_factory


REAL_FACE_DIR = Path(
    os.getenv("BEAUTYMATCH_REAL_FACE_DIR", str(Path(__file__).parent / "real_faces"))
)


def _authorized_photo_pairs() -> list[tuple[str, list[Path]]]:
    photos = sorted(
        path
        for path in REAL_FACE_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    ) if REAL_FACE_DIR.is_dir() else []
    by_participant: dict[str, list[Path]] = {}
    for path in photos:
        if "__" not in path.stem:
            continue
        participant, condition = path.stem.split("__", maxsplit=1)
        if participant and condition:
            by_participant.setdefault(participant, []).append(path)
    return [
        (participant, participant_photos)
        for participant, participant_photos in by_participant.items()
        if len(participant_photos) >= 2
    ]


@pytest.mark.integration
@pytest.mark.anyio
async def test_authorized_real_face_flow_and_same_participant_stability() -> None:
    if os.getenv("BEAUTYMATCH_REAL_FACE_CONSENT") != "1":
        pytest.skip(
            "Blocked: add authorized participant photos and set "
            "BEAUTYMATCH_REAL_FACE_CONSENT=1 to confirm permission."
        )
    if not configured_model_path().is_file():
        pytest.skip("Blocked: the actual MediaPipe Face Landmarker model is not installed.")
    pairs = _authorized_photo_pairs()
    if not pairs:
        pytest.skip(
            "Blocked: provide at least two authorized photos named "
            "<participant>__<condition>.jpg in backend/tests/real_faces."
        )
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url or not database_url.startswith("postgresql+psycopg://"):
        pytest.fail(
            "The authorized real-face regression requires TEST_DATABASE_URL to use "
            "the configured PostgreSQL development database."
        )

    _, photo_paths = pairs[0]
    app = create_app(database_url=database_url)
    transport = httpx.ASGITransport(app=app)
    created_ids: list[str] = []
    try:
        engine = app.state.session_factory.kw["bind"]
        assert engine.dialect.name == "postgresql"
        with engine.connect() as connection:
            assert connection.execute(text("SELECT current_database()")).scalar_one() == (
                "beautymatch_dev"
            )
            assert connection.execute(text("SELECT current_user")).scalar_one() == (
                "beautymatch_app"
            )

        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            results: list[dict[str, object]] = []
            for photo_path in photo_paths:
                content_type = {
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".png": "image/png",
                    ".webp": "image/webp",
                }[photo_path.suffix.lower()]
                image_bytes = photo_path.read_bytes()
                validation = await client.post(
                    "/api/v1/analysis/validate",
                    data={"consent": "true"},
                    files={"file": (photo_path.name, image_bytes, content_type)},
                )
                assert validation.status_code == 200, validation.text
                assert validation.json()["face_count"] == 1
                assert validation.json()["detected_landmark_count"] == 478

                response = await client.post(
                    "/api/v1/analysis/face",
                    data={"consent": "true"},
                    files={"file": (photo_path.name, image_bytes, content_type)},
                )
                assert response.status_code == 200, response.text
                result = response.json()
                created_ids.append(result["id"])
                assert len(result["landmarks"]) == 478
                assert result["landmarks_persisted"] is False
                profile = result["profile"]
                assert profile["schema_version"] == "2.0"
                assert profile["feature_availability"]
                for feature_key, availability in profile["feature_availability"].items():
                    assert set(availability) == {
                        "status",
                        "source",
                        "quality",
                        "unit",
                        "valid_range",
                        "normalization",
                        "missing_value_handling",
                        "missing_reason",
                    }, feature_key
                    assert availability["status"] in {
                        "available",
                        "estimated",
                        "unavailable",
                    }
                    assert availability["source"] in {
                        "automatic",
                        "rule_estimate",
                        "manual",
                        "missing",
                    }
                    assert availability["normalization"]
                    assert availability["missing_value_handling"]
                    if availability["status"] == "unavailable":
                        assert availability["missing_reason"], feature_key
                    if (
                        availability["status"] == "estimated"
                        and availability["source"] == "rule_estimate"
                    ):
                        assert availability["quality"] is not None, feature_key
                width = profile["image_quality"]["width"]
                height = profile["image_quality"]["height"]
                for index, landmark in enumerate(result["landmarks"]):
                    assert landmark["index"] == index
                    assert all(
                        math.isfinite(landmark[coordinate])
                        for coordinate in ("x", "y", "z", "pixel_x", "pixel_y")
                    )
                    assert 0 <= landmark["x"] <= 1
                    assert 0 <= landmark["y"] <= 1
                    assert landmark["pixel_x"] == pytest.approx(landmark["x"] * width, abs=1e-3)
                    assert landmark["pixel_y"] == pytest.approx(landmark["y"] * height, abs=1e-3)

                for name in (
                    "face_length_width_ratio",
                    "jaw_width_ratio",
                    "cheekbone_width_ratio",
                    "left_eye_aspect_ratio",
                    "right_eye_aspect_ratio",
                    "eye_spacing_ratio",
                    "eye_corner_angle_degrees",
                    "nose_width_ratio",
                    "nose_length_ratio",
                    "lip_width_ratio",
                ):
                    measurement = profile["geometry"][name]
                    assert measurement["value"] is not None
                    assert math.isfinite(measurement["value"])
                    availability = profile["feature_availability"][f"geometry.{name}"]
                    assert availability["status"] in {"available", "estimated"}
                    assert availability["valid_range"] is not None
                    assert availability["valid_range"][0] <= measurement["value"] <= availability["valid_range"][1]

                for name in (
                    "upper_face_fraction",
                    "middle_face_fraction",
                    "lower_face_fraction",
                    "left_eye_center_x",
                    "right_eye_center_x",
                    "nose_tip_y",
                    "mouth_center_y",
                ):
                    measurement = profile["proportions"][name]
                    assert measurement["value"] is not None
                    assert math.isfinite(measurement["value"])
                    assert 0 <= measurement["value"] <= 1

                assert profile["categories"]["face_shape"]
                assert profile["categories"]["chin_geometry"]
                assert profile["categories"]["left_eye_shape"] in {"Unknown", "Uncertain"}
                assert profile["categories"]["right_eye_shape"] in {"Unknown", "Uncertain"}
                assert profile["categories"]["left_eyelid_type"] == "Unconfirmed"
                assert profile["categories"]["right_eyelid_type"] == "Unconfirmed"

                for color_name in ("skin", "eyes"):
                    color = profile["colors"][color_name]
                    assert color["status"] == "estimated"
                    assert len(color["rgb"]) == 3
                    assert re.fullmatch(r"#[0-9A-F]{6}", color["hex"])
                    assert len(color["lab"]) == 3

                hair = profile["colors"]["hair"]
                assert hair["status"] in {"estimated", "unknown"}
                if hair["status"] == "estimated":
                    assert len(hair["rgb"]) == 3
                    assert re.fullmatch(r"#[0-9A-F]{6}", hair["hex"])
                    assert len(hair["lab"]) == 3
                if not configured_hair_model_path().is_file():
                    assert hair["status"] == "unknown"

                for category in (
                    "face_shape",
                    "chin_geometry",
                    "left_eye_shape",
                    "right_eye_shape",
                    "left_eye_opening",
                    "right_eye_opening",
                ):
                    assert profile["categories"][category] in {
                        "Oval",
                        "Round",
                        "Square",
                        "Heart",
                        "Oblong",
                        "Narrow eye opening",
                        "Average eye opening",
                        "Round eye opening",
                        "Unknown",
                        "Uncertain",
                        "Narrow chin",
                        "Broad chin",
                        "Rounded/average chin",
                    }

                suggestions = profile["makeup_color_recommendations"]
                for key in ("lipstick", "blush", "eyeshadow"):
                    assert len(suggestions[key]) == 3
                    assert all(
                        item["name"] and item["name_zh"] and item["hex"]
                        and item["reason"] and item["reason_zh"]
                        and item["relevant_features"]
                        for item in suggestions[key]
                    )

                saved = await client.get(f"/api/v1/analysis/{result['id']}")
                assert saved.status_code == 200
                assert "landmarks" not in saved.json()
                with app.state.session_factory() as session:
                    stored = session.get(FacialAnalysisRecord, result["id"])
                    assert stored is not None
                    assert stored.profile_json["schema_version"] == "2.0"
                    assert stored.owner_session_id
                    assert "landmarks" not in stored.profile_json
                results.append(result)

            first_profile = results[0]["profile"]
            second_profile = results[1]["profile"]
            geometry_keys = (
                "face_length_width_ratio",
                "jaw_width_ratio",
                "left_eye_aspect_ratio",
                "right_eye_aspect_ratio",
                "eye_spacing_ratio",
                "eye_corner_angle_degrees",
                "nose_width_ratio",
                "lip_width_ratio",
            )
            proportion_keys = (
                "upper_face_fraction",
                "middle_face_fraction",
                "lower_face_fraction",
                "left_eye_center_x",
                "right_eye_center_x",
                "nose_tip_y",
                "mouth_center_y",
            )
            geometry_deltas = {
                name: abs(
                    first_profile["geometry"][name]["value"]
                    - second_profile["geometry"][name]["value"]
                )
                for name in geometry_keys
            }
            proportion_deltas = {
                name: abs(
                    first_profile["proportions"][name]["value"]
                    - second_profile["proportions"][name]["value"]
                )
                for name in proportion_keys
            }
            color_comparison: dict[str, object] = {}
            for name in ("skin", "eyes", "hair"):
                first_color = first_profile["colors"][name]
                second_color = second_profile["colors"][name]
                if first_color["lab"] is not None and second_color["lab"] is not None:
                    color_comparison[name] = {
                        "delta_e_lab": round(
                            math.dist(first_color["lab"], second_color["lab"]), 2
                        ),
                        "category_consistent": first_color["category"]
                        == second_color["category"],
                        "availability": [
                            first_color["status"],
                            second_color["status"],
                        ],
                    }
                else:
                    color_comparison[name] = {
                        "delta_e_lab": None,
                        "category_consistent": first_color["category"]
                        == second_color["category"],
                        "availability": [
                            first_color["status"],
                            second_color["status"],
                        ],
                    }
            categories = (
                "face_shape",
                "chin_geometry",
                "left_eye_shape",
                "right_eye_shape",
                "left_eye_opening",
                "right_eye_opening",
                "left_eyelid_type",
                "right_eyelid_type",
            )
            category_consistency = {
                name: first_profile["categories"][name]
                == second_profile["categories"][name]
                for name in categories
            }
            print(
                "Anonymized two-condition observation (deltas only; not an accuracy claim):\n"
                f"geometry absolute deltas={geometry_deltas}\n"
                f"proportion absolute deltas={proportion_deltas}\n"
                f"color comparison (CIELAB Euclidean Delta E)={color_comparison}\n"
                f"category consistency={category_consistency}"
            )

            analysis_id = created_ids[0]
            correction = await client.patch(
                f"/api/v1/analysis/{analysis_id}",
                json={
                    "corrections": {
                        "left_eyelid_type": "Double eyelid",
                        "skin_color_hex": "#A87868",
                    }
                },
            )
            assert correction.status_code == 200
            corrected_profile = correction.json()["profile"]
            assert corrected_profile["categories"]["left_eyelid_type"] == "Double eyelid"
            assert corrected_profile["colors"]["skin"]["source"] == "manual"
            assert corrected_profile["makeup_color_recommendations"]["lipstick"]

            persisted = await client.get(f"/api/v1/analysis/{analysis_id}")
            assert persisted.status_code == 200
            assert persisted.json()["profile"]["user_corrected_features"][
                "left_eyelid_type"
            ] == "Double eyelid"

            for created_id in created_ids:
                deleted = await client.delete(f"/api/v1/analysis/{created_id}")
                assert deleted.status_code == 204
                assert (await client.get(f"/api/v1/analysis/{created_id}")).status_code == 404
    finally:
        try:
            if created_ids:
                with app.state.session_factory.begin() as session:
                    session.execute(
                        delete(FacialAnalysisRecord).where(
                            FacialAnalysisRecord.id.in_(created_ids)
                        )
                    )
        finally:
            app.state.analysis_service.close()
            dispose_session_factory(app.state.session_factory)
