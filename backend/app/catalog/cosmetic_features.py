from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

import cv2
import numpy as np
from pydantic import AnyUrl, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.catalog.urls import validate_public_https_url


COSMETIC_FEATURE_SCHEMA_VERSION = "1.0"

CosmeticCategory = Literal[
    "lipstick",
    "lip_gloss",
    "blush",
    "eyeshadow",
    "foundation",
    "concealer",
    "eyeliner",
    "mascara",
    "contour",
    "highlighter",
    "eyebrow",
    "setting_powder",
    "other",
]
CosmeticFinish = Literal[
    "matte",
    "satin",
    "glossy",
    "shimmer",
    "metallic",
    "natural",
    "dewy",
]
CosmeticTexture = Literal["cream", "liquid", "powder", "gel", "stick", "balm"]
CosmeticStyle = Literal["natural", "neutral", "party", "cute"]
CosmeticColorFamily = Literal[
    "red",
    "pink",
    "coral",
    "peach",
    "orange",
    "brown",
    "nude",
    "mauve",
    "purple",
    "berry",
    "rose",
    "bronze",
    "gold",
    "champagne",
    "neutral",
    "unknown",
]
CosmeticFeatureSource = Literal[
    "manufacturer_provided",
    "official_source",
    "creator_submitted",
    "editorial",
    "manual_estimate",
    "proposed_rule",
    "synthetic",
    "unknown",
    "not_applicable",
]
ColorValueSource = Literal[
    "manufacturer_provided",
    "source_derived_approximate",
    "manual_estimate",
    "synthetic",
    "unknown",
]
ProductVerificationStatus = Literal["unverified", "source_verified", "reviewed"]
ProductFeatureAvailabilityStatus = Literal[
    "available",
    "unknown",
    "not_applicable",
    "proposed_rule",
]
FacialFeatureIdentifier = Literal[
    "categories.face_shape",
    "categories.left_eye_shape",
    "categories.right_eye_shape",
    "categories.chin_geometry",
    "colors.skin",
    "colors.eyes",
]

_AVAILABILITY_KEYS = {
    "shade_name",
    "shade_code",
    "representative_color",
    "finish_tags",
    "texture_tags",
    "makeup_style_tags",
    "compatibility.documented_color_families",
    "compatibility.documented_facial_feature_claims",
    "compatibility.proposed_rules",
}
_EVIDENCE_REQUIRED_SOURCES = {
    "manufacturer_provided",
    "official_source",
    "creator_submitted",
    "editorial",
}


def _unknown_availability() -> dict[str, dict[str, str]]:
    return {
        key: {"status": "unknown", "source": "unknown"}
        for key in sorted(_AVAILABILITY_KEYS)
    }


def srgb_to_cielab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    if len(rgb) != 3 or any(type(channel) is not int or not 0 <= channel <= 255 for channel in rgb):
        raise ValueError("RGB channels must be integers from 0 through 255.")
    lab = cv2.cvtColor(
        np.asarray([[rgb]], dtype=np.float32) / 255.0,
        cv2.COLOR_RGB2LAB,
    )[0, 0]
    return tuple(round(float(channel), 2) for channel in lab)


def _normalize_color_input(value: object) -> object:
    if not isinstance(value, dict):
        return value
    data = dict(value)
    hex_value = data.get("hex")
    rgb_value = data.get("rgb")
    parsed_rgb: tuple[int, int, int] | None = None
    if hex_value is not None:
        if not isinstance(hex_value, str) or re.fullmatch(r"#?[0-9A-Fa-f]{6}", hex_value) is None:
            raise ValueError("Color HEX must use the #RRGGBB format.")
        normalized_hex = f"#{hex_value.lstrip('#').upper()}"
        data["hex"] = normalized_hex
        parsed_rgb = tuple(
            int(normalized_hex[index : index + 2], 16)
            for index in (1, 3, 5)
        )
    if rgb_value is not None:
        if (
            not isinstance(rgb_value, (list, tuple))
            or len(rgb_value) != 3
            or any(type(channel) is not int or not 0 <= channel <= 255 for channel in rgb_value)
        ):
            raise ValueError("RGB channels must be integers from 0 through 255.")
        supplied_rgb = tuple(rgb_value)
        if parsed_rgb is not None and parsed_rgb != supplied_rgb:
            raise ValueError("HEX and RGB color values do not match.")
        parsed_rgb = supplied_rgb
    if parsed_rgb is not None:
        data["rgb"] = parsed_rgb
        data["hex"] = "#{:02X}{:02X}{:02X}".format(*parsed_rgb)
        converted_lab = srgb_to_cielab(parsed_rgb)
        supplied_lab = data.get("lab")
        if supplied_lab is not None:
            if (
                not isinstance(supplied_lab, (list, tuple))
                or len(supplied_lab) != 3
                or any(
                    abs(float(value) - converted) > 1.0
                    for value, converted in zip(supplied_lab, converted_lab)
                )
            ):
                raise ValueError("Provided CIELAB values do not match the RGB color.")
        else:
            data["lab"] = converted_lab
    return data


