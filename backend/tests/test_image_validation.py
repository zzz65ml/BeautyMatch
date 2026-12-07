from __future__ import annotations

from io import BytesIO

import numpy as np
import pytest
from PIL import Image, ImageDraw

from app.analysis.errors import AnalysisError
from app.analysis.image import decode_image
from conftest import image_bytes, textured_png


def test_accepts_real_jpeg_png_and_webp_payloads() -> None:
    for image_format, extension, mime in (
        ("JPEG", "jpg", "image/jpeg"),
        ("PNG", "png", "image/png"),
        ("WEBP", "webp", "image/webp"),
    ):
        output = BytesIO()
        Image.new("RGB", (512, 512), (128, 120, 115)).save(output, format=image_format)
        with pytest.raises(AnalysisError) as error:
            decode_image(output.getvalue(), f"selfie.{extension}", mime)
        assert error.value.code == "image_too_blurry"


def test_rejects_mismatched_mime_extension_and_corrupt_payload() -> None:
    with pytest.raises(AnalysisError, match="extension"):
        decode_image(textured_png(), "portrait.jpg", "image/png")
    with pytest.raises(AnalysisError) as error:
        decode_image(b"not an image", "portrait.png", "image/png")
    assert error.value.code == "invalid_image"


def test_rejects_excessive_size_and_low_resolution() -> None:
    with pytest.raises(AnalysisError) as oversized:
        decode_image(b"0" * (10 * 1024 * 1024 + 1), "portrait.png", "image/png")
    assert oversized.value.status_code == 413
    low_resolution = BytesIO()
    Image.fromarray(np.tile([[0, 255], [255, 0]], (32, 32)).astype(np.uint8)).save(
        low_resolution, format="PNG"
    )
    with pytest.raises(AnalysisError) as low:
        decode_image(low_resolution.getvalue(), "small.png", "image/png")
    assert low.value.code == "image_resolution_too_low"


def test_rejects_blurry_and_poorly_lit_images() -> None:
    with pytest.raises(AnalysisError) as blurry:
        decode_image(image_bytes((125, 125, 125)), "blur.png", "image/png")
    assert blurry.value.code == "image_too_blurry"

    pattern = np.indices((512, 512)).sum(axis=0) % 2
    dark = np.where(pattern[:, :, None] == 0, (5, 5, 5), (25, 25, 25)).astype(np.uint8)
    output = BytesIO()
    Image.fromarray(dark).save(output, format="PNG")
    with pytest.raises(AnalysisError) as lighting:
        decode_image(output.getvalue(), "dark.png", "image/png")
    assert lighting.value.code == "poor_lighting"


def test_accepts_textured_image_and_reports_quality_indicators() -> None:
    decoded = decode_image(textured_png(), "portrait.png", "image/png")
    assert decoded.rgb.shape == (512, 512, 3)
    assert decoded.quality.width == 512
    assert decoded.quality.blur_score > 25
    assert decoded.quality.quality == "acceptable"


def test_exif_orientation_is_applied_before_landmark_coordinates() -> None:
    output = BytesIO()
    image = Image.new("RGB", (400, 300), (100, 110, 120))
    exif = Image.Exif()
    exif[274] = 6
    image.save(output, format="JPEG", exif=exif)
    with pytest.raises(AnalysisError) as error:
        decode_image(output.getvalue(), "rotated.jpg", "image/jpeg")
    assert error.value.code == "image_too_blurry"
    image_with_edges = Image.new("RGB", (400, 300), (100, 110, 120))
    draw = ImageDraw.Draw(image_with_edges)
    for x in range(0, 400, 8):
        draw.line((x, 0, x, 299), fill=(x % 255, 60, 170), width=3)
    output = BytesIO()
    image_with_edges.save(output, format="JPEG", exif=exif)
    decoded = decode_image(output.getvalue(), "rotated.jpg", "image/jpeg")
    assert decoded.rgb.shape[:2] == (400, 300)
