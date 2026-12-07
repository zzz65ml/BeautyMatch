from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path

import cv2
import numpy as np

from app.analysis.errors import AnalysisError
from app.analysis.schemas import (
    ColorEstimate,
    ColorFeatures,
    FacialFeatureProfile,
    FacialProportions,
    FeatureCategories,
    FeatureAvailability,
    GeometryFeatures,
    ImageQuality,
    MakeupColorRecommendations,
    MakeupColorSuggestion,
    Measurement,
)
from app.analysis.schemas import Landmark


RULES_PATH = Path(__file__).with_name("rules.json")
RULES = json.loads(RULES_PATH.read_text(encoding="utf-8"))
RATIO_RULES = RULES["ratios"]
COLOR_RULES = RULES["color"]
LIMITATIONS = [
    "image_color_is_not_intrinsic",
    "categories_are_heuristics",
    "per_point_visibility_not_available",
    "hair_segmentation_is_an_estimate",
    "identity_and_attractiveness_analysis_not_performed",
]


def _point(points: list[Landmark], index: int) -> np.ndarray:
    return np.array(
        [points[index].pixel_x, points[index].pixel_y],
        dtype=np.float64,
    )


def _distance(points: list[Landmark], first: int, second: int) -> float:
    return float(np.linalg.norm(_point(points, first) - _point(points, second)))


def _measurement(
    value: float | None,
    unit: str,
    confidence: float | None,
    missing_reason: str | None = None,
    source: str = "automatic",
) -> Measurement:
    return Measurement(
        value=round(value, 5) if value is not None else None,
        unit=unit,
        confidence=round(float(np.clip(confidence, 0, 1)), 3)
        if confidence is not None and value is not None
        else None,
        missing_reason=missing_reason if value is None else None,
        source=source,
    )


def _confidence(quality: ImageQuality, yaw: float, roll: float) -> float:
    sharpness = min(1.0, quality.blur_score / 140.0)
    exposure_distance = abs(quality.mean_luminance - 130.0) / 130.0
    exposure = max(0.35, 1 - exposure_distance)
    pose = max(
        0.0,
        1
        - max(
            abs(yaw) / RULES["landmarks"]["max_yaw_offset_ratio"],
            abs(roll) / RULES["landmarks"]["max_roll_degrees"],
        ),
    )
    return float(np.clip(min(sharpness, exposure, pose), 0.0, 1.0))


def _classify_face_shape(
    length_width: float,
    jaw_cheek_ratio: float,
    cheek_jaw_ratio: float,
    forehead_jaw_ratio: float,
) -> tuple[str, str]:
    if length_width >= RATIO_RULES["oblong_face_min_length_width"]:
        return "Oblong", "face length-to-width ratio exceeds the oblong rule threshold"
    if (
        jaw_cheek_ratio >= RATIO_RULES["square_face_min_jaw_cheek_ratio"]
        and abs(jaw_cheek_ratio - 1) <= RATIO_RULES["square_face_max_jaw_cheek_gap"]
    ):
        return "Square", "jaw and cheek widths are similar under the configured rule"
    if (
        cheek_jaw_ratio >= RATIO_RULES["heart_face_min_cheek_jaw_ratio"]
        and forehead_jaw_ratio >= 1.08
    ):
        return "Heart", "cheek/forehead widths exceed the jaw under the configured rule"
    if length_width <= RATIO_RULES["round_face_max_length_width"]:
        return "Round", "face length-to-width ratio is within the round rule threshold"
    if (
        length_width >= RATIO_RULES["oval_face_min_length_width"]
        and cheek_jaw_ratio >= 1
        and length_width < RATIO_RULES["oblong_face_min_length_width"]
    ):
        return "Oval", "face length and cheek/jaw widths are within the oval rule"
    return "Unknown", "measurements fall between the configured face-shape rules"


def _classify_eye_opening(aspect_ratio: float, confidence: float) -> str:
    if confidence < 0.5:
        return "Uncertain"
    margin = 0.015
    if aspect_ratio < RATIO_RULES["narrow_eye_max_aspect_ratio"] - margin:
        return "Narrow eye opening"
    if aspect_ratio > RATIO_RULES["round_eye_min_aspect_ratio"] + margin:
        return "Round eye opening"
    if (
        aspect_ratio
        <= RATIO_RULES["narrow_eye_max_aspect_ratio"] + margin
        or aspect_ratio
        >= RATIO_RULES["round_eye_min_aspect_ratio"] - margin
    ):
        return "Uncertain"
    return "Average eye opening"


def _make_local_basis(points: list[Landmark]) -> tuple[np.ndarray, np.ndarray, float]:
    eye_axis = _point(points, 263) - _point(points, 33)
    eye_width = float(np.linalg.norm(eye_axis))
    if eye_width <= 1:
        raise AnalysisError("landmarks_unreliable", "Eye landmarks are too close to measure.")
    horizontal = eye_axis / eye_width
    vertical = np.array([-horizontal[1], horizontal[0]])
    roll = float(np.degrees(np.arctan2(horizontal[1], horizontal[0])))
    return horizontal, vertical, roll


def _project_distance(
    points: list[Landmark], first: int, second: int, axis: np.ndarray
) -> float:
    return abs(float(np.dot(_point(points, first) - _point(points, second), axis)))


