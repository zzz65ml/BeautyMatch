from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from typing import Literal

import cv2
import numpy as np

from app.analysis.schemas import FacialFeatureProfile, FacialProportions, GeometryFeatures
from app.recommendations.config import MatchingConfig, load_matching_config
from app.recommendations.engine import RecommendationCandidate
from app.recommendations.profile_adapter import adapt_profile

DATASET_VERSION = "synthetic-catalog-v1"
DEFAULT_SEED = 202503
CREATOR_COUNT = 20
TUTORIALS_PER_CREATOR = 5
DATA_SOURCE = "synthetic"
SYNTHETIC_WARNING = "Synthetic prototype data; not derived from real photographs."
MISSING_VALUE_HANDLING = (
    "Use null and exclude this synthetic feature from downstream matching; never substitute zero."
)

_STYLE_TITLES = {
    "natural": "Everyday Natural Look",
    "neutral": "Soft Neutral Look",
    "party": "Evening Party Look",
    "cute": "Playful Cute Look",
}
_COLOR_PALETTES = {
    "skin": ((181, 139, 119), (207, 165, 143), (151, 110, 91), (224, 187, 165)),
    "eyes": ((76, 51, 35), (105, 72, 48), (71, 105, 113), (92, 112, 82)),
}


@dataclass(frozen=True)
class SyntheticCreator:
    creator_id: str
    display_name: str
    profile: FacialFeatureProfile
    data_source: Literal["synthetic"] = DATA_SOURCE
    is_synthetic: Literal[True] = True


@dataclass(frozen=True)
class SyntheticTutorial:
    tutorial_id: str
    creator_id: str
    title: str
    makeup_style_tags: tuple[str, ...]
    data_source: Literal["synthetic"] = DATA_SOURCE
    is_synthetic: Literal[True] = True


@dataclass(frozen=True)
class SyntheticDataset:
    version: str
    seed: int
    creators: tuple[SyntheticCreator, ...]
    tutorials: tuple[SyntheticTutorial, ...]


