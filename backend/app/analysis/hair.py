from __future__ import annotations

import os
from pathlib import Path
from threading import Lock

import cv2
import mediapipe as mp
import numpy as np

from app.analysis.errors import AnalysisError
from app.analysis.schemas import ColorEstimate, Landmark


DEFAULT_MODEL_PATH = Path(__file__).parents[2] / "models" / "hair_segmenter.tflite"
MASK_CONFIDENCE_MIN = 0.55
MIN_VALID_PIXELS = 40
MAX_LAB_LUMINANCE = 94.0
MIN_LAB_LUMINANCE = 12.0


def configured_model_path() -> Path:
    return Path(os.getenv("HAIR_SEGMENTER_MODEL_PATH", str(DEFAULT_MODEL_PATH))).expanduser()


class MediaPipeHairSegmenter:
    def __init__(self, model_path: Path | None = None) -> None:
        self.model_path = model_path or configured_model_path()
        self._task: mp.tasks.vision.ImageSegmenter | None = None
        self._lock = Lock()

    def estimate(self, rgb: np.ndarray, points: list[Landmark]) -> ColorEstimate:
        if not self.model_path.is_file():
            return _unknown_hair(
                "Hair segmentation model is not installed; choose a hair color manually."
            )
        if not 100_000 <= self.model_path.stat().st_size <= 10 * 1024 * 1024:
            raise AnalysisError(
                "hair_model_invalid",
                "The configured hair segmentation model is incomplete or invalid.",
                503,
            )
        image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=np.ascontiguousarray(rgb),
        )
        with self._lock:
            task = self._get_task()
            result = task.segment(image)

        if result.category_mask is None or len(result.confidence_masks) < 2:
            raise AnalysisError(
                "hair_model_output_invalid",
                "The configured hair model did not return the required category and confidence masks.",
                503,
            )
        category_mask = np.squeeze(result.category_mask.numpy_view())
        hair_confidence = np.squeeze(result.confidence_masks[1].numpy_view())
        if category_mask.ndim != 2 or hair_confidence.ndim != 2:
            raise AnalysisError(
                "hair_model_output_invalid",
                "The configured hair model returned a mask with an unsupported shape.",
                503,
            )
        if category_mask.shape != rgb.shape[:2]:
            category_mask = cv2.resize(
                category_mask,
                (rgb.shape[1], rgb.shape[0]),
                interpolation=cv2.INTER_NEAREST,
            )
        if hair_confidence.shape != rgb.shape[:2]:
            hair_confidence = cv2.resize(
                hair_confidence,
                (rgb.shape[1], rgb.shape[0]),
                interpolation=cv2.INTER_LINEAR,
            )

        confidence = np.asarray(hair_confidence, dtype=np.float32)
        mask = (category_mask == 1) & (confidence >= MASK_CONFIDENCE_MIN)
        face_mask = np.zeros(rgb.shape[:2], dtype=np.uint8)
        outline = np.asarray(
            [
                [int(round(points[index].pixel_x)), int(round(points[index].pixel_y))]
                for index in (
                    10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
                    397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
                    172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109,
                )
            ],
            dtype=np.int32,
        )
        cv2.fillPoly(face_mask, [outline], 255)
        mask &= face_mask == 0
        kernel_size = 3
        mask = cv2.erode(
            mask.astype(np.uint8),
            np.ones((kernel_size, kernel_size), dtype=np.uint8),
            iterations=1,
        ).astype(bool)
        valid_pixels = rgb[mask]
        if len(valid_pixels) < MIN_VALID_PIXELS:
            return _unknown_hair(
                "The hair mask contained too few usable pixels; a manual selection is available."
            )
        return _estimate_mask_color(valid_pixels, confidence[mask])

    def _get_task(self) -> mp.tasks.vision.ImageSegmenter:
        if self._task is None:
            options = mp.tasks.vision.ImageSegmenterOptions(
                base_options=mp.tasks.BaseOptions(
                    model_asset_path=str(self.model_path.resolve())
                ),
                running_mode=mp.tasks.vision.RunningMode.IMAGE,
                output_category_mask=True,
                output_confidence_masks=True,
            )
            try:
                self._task = mp.tasks.vision.ImageSegmenter.create_from_options(options)
            except (ValueError, RuntimeError) as exc:
                raise AnalysisError(
                    "hair_model_initialization_failed",
                    "MediaPipe could not initialize the configured hair segmentation model.",
                    503,
                ) from exc
        return self._task

    def close(self) -> None:
        with self._lock:
            if self._task is not None:
                self._task.close()
                self._task = None


def _estimate_mask_color(
    pixels: np.ndarray,
    segmentation_confidence: np.ndarray,
) -> ColorEstimate:
    lab_pixels = cv2.cvtColor(
        pixels.reshape(-1, 1, 3).astype(np.float32) / 255.0,
        cv2.COLOR_RGB2LAB,
    ).reshape(-1, 3)
    luminance = lab_pixels[:, 0]
    valid = (
        (luminance >= MIN_LAB_LUMINANCE)
        & (luminance <= MAX_LAB_LUMINANCE)
        & ~np.all(pixels >= 252, axis=1)
        & ~np.all(pixels <= 3, axis=1)
    )
    pixels = pixels[valid]
    lab_pixels = lab_pixels[valid]
    segmentation_confidence = segmentation_confidence[valid]
    if len(pixels) < MIN_VALID_PIXELS:
        return _unknown_hair(
            "The segmented hair pixels were mostly shadowed or clipped; choose a color manually."
        )

    center = np.median(lab_pixels, axis=0)
    inlier = np.linalg.norm(lab_pixels - center, axis=1) <= 24
    if np.count_nonzero(inlier) >= MIN_VALID_PIXELS:
        pixels = pixels[inlier]
        lab_pixels = lab_pixels[inlier]
        segmentation_confidence = segmentation_confidence[inlier]
    median_rgb = np.median(pixels, axis=0).astype(np.uint8)
    median_lab = np.median(lab_pixels, axis=0)
    chroma = float(np.hypot(median_lab[1], median_lab[2]))
    lightness = float(median_lab[0])
    if chroma < 8:
        category = "White" if lightness >= 78 else "Gray"
    elif lightness < 24:
        category = "Black"
    elif median_lab[1] > median_lab[2] + 8:
        category = "Red"
    elif lightness < 38:
        category = "Dark brown"
    elif lightness < 54:
        category = "Brown"
    elif lightness < 68:
        category = "Light brown"
    else:
        category = "Blonde"

    spread = float(np.std(lab_pixels[:, 0]))
    sample_score = min(1.0, len(pixels) / 500.0) * max(0.0, 1.0 - spread / 45.0)
    segmentation_score = float(np.mean(segmentation_confidence))
    reliability_score = float(np.clip(sample_score * segmentation_score, 0, 1))
    return ColorEstimate(
        status="estimated",
        rgb=[int(channel) for channel in median_rgb],
        hex="#{:02X}{:02X}{:02X}".format(*[int(channel) for channel in median_rgb]),
        lab=[round(float(channel), 2) for channel in median_lab],
        category=category,
        quality=round(reliability_score, 3),
        source="image_estimate",
        reliability=(
            "low"
            if reliability_score < 0.25
            else "moderate"
            if reliability_score < 0.6
            else "usable"
        ),
        note=(
            "Estimated from a locally segmented hair mask. Hair dye, lighting, shadows, "
            "highlights, and mask errors can change the result."
        ),
    )


def _unknown_hair(note: str) -> ColorEstimate:
    return ColorEstimate(
        status="unknown",
        category="unknown",
        source="unavailable",
        note=note,
    )