def _sample_lab_color(
    rgb: np.ndarray,
    mask: np.ndarray,
    minimum_pixels: int,
) -> ColorEstimate:
    if not np.any(mask):
        return ColorEstimate(status="unknown", note="No usable pixels in the feature region.")
    pixels = rgb[mask]
    lab_pixels = cv2.cvtColor(
        pixels.reshape(-1, 1, 3).astype(np.float32) / 255.0,
        cv2.COLOR_RGB2LAB,
    ).reshape(-1, 3)
    luminance = lab_pixels[:, 0].astype(np.float32)
    valid = (luminance >= COLOR_RULES["min_lab_luminance"]) & (
        luminance <= COLOR_RULES["max_lab_luminance"]
    )
    if np.count_nonzero(valid) < minimum_pixels:
        return ColorEstimate(
            status="unknown",
            note="Too few non-shadow, non-highlight pixels were available.",
        )
    lab_pixels = lab_pixels[valid]
    pixels = pixels[valid]
    if len(pixels) < minimum_pixels:
        return ColorEstimate(
            status="unknown",
            note="Too few non-shadow, non-highlight pixels were available.",
        )

    lab_median = np.median(lab_pixels, axis=0).astype(np.float32)
    lab_distance = np.linalg.norm(lab_pixels - lab_median, axis=1)
    inlier = lab_distance <= COLOR_RULES["max_lab_distance"]
    if np.count_nonzero(inlier) >= minimum_pixels:
        lab_pixels = lab_pixels[inlier]
        pixels = pixels[inlier]
    rgb_median = np.median(pixels, axis=0).astype(np.uint8)
    lab_median = np.median(lab_pixels, axis=0).astype(np.float32)
    lab = [round(float(channel), 2) for channel in lab_median]
    spread = float(np.std(lab_pixels[:, 0].astype(np.float32)))
    quality = min(1.0, len(pixels) / 180.0) * max(0.0, 1.0 - spread / 35.0)
    rgb_values = [int(value) for value in rgb_median]
    hex_value = "#{:02X}{:02X}{:02X}".format(*rgb_values)
    return ColorEstimate(
        status="estimated",
        rgb=rgb_values,
        hex=hex_value,
        lab=lab,
        quality=round(float(quality), 3),
        source="image_estimate",
        reliability=(
            "low" if quality < 0.25 else "moderate" if quality < 0.6 else "usable"
        ),
    )


def _skin_color(rgb: np.ndarray, points: list[Landmark], face_width: float) -> ColorEstimate:
    height, width = rgb.shape[:2]
    patch_radius = max(
        4,
        int(round(face_width * COLOR_RULES["skin_patch_radius_face_width"])),
    )
    skin_mask = np.zeros((height, width), dtype=np.uint8)
    forehead = _point(points, 10) * 0.62 + _point(points, 168) * 0.38
    for center_index in (123, 352):
        center = _point(points, center_index)
        cv2.ellipse(
            skin_mask,
            (int(round(center[0])), int(round(center[1]))),
            (patch_radius, patch_radius),
            0,
            0,
            360,
            255,
            -1,
        )
    cv2.ellipse(
        skin_mask,
        (int(round(forehead[0])), int(round(forehead[1]))),
        (patch_radius, patch_radius),
        0,
        0,
        360,
        255,
        -1,
    )

    exclusion = np.zeros_like(skin_mask)
    eye_centers = [
        np.mean([_point(points, index) for index in (33, 133, 159, 145)], axis=0),
        np.mean([_point(points, index) for index in (362, 263, 386, 374)], axis=0),
    ]
    for center in eye_centers:
        cv2.ellipse(
            exclusion,
            (int(round(center[0])), int(round(center[1]))),
            (int(face_width * 0.09), int(face_width * 0.045)),
            0,
            0,
            360,
            255,
            -1,
        )
    mouth_center = np.mean([_point(points, 13), _point(points, 14)], axis=0)
    cv2.ellipse(
        exclusion,
        (int(round(mouth_center[0])), int(round(mouth_center[1]))),
        (int(face_width * 0.11), int(face_width * 0.055)),
        0,
        0,
        360,
        255,
        -1,
    )
    face_outline = np.array(
        [
            _point(points, index)
            for index in (
                10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
                397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
                172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109,
            )
        ],
        dtype=np.int32,
    )
    face_mask = np.zeros_like(skin_mask)
    cv2.fillPoly(face_mask, [face_outline], 255)
    mask = (skin_mask > 0) & (exclusion == 0) & (face_mask > 0)
    estimate = _sample_lab_color(rgb, mask, COLOR_RULES["skin_min_valid_pixels"])
    if estimate.lab is not None:
        lightness = estimate.lab[0]
        estimate.category = (
            "image_lightness_low"
            if lightness < COLOR_RULES["skin_lightness_low_max"]
            else "image_lightness_high"
            if lightness > COLOR_RULES["skin_lightness_high_min"]
            else "image_lightness_midrange"
        )
        estimate.note = (
            "Approximate visible-image color only; lighting, white balance, makeup, and filters "
            "can change this estimate. It is not a skin undertone classification."
        )
    return estimate


