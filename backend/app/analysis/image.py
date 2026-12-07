from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
import json
import os
from pathlib import Path
import warnings

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.analysis.errors import AnalysisError
from app.analysis.schemas import ImageQuality


RULES_PATH = Path(__file__).with_name("rules.json")
RULES = json.loads(RULES_PATH.read_text(encoding="utf-8"))
IMAGE_RULES = RULES["image"]
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", IMAGE_RULES["max_upload_bytes"]))
SUPPORTED_FORMATS = {
    "JPEG": {"jpg", "jpeg"},
    "PNG": {"png"},
    "WEBP": {"webp"},
}
SUPPORTED_MIME_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "application/octet-stream",
}


@dataclass(frozen=True)
class DecodedImage:
    rgb: np.ndarray
    original_format: str
    quality: ImageQuality


def decode_image(
    payload: bytes,
    filename: str | None,
    content_type: str | None,
) -> DecodedImage:
    if not payload:
        raise AnalysisError("empty_image", "The uploaded file is empty.", 400)
    if len(payload) > MAX_UPLOAD_BYTES:
        raise AnalysisError(
            "image_too_large",
            f"Image exceeds the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB upload limit.",
            413,
        )
    if content_type and content_type.lower() not in SUPPORTED_MIME_TYPES:
        raise AnalysisError(
            "invalid_image_format",
            "Upload a JPG, JPEG, PNG, or WebP image.",
            415,
        )

    extension = Path(filename or "").suffix.lower().lstrip(".")
    if extension not in {"jpg", "jpeg", "png", "webp"}:
        raise AnalysisError(
            "invalid_image_format",
            "The file name must use a .jpg, .jpeg, .png, or .webp extension.",
            415,
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(payload)) as source:
                image_format = source.format
                if image_format not in SUPPORTED_FORMATS:
                    raise AnalysisError(
                        "invalid_image_format",
                        "Upload a genuine JPG, JPEG, PNG, or WebP image.",
                        415,
                    )
                width, height = source.size
                if (
                    width > IMAGE_RULES["max_width"]
                    or height > IMAGE_RULES["max_height"]
                    or width * height > IMAGE_RULES["max_pixels"]
                ):
                    raise AnalysisError(
                        "image_dimensions_too_large",
                        "Image dimensions exceed the safe processing limit.",
                        413,
                    )
                if extension not in SUPPORTED_FORMATS[image_format]:
                    raise AnalysisError(
                        "invalid_image_format",
                        "The file extension does not match the decoded image format.",
                        415,
                    )
                source.load()
                oriented = ImageOps.exif_transpose(source)
                rgb = np.asarray(oriented.convert("RGB"), dtype=np.uint8)
    except AnalysisError:
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
        OSError,
        ValueError,
    ) as exc:
        raise AnalysisError(
            "invalid_image",
            "The file is not a readable image. Please choose another photo.",
            400,
        ) from exc

    height, width = rgb.shape[:2]
    if width < IMAGE_RULES["min_width"] or height < IMAGE_RULES["min_height"]:
        raise AnalysisError(
            "image_resolution_too_low",
            f"Image must be at least {IMAGE_RULES['min_width']} × {IMAGE_RULES['min_height']} pixels.",
            422,
        )
    if (
        width > IMAGE_RULES["max_width"]
        or height > IMAGE_RULES["max_height"]
        or width * height > IMAGE_RULES["max_pixels"]
    ):
        raise AnalysisError(
            "image_dimensions_too_large",
            "Image dimensions exceed the safe processing limit.",
            413,
        )

    quality = measure_image_quality(rgb, image_format)
    if quality.blur_score < IMAGE_RULES["min_laplacian_variance"]:
        raise AnalysisError(
            "image_too_blurry",
            "The photo appears blurry. Use a sharper, well-focused selfie.",
        )
    if not (
        IMAGE_RULES["min_mean_luminance"]
        <= quality.mean_luminance
        <= IMAGE_RULES["max_mean_luminance"]
    ):
        raise AnalysisError(
            "poor_lighting",
            "Lighting is too dark or bright. Retake the photo in even, indirect light.",
        )
    if quality.clipped_pixel_fraction > IMAGE_RULES["max_clipped_pixel_fraction"]:
        raise AnalysisError(
            "poor_lighting",
            "Too much of the image is overexposed or underexposed. Retake it in even light.",
        )

    return DecodedImage(rgb=rgb, original_format=image_format, quality=quality)


def measure_image_quality(rgb: np.ndarray, image_format: str) -> ImageQuality:
    height, width = rgb.shape[:2]
    scale = min(1.0, 512 / max(height, width))
    if scale < 1:
        resized = cv2.resize(
            rgb,
            (max(1, round(width * scale)), max(1, round(height * scale))),
            interpolation=cv2.INTER_AREA,
        )
    else:
        resized = rgb
    grayscale = cv2.cvtColor(resized, cv2.COLOR_RGB2GRAY)
    blur_score = float(cv2.Laplacian(grayscale, cv2.CV_64F).var())
    lab = cv2.cvtColor(resized, cv2.COLOR_RGB2LAB)
    mean_luminance = float(np.mean(lab[:, :, 0]))
    clipped = np.all(resized >= 250, axis=2) | np.all(resized <= 5, axis=2)
    clipped_fraction = float(np.mean(clipped))
    return ImageQuality(
        width=width,
        height=height,
        format=image_format,
        blur_score=round(blur_score, 3),
        mean_luminance=round(mean_luminance, 3),
        clipped_pixel_fraction=round(clipped_fraction, 5),
        quality="acceptable",
        warnings=[],
    )
