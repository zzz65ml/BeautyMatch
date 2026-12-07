from __future__ import annotations

import json
import os
from pathlib import Path
from threading import Lock

import mediapipe as mp
import numpy as np

from app.analysis.errors import AnalysisError
from app.analysis.schemas import Landmark


RULES_PATH = Path(__file__).with_name("rules.json")
RULES = json.loads(RULES_PATH.read_text(encoding="utf-8"))
DEFAULT_MODEL_PATH = Path(__file__).parents[2] / "models" / "face_landmarker.task"
MODEL_NAME = "MediaPipe Face Landmarker float16/1"


def configured_model_path() -> Path:
    return Path(os.getenv("FACE_LANDMARKER_MODEL_PATH", str(DEFAULT_MODEL_PATH))).expanduser()


class MediaPipeLandmarker:
    def __init__(self, model_path: Path | None = None) -> None:
        self.model_path = model_path or configured_model_path()
        self._task: mp.tasks.vision.FaceLandmarker | None = None
        self._lock = Lock()

    def _get_task(self) -> mp.tasks.vision.FaceLandmarker:
        if self._task is None:
            if not self.model_path.is_file():
                raise AnalysisError(
                    "model_not_configured",
                    "The MediaPipe face model is missing. Run backend/scripts/download_face_model.py.",
                    503,
                )
            if self.model_path.stat().st_size < 1_000_000:
                raise AnalysisError(
                    "model_invalid",
                    "The configured MediaPipe model file is incomplete or invalid.",
                    503,
                )
            options = mp.tasks.vision.FaceLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(
                    model_asset_path=str(self.model_path.resolve())
                ),
                running_mode=mp.tasks.vision.RunningMode.IMAGE,
                num_faces=RULES["landmarks"]["max_faces"],
                min_face_detection_confidence=RULES["landmarks"][
                    "min_face_detection_confidence"
                ],
                min_face_presence_confidence=RULES["landmarks"][
                    "min_face_presence_confidence"
                ],
            )
            try:
                self._task = mp.tasks.vision.FaceLandmarker.create_from_options(options)
            except (ValueError, RuntimeError) as exc:
                raise AnalysisError(
                    "model_initialization_failed",
                    "MediaPipe could not initialize the configured model file.",
                    503,
                ) from exc
        return self._task

    def detect(
        self, rgb: np.ndarray, width: int, height: int
    ) -> list[list[Landmark]]:
        image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=np.ascontiguousarray(rgb),
        )
        with self._lock:
            result = self._get_task().detect(image)

        faces: list[list[Landmark]] = []
        expected_count = RULES["landmarks"]["expected_count"]
        for face in result.face_landmarks:
            if len(face) != expected_count:
                raise AnalysisError(
                    "model_landmark_schema_mismatch",
                    f"The configured MediaPipe model returned {len(face)} points; "
                    f"{expected_count} are required by this feature schema.",
                    503,
                )
            faces.append(
                [
                    Landmark(
                        index=index,
                        x=float(point.x),
                        y=float(point.y),
                        z=float(point.z),
                        pixel_x=float(point.x * width),
                        pixel_y=float(point.y * height),
                    )
                    for index, point in enumerate(face)
                ]
            )
        return faces

    def close(self) -> None:
        with self._lock:
            if self._task is not None:
                self._task.close()
                self._task = None