def _eye_color(rgb: np.ndarray, points: list[Landmark]) -> ColorEstimate:
    height, width = rgb.shape[:2]
    all_pixels: list[np.ndarray] = []
    for center_index, ring_indices in (
        (468, (469, 470, 471, 472)),
        (473, (474, 475, 476, 477)),
    ):
        center = _point(points, center_index)
        boundary = np.array([_point(points, index) for index in ring_indices])
        outer_radius = float(np.median(np.linalg.norm(boundary - center, axis=1)))
        if outer_radius < 2:
            continue
        x0 = max(0, int(np.floor(center[0] - outer_radius)))
        x1 = min(width, int(np.ceil(center[0] + outer_radius + 1)))
        y0 = max(0, int(np.floor(center[1] - outer_radius)))
        y1 = min(height, int(np.ceil(center[1] + outer_radius + 1)))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.ogrid[y0:y1, x0:x1]
        radius = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2)
        ring = (
            (radius >= outer_radius * COLOR_RULES["iris_inner_radius_fraction"])
            & (radius <= outer_radius * COLOR_RULES["iris_outer_radius_fraction"])
        )
        pixels = rgb[y0:y1, x0:x1][ring]
        if len(pixels):
            lab = cv2.cvtColor(
                pixels.reshape(-1, 1, 3).astype(np.float32) / 255.0,
                cv2.COLOR_RGB2LAB,
            ).reshape(-1, 3)
            valid = (lab[:, 0] >= COLOR_RULES["min_lab_luminance"]) & (
                lab[:, 0] <= COLOR_RULES["max_lab_luminance"]
            )
            all_pixels.append(pixels[valid])
    if not all_pixels:
        return ColorEstimate(status="unknown", note="Iris pixels were not reliably visible.")
    pixels = np.concatenate(all_pixels)
    if len(pixels) < COLOR_RULES["iris_min_valid_pixels"]:
        return ColorEstimate(status="unknown", note="Too few iris pixels were available.")
    mask = np.zeros((len(pixels), 1), dtype=bool)
    mask[:] = True
    estimate = _sample_lab_color(
        pixels.reshape(1, -1, 3),
        mask.reshape(1, -1),
        COLOR_RULES["iris_min_valid_pixels"],
    )
    if estimate.rgb is None:
        return estimate
    hsv = cv2.cvtColor(
        np.array([[estimate.rgb]], dtype=np.uint8),
        cv2.COLOR_RGB2HSV,
    )[0, 0]
    hue, saturation, value = (int(channel) for channel in hsv)
    lightness = estimate.lab[0] if estimate.lab else 0
    if lightness < COLOR_RULES["iris_min_lab_luminance"]:
        return ColorEstimate(
            status="unknown",
            note="Iris pixels are too dark for a reliable color category.",
        )
    if saturation <= COLOR_RULES["neutral_eye_saturation_max"]:
        estimate.category = "gray"
    elif value <= COLOR_RULES["brown_eye_luminance_max"]:
        estimate.category = "brown"
    elif COLOR_RULES["hazel_eye_hue_range"][0] <= hue <= COLOR_RULES["hazel_eye_hue_range"][1]:
        estimate.category = "hazel"
    elif COLOR_RULES["green_eye_hue_range"][0] <= hue <= COLOR_RULES["green_eye_hue_range"][1]:
        estimate.category = "green"
    elif COLOR_RULES["blue_eye_hue_range"][0] <= hue <= COLOR_RULES["blue_eye_hue_range"][1]:
        estimate.category = "blue"
    else:
        estimate.category = "uncertain"
    estimate.note = "Approximate iris-region color; reflections, contact lenses, and light affect it."
    return estimate


