from __future__ import annotations

from io import BytesIO

import numpy as np
import pytest
from PIL import Image, ImageDraw

from app.analysis.schemas import ImageQuality, Landmark


@pytest.fixture
def synthetic_landmarks() -> list[Landmark]:
    coordinates = [(256.0, 256.0)] * 478
    points = {
        10: (256, 80),
        152: (256, 440),
        234: (120, 250),
        454: (392, 250),
        172: (168, 360),
        397: (344, 360),
        123: (155, 260),
        352: (357, 260),
        54: (164, 140),
        284: (348, 140),
        33: (186, 208),
        133: (232, 208),
        159: (209, 200),
        145: (209, 216),
        362: (280, 208),
        263: (326, 208),
        386: (303, 200),
        374: (303, 216),
        468: (209, 208),
        469: (215, 208),
        470: (209, 214),
        471: (203, 208),
        472: (209, 202),
        473: (303, 208),
        474: (309, 208),
        475: (303, 214),
        476: (297, 208),
        477: (303, 202),
        168: (256, 226),
        2: (256, 303),
        1: (256, 290),
        98: (228, 282),
        327: (284, 282),
        61: (224, 334),
        291: (288, 334),
        0: (256, 326),
        13: (256, 331),
        14: (256, 338),
        17: (256, 345),
        176: (230, 410),
        400: (282, 410),
    }
    for index, (x, y) in points.items():
        coordinates[index] = (float(x), float(y))
    return [
        Landmark(
            index=index,
            x=x / 512,
            y=y / 512,
            z=0.0,
            pixel_x=x,
            pixel_y=y,
        )
        for index, (x, y) in enumerate(coordinates)
    ]


@pytest.fixture
def synthetic_face_rgb() -> np.ndarray:
    rgb = np.full((512, 512, 3), (179, 132, 112), dtype=np.uint8)
    image = Image.fromarray(rgb)
    draw = ImageDraw.Draw(image)
    for center in ((209, 208), (303, 208)):
        draw.ellipse(
            (center[0] - 6, center[1] - 6, center[0] + 6, center[1] + 6),
            fill=(87, 128, 156),
        )
    for center in ((209, 208), (303, 208)):
        draw.ellipse(
            (center[0] - 2, center[1] - 2, center[0] + 2, center[1] + 2),
            fill=(20, 20, 20),
        )
        draw.point((center[0] - 1, center[1] - 1), fill=(255, 255, 255))
    return np.asarray(image)


@pytest.fixture
def quality() -> ImageQuality:
    return ImageQuality(
        width=512,
        height=512,
        format="PNG",
        blur_score=120,
        mean_luminance=140,
        clipped_pixel_fraction=0,
        quality="acceptable",
        warnings=[],
    )


def textured_png(width: int = 512, height: int = 512) -> bytes:
    tile = 16
    yy, xx = np.indices((height, width))
    pattern = ((xx // tile + yy // tile) % 2).astype(np.uint8)
    rgb = np.where(pattern[:, :, None] == 0, (90, 105, 120), (190, 180, 170)).astype(
        np.uint8
    )
    image = Image.fromarray(rgb, mode="RGB")
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def image_bytes(color: tuple[int, int, int], size: tuple[int, int] = (512, 512)) -> bytes:
    image = Image.new("RGB", size, color)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()