def load_synthetic_dataset(
    seed: int = DEFAULT_SEED,
    config: MatchingConfig | None = None,
) -> SyntheticDataset:
    config = config or load_matching_config()
    rng = random.Random(seed)
    creators = tuple(
        SyntheticCreator(
            creator_id=f"synthetic-creator-{index:03d}",
            display_name=f"Synthetic Creator {index:03d}",
            profile=_make_profile(index, rng, config),
        )
        for index in range(1, CREATOR_COUNT + 1)
    )
    styles = config.styles.supported
    tutorials = tuple(
        SyntheticTutorial(
            tutorial_id=f"synthetic-tutorial-{tutorial_index:03d}",
            creator_id=creators[(tutorial_index - 1) // TUTORIALS_PER_CREATOR].creator_id,
            title=(
                f"{_STYLE_TITLES[styles[(tutorial_index - 1) % len(styles)]]} "
                f"{tutorial_index:03d}"
            ),
            makeup_style_tags=_style_tags(tutorial_index, styles),
        )
        for tutorial_index in range(1, CREATOR_COUNT * TUTORIALS_PER_CREATOR + 1)
    )
    return SyntheticDataset(
        version=DATASET_VERSION,
        seed=seed,
        creators=creators,
        tutorials=tutorials,
    )


@lru_cache(maxsize=1)
def get_default_synthetic_dataset() -> SyntheticDataset:
    return load_synthetic_dataset()


def recommendation_candidates(
    dataset: SyntheticDataset,
) -> tuple[RecommendationCandidate, ...]:
    creators = {creator.creator_id: creator for creator in dataset.creators}
    profiles = {
        creator.creator_id: adapt_profile(creator.profile)
        for creator in dataset.creators
    }
    candidates: list[RecommendationCandidate] = []
    for tutorial in dataset.tutorials:
        creator = creators.get(tutorial.creator_id)
        if creator is None:
            raise ValueError(f"Synthetic tutorial has no creator: {tutorial.tutorial_id}.")
        candidates.append(
            RecommendationCandidate(
                creator_id=creator.creator_id,
                tutorial_id=tutorial.tutorial_id,
                creator_display_name=creator.display_name,
                tutorial_title=tutorial.title,
                makeup_style_tags=tutorial.makeup_style_tags,
                profile=profiles[creator.creator_id],
                data_source=DATA_SOURCE,
                is_synthetic=True,
            )
        )
    return tuple(candidates)


def _make_profile(
    creator_index: int,
    rng: random.Random,
    config: MatchingConfig,
) -> FacialFeatureProfile:
    rules = config.feature_rules()
    missing_ids = set()
    if creator_index % 7 == 0:
        missing_ids.add("geometry.cheekbone_width_ratio")
    if creator_index % 5 == 0:
        missing_ids.add("colors.hair")

    geometry: dict[str, dict[str, object]] = {}
    proportions: dict[str, dict[str, object]] = {}
    categories: dict[str, str] = {}
    colors: dict[str, dict[str, object]] = {}
    availability: dict[str, dict[str, object]] = {}

    for identifier, rule in rules.items():
        group, name = identifier.split(".", maxsplit=1)
        if identifier in missing_ids:
            status, source, quality, value = "unavailable", "missing", None, None
            missing_reason = "intentionally_missing_in_synthetic_fixture"
        elif rule.kind == "category":
            value = _synthetic_category(identifier, rule.allowed_values, creator_index)
            manual = identifier.endswith("eyelid_type")
            status, source = (
                ("available", "manual")
                if manual
                else ("estimated", "rule_estimate")
            )
            quality = None if manual else 0.88
            missing_reason = None
        elif rule.kind == "color":
            low_quality = identifier == "colors.skin" and creator_index % 4 == 0
            status, source = "estimated", "rule_estimate"
            quality = 0.2 if low_quality else 0.82
            value = _synthetic_color(identifier, rule.allowed_values, creator_index, rng)
            missing_reason = None
        else:
            is_estimated = identifier == "geometry.nose_length_ratio" and creator_index % 3 == 0
            low_quality = identifier == "geometry.jaw_width_ratio" and creator_index % 4 == 0
            status, source = (
                ("estimated", "rule_estimate")
                if is_estimated
                else ("available", "automatic")
            )
            quality = 0.86 if is_estimated else 0.2 if low_quality else 0.9
            value = _synthetic_numeric(rule.valid_range, rng)
            missing_reason = None

        if group in {"geometry", "proportions"}:
            unit = _unit_for(identifier)
            measurement_source = {
                "automatic": "automatic",
                "rule_estimate": "rule_estimate",
                "manual": "manual",
                "missing": "unavailable",
            }[source]
            measurements = geometry if group == "geometry" else proportions
            measurements[name] = {
                "value": value,
                "unit": unit,
                "confidence": quality,
                "missing_reason": missing_reason,
                "source": measurement_source,
            }
        elif group == "categories":
            categories[name] = str(value)
        elif group == "colors":
            colors[name] = value if isinstance(value, dict) else _unknown_color()

        availability[identifier] = {
            "status": status,
            "source": source,
            "quality": quality,
            "unit": _unit_for(identifier),
            "valid_range": list(rule.valid_range) if rule.valid_range else None,
            "normalization": (
                "Generated within the versioned matching range for synthetic logic tests only."
            ),
            "missing_value_handling": MISSING_VALUE_HANDLING,
            "missing_reason": missing_reason,
        }

    for field_name in GeometryFeatures.model_fields:
        geometry.setdefault(
            field_name,
            _missing_measurement(_unit_for(f"geometry.{field_name}")),
        )
    for field_name in FacialProportions.model_fields:
        proportions.setdefault(
            field_name,
            _missing_measurement(_unit_for(f"proportions.{field_name}")),
        )

    for field_name in (
        "face_shape",
        "chin_geometry",
        "left_eye_shape",
        "right_eye_shape",
        "left_eye_opening",
        "right_eye_opening",
        "left_eyelid_type",
        "right_eyelid_type",
    ):
        categories.setdefault(
            field_name,
            "Unknown" if "opening" not in field_name else "Uncertain",
        )

    for field_name in ("skin", "eyes", "hair"):
        colors.setdefault(field_name, _unknown_color())

    raw_profile = FacialFeatureProfile.model_validate(
        {
            "schema_version": "2.0",
            "analysis_model": DATASET_VERSION,
            "analyzed_at": datetime(2025, 1, 1, tzinfo=timezone.utc),
            "image_quality": {
                "width": 0,
                "height": 0,
                "format": "not_applicable_synthetic",
                "blur_score": 0,
                "mean_luminance": 0,
                "clipped_pixel_fraction": 0,
                "quality": "low",
                "warnings": ["not_an_image_derived_profile"],
            },
            "geometry": geometry,
            "proportions": proportions,
            "categories": categories,
            "colors": colors,
            "makeup_color_recommendations": {
                "style_key": "default",
                "lipstick": [],
                "blush": [],
                "eyeshadow": [],
            },
            "missing_features": sorted(missing_ids),
            "warnings": [SYNTHETIC_WARNING],
            "limitations": [
                "This generated record is not a real person or a photo-derived profile."
            ],
            "user_corrected_features": {},
            "feature_availability": availability,
        }
    )
    return raw_profile


def _synthetic_numeric(
    valid_range: tuple[float, float] | None,
    rng: random.Random,
) -> float:
    if valid_range is None:
        raise ValueError("Synthetic numeric feature lacks a configured valid range.")
    low, high = valid_range
    margin = (high - low) * 0.15
    return round(rng.uniform(low + margin, high - margin), 6)


def _synthetic_category(
    identifier: str,
    allowed_values: tuple[str, ...],
    creator_index: int,
) -> str:
    candidates = tuple(
        value
        for value in allowed_values
        if value not in {"Unknown", "Uncertain", "Unconfirmed"}
    )
    if not candidates:
        raise ValueError(f"Synthetic category has no usable values: {identifier}.")
    return candidates[(creator_index + len(identifier)) % len(candidates)]


def _synthetic_color(
    identifier: str,
    allowed_categories: tuple[str, ...],
    creator_index: int,
    rng: random.Random,
) -> dict[str, object]:
    group, _ = identifier.split(".", maxsplit=1)
    if group == "colors" and identifier.endswith(".hair"):
        hair_categories = tuple(
            value
            for value in allowed_categories
            if value not in {"Unknown", "unknown", "Uncertain"}
        )
        category = (
            hair_categories[creator_index % len(hair_categories)]
            if hair_categories
            else "unknown"
        )
        rgb = {
            "Black": (45, 37, 34),
            "Dark brown": (73, 48, 37),
            "Brown": (111, 76, 54),
            "Light brown": (153, 111, 77),
            "Blonde": (190, 160, 102),
            "Red": (151, 76, 54),
            "Gray": (132, 130, 126),
            "White": (205, 202, 195),
            "Other": (94, 90, 112),
        }.get(category, (91, 67, 54))
    else:
        palette = _COLOR_PALETTES["skin" if identifier.endswith(".skin") else "eyes"]
        rgb = palette[(creator_index + rng.randrange(len(palette))) % len(palette)]
        category = "unknown"
    lab = cv2.cvtColor(np.array([[rgb]], dtype=np.uint8), cv2.COLOR_RGB2LAB)[0, 0]
    lab_values = [
        round(float(lab[0]) * 100 / 255, 2),
        round(float(lab[1]) - 128, 2),
        round(float(lab[2]) - 128, 2),
    ]
    return {
        "status": "estimated",
        "rgb": list(rgb),
        "hex": "#{:02X}{:02X}{:02X}".format(*rgb),
        "lab": lab_values,
        "category": category,
        "quality": 0.82,
        "source": "image_estimate",
        "reliability": "not_assessed",
        "note": "Synthetic color sample; not estimated from an image.",
    }


def _unknown_color() -> dict[str, object]:
    return {
        "status": "unknown",
        "rgb": None,
        "hex": None,
        "lab": None,
        "category": "unknown",
        "quality": None,
        "source": "unavailable",
        "reliability": "not_assessed",
        "note": "Synthetic dataset intentionally omits this estimate.",
    }


def _unit_for(identifier: str) -> str:
    if identifier.startswith("colors."):
        return "CIELAB"
    if identifier.startswith("categories."):
        return "category"
    if identifier.endswith("_degrees"):
        return "degrees"
    if identifier.startswith("proportions."):
        if identifier.endswith("_center_x"):
            return "face_width_fraction"
        return "face_height_fraction" if identifier.endswith("_y") else "fraction"
    if identifier.endswith("_thickness"):
        return "face_width_ratio"
    return "ratio"


def _missing_measurement(unit: str) -> dict[str, object]:
    return {
        "value": None,
        "unit": unit,
        "confidence": None,
        "missing_reason": "not_used_by_matching_prototype",
        "source": "unavailable",
    }


def _style_tags(
    tutorial_index: int,
    styles: tuple[str, ...],
) -> tuple[str, ...]:
    primary = styles[(tutorial_index - 1) % len(styles)]
    if tutorial_index % 5 == 0:
        compatible = styles[tutorial_index % len(styles)]
        return tuple(dict.fromkeys((primary, compatible)))
    return (primary,)