def _recommend_colors(
    skin: ColorEstimate,
    eyes: ColorEstimate,
    face_shape: str = "Unknown",
) -> MakeupColorRecommendations:
    has_eye_sample = (
        eyes.lab is not None
        and (
            eyes.source == "manual"
            or (eyes.quality is not None and eyes.quality >= 0.15)
        )
    )
    has_skin_sample = (
        skin.lab is not None
        and (
            skin.source == "manual"
            or (
                skin.quality is not None
                and skin.quality >= COLOR_RULES["recommendation_min_color_quality"]
            )
        )
    )
    if has_skin_sample:
        lab_a, lab_b = skin.lab[1], skin.lab[2]
        palette_group = (
            "warm"
            if lab_a >= COLOR_RULES["warm_image_lab_a_min"]
            and lab_b >= COLOR_RULES["warm_image_lab_b_min"]
            else "cool"
            if lab_b <= COLOR_RULES["cool_image_lab_b_max"]
            else "balanced"
        )
        features = ["colors.skin.lab"]
        color_input = (
            "your manually selected color"
            if skin.source == "manual"
            else "this photo's approximate Lab sample"
        )
        zh_tone = {"warm": "暖", "cool": "冷", "balanced": "均衡"}[palette_group]
        reason_en = (
            f"Selected as a {palette_group}-leaning starting option using {color_input} "
            f"(a* {lab_a:.1f}, b* {lab_b:.1f})."
        )
        reason_zh = (
            f"根据{'你手动选择的颜色' if skin.source == 'manual' else '本照片的近似 Lab 采样'}"
            f"（a* {lab_a:.1f}、b* {lab_b:.1f}），作为偏{zh_tone}的搭配起点。"
        )
    else:
        palette_group = _palette_group_from_color(eyes) if has_eye_sample else (
            "cool"
            if eyes.category in {"blue", "green", "gray"}
            else "warm"
            if eyes.category in {"brown", "hazel"}
            else "balanced"
        )
        features = ["colors.eyes.category"]
        if face_shape != "Unknown":
            features.append("categories.face_shape")
        reason_en = (
            "The skin sample was unavailable or low quality; this is a neutral starter "
            "suggestion informed only by the available eye/face features."
        )
        reason_zh = (
            "肤色采样不可用或质量较低；此建议仅参考可用的眼睛/脸型特征，"
            "作为中性搭配起点。"
        )
    eyeshadow_group = (
        _palette_group_from_color(eyes)
        if has_eye_sample
        else palette_group
    )

    color_sets = {
        "warm": {
            "lipstick": [
                ("Soft coral", "柔和珊瑚", "#D77B70"),
                ("Warm rose", "暖调玫瑰", "#B87978"),
                ("Terracotta", "陶土红", "#A85F4B"),
            ],
            "blush": [
                ("Peach", "蜜桃色", "#E7A08D"),
                ("Apricot rose", "杏桃玫瑰", "#D98976"),
                ("Soft coral", "柔和珊瑚", "#D77B70"),
            ],
            "eyeshadow": [
                ("Soft bronze", "柔和古铜", "#A87958"),
                ("Warm taupe", "暖调灰褐", "#9C8879"),
                ("Olive brown", "橄榄棕", "#766447"),
            ],
        },
        "cool": {
            "lipstick": [
                ("Muted berry", "柔雾莓果", "#A75C70"),
                ("Mauve rose", "藕紫玫瑰", "#B47B8C"),
                ("Soft plum", "柔和梅子色", "#88627A"),
            ],
            "blush": [
                ("Dusty rose", "灰粉玫瑰", "#D58B9B"),
                ("Mauve pink", "藕粉色", "#C47F91"),
                ("Soft berry", "柔和莓果", "#B86C81"),
            ],
            "eyeshadow": [
                ("Mauve taupe", "藕紫灰褐", "#8D777F"),
                ("Soft plum", "柔和梅子色", "#88627A"),
                ("Cool rose brown", "冷调玫瑰棕", "#856B70"),
            ],
        },
        "balanced": {
            "lipstick": [
                ("Rose nude", "玫瑰裸色", "#B87978"),
                ("Soft berry", "柔和莓果", "#A75C70"),
                ("Balanced rose", "均衡玫瑰色", "#C27679"),
            ],
            "blush": [
                ("Neutral rose", "中性玫瑰色", "#D58B9B"),
                ("Soft peach", "柔和蜜桃色", "#D99A87"),
                ("Muted pink", "柔雾粉色", "#CB8793"),
            ],
            "eyeshadow": [
                ("Soft taupe", "柔和灰褐色", "#9C8879"),
                ("Muted bronze", "柔雾古铜色", "#A87958"),
                ("Rose brown", "玫瑰棕", "#92716D"),
            ],
        },
    }

    suggestions: dict[str, list[MakeupColorSuggestion]] = {}
    for kind, choices in color_sets[palette_group].items():
        if kind == "eyeshadow":
            choices = color_sets[eyeshadow_group][kind]
            if has_eye_sample and eyes.lab is not None:
                reason_en = (
                    f"Selected as a {eyeshadow_group}-leaning option from the approximate "
                    f"iris color sample (b* {eyes.lab[2]:.1f})."
                )
                reason_zh = (
                    f"根据近似虹膜颜色采样（b* {eyes.lab[2]:.1f}），"
                    f"作为偏{'暖' if eyeshadow_group == 'warm' else '冷' if eyeshadow_group == 'cool' else '均衡'}的眼影搭配起点。"
                )
                features_for_kind = ["colors.eyes.lab"]
            else:
                features_for_kind = ["colors.eyes.category"]
        else:
            features_for_kind = features
        suggestions[kind] = [
            MakeupColorSuggestion(
                name=name_en,
                name_zh=name_zh,
                hex=color,
                reason=reason_en
                + " These are preference-led makeup ideas, not a scientific color diagnosis.",
                reason_zh=reason_zh + " 这是基于经验规则的搭配灵感，不是科学诊断。",
                relevant_features=features_for_kind,
            )
            for name_en, name_zh, color in choices
        ]
    return MakeupColorRecommendations(**suggestions)


def _palette_group_from_color(color: ColorEstimate) -> str:
    if color.lab is None:
        return "balanced"
    lab_a, lab_b = color.lab[1], color.lab[2]
    return (
        "warm"
        if lab_a >= COLOR_RULES["warm_image_lab_a_min"]
        and lab_b >= COLOR_RULES["warm_image_lab_b_min"]
        else "cool"
        if lab_b <= COLOR_RULES["cool_image_lab_b_max"]
        else "balanced"
    )