class CosmeticColorFeature(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: ColorValueSource = "unknown"
    hex: str | None = None
    rgb: tuple[int, int, int] | None = None
    lab: tuple[float, float, float] | None = None
    color_family: CosmeticColorFamily = "unknown"
    source_url: AnyUrl | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_color_values(cls, value: object) -> object:
        return _normalize_color_input(value)

    @field_validator("hex")
    @classmethod
    def validate_hex(cls, value: str | None) -> str | None:
        if value is not None and re.fullmatch(r"#[0-9A-F]{6}", value) is None:
            raise ValueError("Color HEX must use the #RRGGBB format.")
        return value

    @field_validator("lab")
    @classmethod
    def validate_lab(
        cls,
        value: tuple[float, float, float] | None,
    ) -> tuple[float, float, float] | None:
        if value is None:
            return None
        if (
            len(value) != 3
            or not 0 <= value[0] <= 100
            or any(not -128 <= component <= 127 for component in value[1:])
        ):
            raise ValueError("CIELAB values must be L* [0,100], a*/b* [-128,127].")
        return value

    @field_validator("source_url")
    @classmethod
    def require_public_https_source(cls, value: AnyUrl | None) -> AnyUrl | None:
        if value is not None:
            validate_public_https_url(str(value), "Cosmetic color source URL")
        return value

    @model_validator(mode="after")
    def validate_provenance(self) -> CosmeticColorFeature:
        has_values = any((self.hex, self.rgb, self.lab)) or self.color_family != "unknown"
        if self.source == "unknown":
            if has_values or self.source_url is not None:
                raise ValueError("Unknown colors must not contain estimated values.")
            return self
        if not has_values:
            raise ValueError("A known color source requires at least one color value.")
        if self.source in {"manufacturer_provided", "source_derived_approximate"}:
            if self.source_url is None:
                raise ValueError("Sourced color values require a public HTTPS source URL.")
        return self

class ProductFeatureAvailability(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ProductFeatureAvailabilityStatus
    source: CosmeticFeatureSource
    source_url: AnyUrl | None = None
    verified_at: datetime | None = None

    @field_validator("source_url")
    @classmethod
    def require_public_https_source(cls, value: AnyUrl | None) -> AnyUrl | None:
        if value is not None:
            validate_public_https_url(str(value), "Product feature source URL")
        return value

    @model_validator(mode="after")
    def validate_source_state(self) -> ProductFeatureAvailability:
        if self.verified_at is not None:
            if self.verified_at.tzinfo is None or self.verified_at.utcoffset() is None:
                raise ValueError("Product feature verification time must include a timezone.")
            if self.verified_at > datetime.now(self.verified_at.tzinfo):
                raise ValueError("Product feature verification time cannot be in the future.")
        if self.status == "available":
            if self.source in {"unknown", "not_applicable", "proposed_rule"}:
                raise ValueError("Available product facts require a factual source.")
            if (
                self.source in _EVIDENCE_REQUIRED_SOURCES
                and self.source_url is None
            ):
                raise ValueError("Verified product facts require a public HTTPS source URL.")
        elif self.status == "unknown" and self.source != "unknown":
            raise ValueError("Unknown product features must use the unknown source.")
        elif self.status == "not_applicable" and self.source != "not_applicable":
            raise ValueError("Not-applicable product features must use that source.")
        elif self.status == "proposed_rule" and self.source != "proposed_rule":
            raise ValueError("Proposed rules must be marked with proposed_rule provenance.")
        if self.source == "proposed_rule" and self.verified_at is not None:
            raise ValueError("Proposed rules are not verified product facts.")
        return self


class FacialFeatureCompatibilityClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    feature_id: FacialFeatureIdentifier
    values: list[str] = Field(min_length=1, max_length=20)
    rationale: str = Field(min_length=1, max_length=500)
    source_url: AnyUrl

    @field_validator("source_url")
    @classmethod
    def require_public_https_source(cls, value: AnyUrl) -> AnyUrl:
        validate_public_https_url(str(value), "Facial-feature compatibility source URL")
        return value

    @field_validator("values")
    @classmethod
    def require_unique_values(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value) or len(value) != len(set(value)):
            raise ValueError("Compatibility values must be non-empty and unique.")
        return value


class ProposedRecommendationRule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(pattern=r"^[a-z][a-z0-9_.-]{1,63}$")
    feature_ids: list[FacialFeatureIdentifier] = Field(min_length=1, max_length=6)
    description: str = Field(min_length=1, max_length=500)
    status: Literal["experimental"] = "experimental"

    @field_validator("feature_ids")
    @classmethod
    def require_unique_features(
        cls,
        value: list[FacialFeatureIdentifier],
    ) -> list[FacialFeatureIdentifier]:
        if len(value) != len(set(value)):
            raise ValueError("Proposed recommendation feature IDs must be unique.")
        return value


class ProductCompatibilityAttributes(BaseModel):
    model_config = ConfigDict(extra="forbid")

    documented_color_families: list[CosmeticColorFamily] = Field(
        default_factory=list,
        max_length=16,
    )
    documented_facial_feature_claims: list[FacialFeatureCompatibilityClaim] = Field(
        default_factory=list,
        max_length=20,
    )
    proposed_rules: list[ProposedRecommendationRule] = Field(
        default_factory=list,
        max_length=20,
    )

    @model_validator(mode="after")
    def require_unique_color_families(self) -> ProductCompatibilityAttributes:
        if len(self.documented_color_families) != len(set(self.documented_color_families)):
            raise ValueError("Documented color families must be unique.")
        return self


class CosmeticProductFeatureProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = COSMETIC_FEATURE_SCHEMA_VERSION
    shade_code: str | None = Field(default=None, min_length=1, max_length=80)
    representative_color: CosmeticColorFeature = Field(
        default_factory=CosmeticColorFeature
    )
    finish_tags: list[CosmeticFinish] = Field(default_factory=list, max_length=7)
    texture_tags: list[CosmeticTexture] = Field(default_factory=list, max_length=6)
    makeup_style_tags: list[CosmeticStyle] = Field(default_factory=list, max_length=4)
    compatibility_attributes: ProductCompatibilityAttributes = Field(
        default_factory=ProductCompatibilityAttributes
    )
    feature_availability: dict[str, ProductFeatureAvailability] = Field(
        default_factory=_unknown_availability
    )
    verification_status: ProductVerificationStatus = "unverified"
    last_verified_at: datetime | None = None

    @model_validator(mode="before")
    @classmethod
    def populate_feature_availability(cls, value: object) -> object:
        if not isinstance(value, dict):
            return value
        data = dict(value)
        availability = _unknown_availability()
        supplied_availability = data.get("feature_availability", {})
        if not isinstance(supplied_availability, dict):
            return data
        availability.update(supplied_availability)
        data["feature_availability"] = availability
        return data

    @field_validator("finish_tags")
    @classmethod
    def require_unique_finishes(cls, value: list[CosmeticFinish]) -> list[CosmeticFinish]:
        if len(value) != len(set(value)):
            raise ValueError("Finish tags must be unique.")
        return value

    @field_validator("texture_tags")
    @classmethod
    def require_unique_textures(
        cls,
        value: list[CosmeticTexture],
    ) -> list[CosmeticTexture]:
        if len(value) != len(set(value)):
            raise ValueError("Texture tags must be unique.")
        return value

    @field_validator("makeup_style_tags")
    @classmethod
    def require_unique_styles(cls, value: list[CosmeticStyle]) -> list[CosmeticStyle]:
        if len(value) != len(set(value)):
            raise ValueError("Makeup style tags must be unique.")
        return value

    @field_validator("last_verified_at")
    @classmethod
    def validate_verification_time(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("Product verification time must include a timezone.")
            if value > datetime.now(value.tzinfo):
                raise ValueError("Product verification time cannot be in the future.")
        return value

    @model_validator(mode="after")
    def validate_profile_metadata(self) -> CosmeticProductFeatureProfile:
        unknown_keys = set(self.feature_availability) - _AVAILABILITY_KEYS
        if unknown_keys:
            raise ValueError(
                f"Unknown product feature availability keys: {', '.join(sorted(unknown_keys))}."
            )
        feature_values: dict[str, bool] = {
            "shade_code": self.shade_code is not None,
            "representative_color": self.representative_color.source != "unknown",
            "finish_tags": bool(self.finish_tags),
            "texture_tags": bool(self.texture_tags),
            "makeup_style_tags": bool(self.makeup_style_tags),
            "compatibility.documented_color_families": bool(
                self.compatibility_attributes.documented_color_families
            ),
            "compatibility.documented_facial_feature_claims": bool(
                self.compatibility_attributes.documented_facial_feature_claims
            ),
            "compatibility.proposed_rules": bool(
                self.compatibility_attributes.proposed_rules
            ),
        }
        for key, has_value in feature_values.items():
            availability = self.feature_availability.get(
                key,
                ProductFeatureAvailability(status="unknown", source="unknown"),
            )
            if has_value and availability.status not in {"available", "proposed_rule"}:
                raise ValueError(f"{key} has a value but is not marked available.")
            if not has_value and availability.status in {"available", "proposed_rule"}:
                raise ValueError(f"{key} is marked available but has no value.")
        if self.verification_status == "unverified" and self.last_verified_at is not None:
            raise ValueError("Unverified product features cannot have a verification time.")
        if self.verification_status != "unverified" and self.last_verified_at is None:
            raise ValueError("Verified product features require a verification timestamp.")
        return self