def extract_profile(
    rgb: np.ndarray,
    quality: ImageQuality,
    points: list[Landmark],
    model_name: str,
    hair_color: ColorEstimate | None = None,
) -> FacialFeatureProfile:
    if len(points) != RULES["landmarks"]["expected_count"]:
        raise AnalysisError(
            "landmarks_unreliable",
            "Facial geometry requires exactly 478 detected landmarks.",
        )
    height, width = rgb.shape[:2]
    if any(
        point.index != index
        or not np.isfinite(
            (point.x, point.y, point.z, point.pixel_x, point.pixel_y)
        ).all()
        for index, point in enumerate(points)
    ):
        raise AnalysisError("landmarks_unreliable", "The model returned invalid landmark coordinates.")
    horizontal, vertical, roll = _make_local_basis(points)
    face_width = _distance(points, 234, 454)
    face_height = _distance(points, 10, 152)
    if face_width < width * 0.12 or face_height < height * 0.12:
        raise AnalysisError("face_too_small", "Move closer so your face fills more of the photo.")

    eye_midpoint = (_point(points, 33) + _point(points, 263)) / 2
    nose_offset = abs(
        float(np.dot(_point(points, 1) - eye_midpoint, horizontal))
    ) / face_width
    max_pose = RULES["landmarks"]
    if abs(roll) > max_pose["max_roll_degrees"]:
        raise AnalysisError(
            "head_rotation_too_large",
            "Keep your head upright and face the camera more directly.",
        )
    if nose_offset > max_pose["max_yaw_offset_ratio"]:
        raise AnalysisError(
            "head_rotation_too_large",
            "Turn toward the camera so both sides of your face are visible.",
        )

    left_eye_width = _distance(points, 33, 133)
    right_eye_width = _distance(points, 362, 263)
    left_eye_height = _project_distance(points, 159, 145, vertical)
    right_eye_height = _project_distance(points, 386, 374, vertical)
    mean_eye_width = (left_eye_width + right_eye_width) / 2
    if min(left_eye_width, right_eye_width, mean_eye_width) <= 1:
        raise AnalysisError("landmarks_unreliable", "Eye landmarks could not be measured.")
    left_eye_aspect = left_eye_height / left_eye_width
    right_eye_aspect = right_eye_height / right_eye_width
    left_eye_corner_vector = _point(points, 133) - _point(points, 33)
    right_eye_corner_vector = _point(points, 263) - _point(points, 362)
    eye_corner_angles = [
        float(
            np.degrees(
                np.arctan2(
                    np.dot(vector, vertical),
                    np.dot(vector, horizontal),
                )
            )
        )
        for vector in (left_eye_corner_vector, right_eye_corner_vector)
    ]
    eye_corner_angle = sum(eye_corner_angles) / len(eye_corner_angles)
    cheek_width = _distance(points, 123, 352)
    jaw_width = _distance(points, 172, 397)
    forehead_width = _distance(points, 54, 284)
    jaw_cheek_ratio = jaw_width / cheek_width if cheek_width else 0
    cheek_jaw_ratio = cheek_width / jaw_width if jaw_width else 0
    forehead_jaw_ratio = forehead_width / jaw_width if jaw_width else 0
    length_width = face_height / face_width
    confidence = _confidence(quality, nose_offset, roll)

    face_shape, _ = _classify_face_shape(
        length_width,
        jaw_cheek_ratio,
        cheek_jaw_ratio,
        forehead_jaw_ratio,
    )
    if confidence < 0.45:
        face_shape = "Unknown"
    chin_width_ratio = _distance(points, 176, 400) / face_width
    if chin_width_ratio < RATIO_RULES["pointed_chin_max_width_ratio"]:
        chin_shape = "Narrow chin"
    elif chin_width_ratio > RATIO_RULES["wide_chin_min_width_ratio"]:
        chin_shape = "Broad chin"
    else:
        chin_shape = "Rounded/average chin"
    left_eye_opening = _classify_eye_opening(left_eye_aspect, confidence)
    right_eye_opening = _classify_eye_opening(right_eye_aspect, confidence)

    nose_width = _distance(points, 98, 327) / face_width
    nose_length = _distance(points, 168, 2) / face_height
    lip_width = _distance(points, 61, 291) / face_width
    upper_lip = _project_distance(points, 0, 13, vertical) / face_width
    lower_lip = _project_distance(points, 14, 17, vertical) / face_width
    lip_ratio = upper_lip / lower_lip if lower_lip > 1e-6 else None
    upper_part = _distance(points, 10, 168)
    middle_part = _distance(points, 168, 2)
    lower_part = _distance(points, 2, 152)
    thirds_total = upper_part + middle_part + lower_part
    left_eye_center = np.mean(
        [_point(points, index) for index in (33, 133, 159, 145)],
        axis=0,
    )
    right_eye_center = np.mean(
        [_point(points, index) for index in (362, 263, 386, 374)],
        axis=0,
    )
    face_left = _point(points, 234)
    face_top = _point(points, 10)
    vertical_span = float(np.dot(_point(points, 152) - face_top, vertical))
    horizontal_span = float(np.dot(_point(points, 454) - face_left, horizontal))
    if vertical_span <= 1 or horizontal_span <= 1 or thirds_total <= 1:
        raise AnalysisError("landmarks_unreliable", "Facial proportions could not be normalized.")

    geometry = GeometryFeatures(
        face_length_width_ratio=_measurement(length_width, "ratio", confidence),
        jaw_width_ratio=_measurement(jaw_width / face_width, "ratio", confidence),
        cheekbone_width_ratio=_measurement(cheek_width / face_width, "ratio", confidence),
        chin_width_ratio=_measurement(chin_width_ratio, "ratio", confidence),
        left_eye_aspect_ratio=_measurement(left_eye_aspect, "ratio", confidence),
        right_eye_aspect_ratio=_measurement(right_eye_aspect, "ratio", confidence),
        eye_width_face_ratio=_measurement(mean_eye_width / face_width, "ratio", confidence),
        left_eye_width_face_ratio=_measurement(left_eye_width / face_width, "ratio", confidence),
        right_eye_width_face_ratio=_measurement(right_eye_width / face_width, "ratio", confidence),
        left_eye_height_face_ratio=_measurement(left_eye_height / face_width, "ratio", confidence),
        right_eye_height_face_ratio=_measurement(right_eye_height / face_width, "ratio", confidence),
        eye_spacing_ratio=_measurement(
            _distance(points, 133, 362) / mean_eye_width,
            "ratio",
            confidence,
        ),
        eye_corner_angle_degrees=_measurement(eye_corner_angle, "degrees", confidence),
        nose_width_ratio=_measurement(nose_width, "ratio", confidence),
        nose_length_ratio=_measurement(nose_length, "ratio", confidence),
        lip_width_ratio=_measurement(lip_width, "ratio", confidence),
        upper_lip_thickness=_measurement(upper_lip, "face_width_ratio", confidence),
        lower_lip_thickness=_measurement(lower_lip, "face_width_ratio", confidence),
        lip_thickness_ratio=_measurement(lip_ratio, "ratio", confidence, "Lower lip measurement is zero."),
        nose_offset_ratio=_measurement(nose_offset, "ratio", confidence),
        head_roll_degrees=_measurement(roll, "degrees", confidence),
    )

    face_width_projection = horizontal_span
    proportions = FacialProportions(
        upper_face_fraction=_measurement(
            upper_part / thirds_total,
            "fraction",
            confidence,
            source="rule_estimate",
        ),
        middle_face_fraction=_measurement(
            middle_part / thirds_total,
            "fraction",
            confidence,
            source="rule_estimate",
        ),
        lower_face_fraction=_measurement(
            lower_part / thirds_total,
            "fraction",
            confidence,
            source="rule_estimate",
        ),
        left_eye_center_x=_measurement(
            float(np.dot(left_eye_center - face_left, horizontal) / face_width_projection),
            "face_width_fraction",
            confidence,
        ),
        right_eye_center_x=_measurement(
            float(np.dot(right_eye_center - face_left, horizontal) / face_width_projection),
            "face_width_fraction",
            confidence,
        ),
        nose_tip_y=_measurement(
            float(np.dot(_point(points, 1) - face_top, vertical) / vertical_span),
            "face_height_fraction",
            confidence,
        ),
        mouth_center_y=_measurement(
            float(
                np.dot(
                    (np.mean([_point(points, 13), _point(points, 14)], axis=0) - face_top),
                    vertical,
                )
                / vertical_span
            ),
            "face_height_fraction",
            confidence,
        ),
    )

    skin = _skin_color(rgb, points, face_width)
    eyes = _eye_color(rgb, points)
    hair = hair_color or ColorEstimate(
        status="unknown",
        category="unknown",
        source="unavailable",
        note="Hair segmentation is not configured; select hair color manually.",
    )
    missing_features: list[str] = []
    warnings = [
        "landmark_visibility_unavailable",
        "photo_color_estimates_are_lighting_sensitive",
        "facial_thirds_use_mesh_top_estimate",
    ]
    if skin.status == "unknown":
        missing_features.append("skin_color")
    if eyes.status == "unknown":
        missing_features.append("eye_color")
    if hair.status == "unknown":
        missing_features.append("hair_color")
        warnings.append("hair_color_segmentation_unavailable")
    if face_shape == "Unknown":
        missing_features.append("face_shape")
    missing_features.append("eye_shape")
    if "Uncertain" in (left_eye_opening, right_eye_opening):
        missing_features.append("eye_opening_category")
    if proportions.upper_face_fraction.value is not None:
        missing_features.append("true_upper_face_fraction")
    categories = FeatureCategories(
        face_shape=face_shape,
        chin_geometry=chin_shape,
        left_eye_shape="Unknown",
        right_eye_shape="Unknown",
        left_eye_opening=left_eye_opening,
        right_eye_opening=right_eye_opening,
    )
    if "Unconfirmed" in (categories.left_eyelid_type, categories.right_eyelid_type):
        missing_features.append("eyelid_type")
    colors = ColorFeatures(skin=skin, eyes=eyes, hair=hair)
    recommendations = _recommend_colors(skin, eyes, face_shape)
    profile = FacialFeatureProfile(
        schema_version=RULES["schema_version"],
        analysis_model=model_name,
        analyzed_at=datetime.now(timezone.utc),
        image_quality=quality,
        geometry=geometry,
        proportions=proportions,
        categories=categories,
        colors=colors,
        makeup_color_recommendations=recommendations,
        missing_features=missing_features,
        warnings=warnings,
        limitations=LIMITATIONS,
    )
    profile.feature_availability = _build_feature_availability(profile)
    return profile


def refresh_profile_derived_data(profile: FacialFeatureProfile) -> None:
    missing = set(profile.missing_features)
    for key, is_available in (
        ("skin_color", profile.colors.skin.status != "unknown"),
        ("eye_color", profile.colors.eyes.status != "unknown"),
        ("hair_color", profile.colors.hair.status != "unknown"),
        ("face_shape", profile.categories.face_shape != "Unknown"),
        (
            "eyelid_type",
            any(
                value not in {"Unconfirmed", "Uncertain"}
                for value in (
                    profile.categories.left_eyelid_type,
                    profile.categories.right_eyelid_type,
                )
            ),
        ),
        (
            "eye_opening_category",
            all(
                value != "Uncertain"
                for value in (
                    profile.categories.left_eye_opening,
                    profile.categories.right_eye_opening,
                )
            ),
        ),
    ):
        if is_available:
            missing.discard(key)
        else:
            missing.add(key)
    profile.missing_features = sorted(missing)
    profile.makeup_color_recommendations = _recommend_colors(
        profile.colors.skin,
        profile.colors.eyes,
        profile.categories.face_shape,
    )
    profile.feature_availability = _build_feature_availability(profile)


def migrate_profile_data(data: dict[str, object]) -> FacialFeatureProfile:
    migrated = deepcopy(data)
    if migrated.get("schema_version") == "1.0":
        categories = dict(migrated.get("categories", {}))
        old_opening_values = {
            "Narrow eye opening",
            "Average eye opening",
            "Round eye opening",
            "Uncertain",
        }
        for side in ("left", "right"):
            old_value = categories.get(f"{side}_eye_shape", "Unknown")
            categories[f"{side}_eye_opening"] = (
                old_value if old_value in old_opening_values else "Uncertain"
            )
            categories[f"{side}_eye_shape"] = "Unknown"
            categories.setdefault(f"{side}_eyelid_type", "Unconfirmed")
        migrated["categories"] = categories

        proportions = dict(migrated.get("proportions", {}))
        for name in (
            "upper_face_fraction",
            "middle_face_fraction",
            "lower_face_fraction",
        ):
            measurement = dict(proportions.get(name, {}))
            measurement["source"] = "rule_estimate"
            proportions[name] = measurement
        migrated["proportions"] = proportions

        corrected = dict(migrated.get("user_corrected_features", {}))
        for side in ("left", "right"):
            old_key = f"{side}_eye_shape"
            if old_key in corrected and corrected[old_key] in old_opening_values:
                new_key = f"{side}_eye_opening"
                categories[new_key] = corrected[old_key]
                corrected[new_key] = corrected.pop(old_key)
        migrated["user_corrected_features"] = corrected
        migrated["schema_version"] = RULES["schema_version"]
        migrated["warnings"] = [
            "landmark_visibility_unavailable",
            "photo_color_estimates_are_lighting_sensitive",
            "facial_thirds_use_mesh_top_estimate",
        ]
        migrated["limitations"] = LIMITATIONS

    profile = FacialFeatureProfile.model_validate(migrated)
    refresh_profile_derived_data(profile)
    return profile


def _build_feature_availability(
    profile: FacialFeatureProfile,
) -> dict[str, FeatureAvailability]:
    measurement_specs = {
        "face_length_width_ratio": ("ratio", [0.0, 3.0], "Distance(10,152) / distance(234,454)."),
        "jaw_width_ratio": ("ratio", [0.0, 1.0], "Jaw width / face width."),
        "cheekbone_width_ratio": ("ratio", [0.0, 1.0], "Cheek width / face width."),
        "chin_width_ratio": ("ratio", [0.0, 1.0], "Chin width / face width."),
        "left_eye_aspect_ratio": ("ratio", [0.0, 1.0], "Local eye opening height / eye width."),
        "right_eye_aspect_ratio": ("ratio", [0.0, 1.0], "Local eye opening height / eye width."),
        "eye_width_face_ratio": ("ratio", [0.0, 1.0], "Mean eye width / face width."),
        "left_eye_width_face_ratio": ("ratio", [0.0, 1.0], "Left eye width / face width."),
        "right_eye_width_face_ratio": ("ratio", [0.0, 1.0], "Right eye width / face width."),
        "left_eye_height_face_ratio": ("ratio", [0.0, 1.0], "Left eye height / face width."),
        "right_eye_height_face_ratio": ("ratio", [0.0, 1.0], "Right eye height / face width."),
        "eye_spacing_ratio": ("ratio", [0.0, 3.0], "Inner-corner spacing / mean eye width."),
        "eye_corner_angle_degrees": ("degrees", [-90.0, 90.0], "Mean corner angle in roll-corrected local axes."),
        "nose_width_ratio": ("ratio", [0.0, 1.0], "Nose width / face width."),
        "nose_length_ratio": ("ratio", [0.0, 1.0], "Nose length / face length."),
        "lip_width_ratio": ("ratio", [0.0, 1.0], "Lip width / face width."),
        "upper_lip_thickness": ("face_width_ratio", [0.0, 1.0], "Upper lip height / face width."),
        "lower_lip_thickness": ("face_width_ratio", [0.0, 1.0], "Lower lip height / face width."),
        "lip_thickness_ratio": ("ratio", [0.0, 10.0], "Upper lip height / lower lip height."),
        "nose_offset_ratio": ("ratio", [0.0, 1.0], "Nose horizontal offset / face width."),
        "head_roll_degrees": ("degrees", [-90.0, 90.0], "Eye-line angle from horizontal."),
        "upper_face_fraction": ("fraction", [0.0, 1.0], "Mesh-top to bridge segment / sum of mesh thirds; estimated without a hairline."),
        "middle_face_fraction": ("fraction", [0.0, 1.0], "Bridge to nose-base segment / sum of mesh thirds; estimated."),
        "lower_face_fraction": ("fraction", [0.0, 1.0], "Nose-base to chin segment / sum of mesh thirds; estimated."),
        "left_eye_center_x": ("face_width_fraction", [0.0, 1.0], "Projected eye-center position / face width."),
        "right_eye_center_x": ("face_width_fraction", [0.0, 1.0], "Projected eye-center position / face width."),
        "nose_tip_y": ("face_height_fraction", [0.0, 1.0], "Projected nose-tip position / mesh face height."),
        "mouth_center_y": ("face_height_fraction", [0.0, 1.0], "Projected mouth-center position / mesh face height."),
    }
    availability: dict[str, FeatureAvailability] = {}
    for group_name, group in (
        ("geometry", profile.geometry),
        ("proportions", profile.proportions),
    ):
        for name, measurement in group:
            unit, valid_range, normalization = measurement_specs[name]
            estimated = measurement.source == "rule_estimate"
            availability[f"{group_name}.{name}"] = FeatureAvailability(
                status="unavailable" if measurement.value is None else "estimated" if estimated else "available",
                source="missing" if measurement.value is None else measurement.source,
                quality=measurement.confidence,
                unit=unit,
                valid_range=valid_range,
                normalization=normalization,
                missing_value_handling="Use null and exclude this feature from downstream matching; never substitute zero.",
                missing_reason=measurement.missing_reason,
            )

    category_specs = {
        "face_shape": (
            "Rule-based geometric category; controlled values include Unknown.",
            (
                profile.geometry.face_length_width_ratio.confidence,
                profile.geometry.jaw_width_ratio.confidence,
                profile.geometry.cheekbone_width_ratio.confidence,
            ),
        ),
        "chin_geometry": (
            "Rule-based chin-width category; not a medical or identity attribute.",
            (profile.geometry.chin_width_ratio.confidence,),
        ),
        "left_eye_shape": (
            "Not inferred from eye opening; retain Unknown unless manually assessed.",
            (),
        ),
        "right_eye_shape": (
            "Not inferred from eye opening; retain Unknown unless manually assessed.",
            (),
        ),
        "left_eye_opening": (
            "Rule-based opening-width category; not a complete eye-shape label.",
            (profile.geometry.left_eye_aspect_ratio.confidence,),
        ),
        "right_eye_opening": (
            "Rule-based opening-width category; not a complete eye-shape label.",
            (profile.geometry.right_eye_aspect_ratio.confidence,),
        ),
        "left_eyelid_type": (
            "User-confirmed controlled category; Unconfirmed when not entered.",
            (),
        ),
        "right_eyelid_type": (
            "User-confirmed controlled category; Unconfirmed when not entered.",
            (),
        ),
    }
    for name, value in profile.categories:
        manually_confirmed = name in profile.user_corrected_features
        unknown = value in {"Unknown", "Uncertain", "Unconfirmed"}
        description, quality_sources = category_specs[name]
        category_quality = (
            min(quality for quality in quality_sources if quality is not None)
            if any(quality is not None for quality in quality_sources)
            else None
        )
        availability[f"categories.{name}"] = FeatureAvailability(
            status=(
                "unavailable"
                if unknown
                else "available"
                if manually_confirmed
                else "estimated"
            ),
            source="manual" if manually_confirmed else "missing" if unknown else "rule_estimate",
            quality=None if manually_confirmed else category_quality,
            unit=None,
            valid_range=None,
            normalization=description,
            missing_value_handling=(
                "Treat rule estimates as uncertain and require an explicit quality policy; "
                "exclude unavailable values and never infer a replacement."
            ),
            missing_reason="No reliable automatic feature or user confirmation is available." if unknown else None,
        )

    availability["true_upper_face_fraction"] = FeatureAvailability(
        status="unavailable",
        source="missing",
        unit="fraction",
        valid_range=[0.0, 1.0],
        normalization="Not calculated because the face mesh does not reliably locate the natural hairline.",
        missing_value_handling="Use null; do not treat the mesh top as the hairline.",
        missing_reason="The natural hairline is not reliably located by Face Landmarker.",
    )
    for name, color in profile.colors:
        availability[f"colors.{name}"] = FeatureAvailability(
            status="unavailable" if color.status == "unknown" else "available",
            source="manual" if color.source == "manual" else "automatic" if color.source == "image_estimate" else "missing",
            quality=color.quality,
            unit="RGB channel values 0–255; CIELAB L* 0–100, a*/b* approximately -128–127.",
            valid_range=[0.0, 255.0],
            normalization="Robust median of region pixels; RGB/HEX and CIELAB retained separately.",
            missing_value_handling="Use null RGB/HEX/Lab, mark unavailable, and omit from feature matching.",
            missing_reason=color.note if color.status == "unknown" else None,
        )
    return availability
