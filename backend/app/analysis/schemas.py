from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Measurement(BaseModel):
    value: float | None = None
    unit: str
    confidence: float | None = Field(default=None, ge=0, le=1)
    missing_reason: str | None = None
    source: Literal["automatic", "rule_estimate", "manual", "unavailable"] = "automatic"


class ImageQuality(BaseModel):
    width: int
    height: int
    format: str
    blur_score: float
    mean_luminance: float
    clipped_pixel_fraction: float
    quality: Literal["acceptable", "low"]
    warnings: list[str] = Field(default_factory=list)


class ColorEstimate(BaseModel):
    status: Literal["estimated", "unknown", "user_corrected"]
    rgb: list[int] | None = None
    hex: str | None = None
    lab: list[float] | None = None
    category: str = "unknown"
    quality: float | None = Field(default=None, ge=0, le=1)
    source: Literal["image_estimate", "manual", "unavailable"] = "unavailable"
    reliability: Literal["low", "moderate", "usable", "not_assessed"] = "not_assessed"
    note: str | None = None


class GeometryFeatures(BaseModel):
    face_length_width_ratio: Measurement
    jaw_width_ratio: Measurement
    cheekbone_width_ratio: Measurement
    chin_width_ratio: Measurement
    left_eye_aspect_ratio: Measurement
    right_eye_aspect_ratio: Measurement
    eye_width_face_ratio: Measurement
    left_eye_width_face_ratio: Measurement
    right_eye_width_face_ratio: Measurement
    left_eye_height_face_ratio: Measurement
    right_eye_height_face_ratio: Measurement
    eye_spacing_ratio: Measurement
    eye_corner_angle_degrees: Measurement
    nose_width_ratio: Measurement
    nose_length_ratio: Measurement
    lip_width_ratio: Measurement
    upper_lip_thickness: Measurement
    lower_lip_thickness: Measurement
    lip_thickness_ratio: Measurement
    nose_offset_ratio: Measurement
    head_roll_degrees: Measurement


class FacialProportions(BaseModel):
    upper_face_fraction: Measurement
    middle_face_fraction: Measurement
    lower_face_fraction: Measurement
    left_eye_center_x: Measurement
    right_eye_center_x: Measurement
    nose_tip_y: Measurement
    mouth_center_y: Measurement


class FeatureCategories(BaseModel):
    face_shape: str = "Unknown"
    chin_geometry: str = "Unknown"
    left_eye_shape: str = "Unknown"
    right_eye_shape: str = "Unknown"
    left_eye_opening: str = "Uncertain"
    right_eye_opening: str = "Uncertain"
    left_eyelid_type: str = "Unconfirmed"
    right_eyelid_type: str = "Unconfirmed"


class ColorFeatures(BaseModel):
    skin: ColorEstimate = Field(default_factory=lambda: ColorEstimate(status="unknown"))
    eyes: ColorEstimate = Field(default_factory=lambda: ColorEstimate(status="unknown"))
    hair: ColorEstimate = Field(
        default_factory=lambda: ColorEstimate(
            status="unknown",
            note="No validated hair segmentation model is configured.",
        )
    )


class MakeupColorSuggestion(BaseModel):
    name: str
    name_zh: str = ""
    hex: str
    reason: str
    reason_zh: str = ""
    relevant_features: list[str] = Field(default_factory=list)


class MakeupColorRecommendations(BaseModel):
    style_key: Literal["default", "natural", "neutral", "party", "cute"] = "default"
    lipstick: list[MakeupColorSuggestion]
    blush: list[MakeupColorSuggestion]
    eyeshadow: list[MakeupColorSuggestion]


class FeatureAvailability(BaseModel):
    status: Literal["available", "estimated", "unavailable"]
    source: Literal["automatic", "rule_estimate", "manual", "missing"]
    quality: float | None = Field(default=None, ge=0, le=1)
    unit: str | None = None
    valid_range: list[float] | None = None
    normalization: str
    missing_value_handling: str
    missing_reason: str | None = None


class FacialFeatureProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str
    analysis_model: str
    analyzed_at: datetime
    image_quality: ImageQuality
    geometry: GeometryFeatures
    proportions: FacialProportions
    categories: FeatureCategories
    colors: ColorFeatures
    makeup_color_recommendations: MakeupColorRecommendations
    missing_features: list[str]
    warnings: list[str]
    limitations: list[str]
    user_corrected_features: dict[str, str] = Field(default_factory=dict)
    feature_availability: dict[str, FeatureAvailability] = Field(default_factory=dict)


class Landmark(BaseModel):
    index: int = Field(ge=0, lt=478)
    x: float
    y: float
    z: float
    pixel_x: float
    pixel_y: float


class AnalysisResult(BaseModel):
    id: str
    created_at: datetime
    profile: FacialFeatureProfile
    landmarks: list[Landmark] = Field(min_length=478, max_length=478)
    landmarks_persisted: Literal[False] = False


class AnalysisDocument(BaseModel):
    id: str
    created_at: datetime
    profile: FacialFeatureProfile


class ImageValidationResult(BaseModel):
    valid: bool
    image_quality: ImageQuality
    face_count: int
    detected_landmark_count: int
    warnings: list[str] = Field(default_factory=list)


class UserCorrections(BaseModel):
    corrections: dict[str, str] = Field(min_length=1, max_length=8)

    @field_validator("corrections")
    @classmethod
    def validate_corrections(cls, corrections: dict[str, str]) -> dict[str, str]:
        allowed = {
            "face_shape",
            "left_eye_opening",
            "right_eye_opening",
            "left_eyelid_type",
            "right_eyelid_type",
            "skin_color_hex",
            "eye_color_hex",
            "hair_color",
        }
        invalid = set(corrections) - allowed
        if invalid:
            raise ValueError(f"Unsupported correction fields: {', '.join(sorted(invalid))}")
        if any(not value.strip() or len(value) > 80 for value in corrections.values()):
            raise ValueError("Correction values must contain 1 to 80 characters.")
        permitted_values = {
            "face_shape": {"Oval", "Round", "Square", "Heart", "Oblong", "Unknown"},
            "left_eye_opening": {
                "Narrow eye opening",
                "Average eye opening",
                "Round eye opening",
                "Uncertain",
            },
            "right_eye_opening": {
                "Narrow eye opening",
                "Average eye opening",
                "Round eye opening",
                "Uncertain",
            },
            "left_eyelid_type": {
                "Monolid",
                "Double eyelid",
                "Hooded",
                "Inner double eyelid",
                "Uncertain",
                "Unconfirmed",
            },
            "right_eyelid_type": {
                "Monolid",
                "Double eyelid",
                "Hooded",
                "Inner double eyelid",
                "Uncertain",
                "Unconfirmed",
            },
            "hair_color": {
                "Black",
                "Dark brown",
                "Brown",
                "Light brown",
                "Blonde",
                "Red",
                "Gray",
                "White",
                "Other",
                "Unknown",
            },
        }
        for key, allowed_values in permitted_values.items():
            if key in corrections and corrections[key] not in allowed_values:
                raise ValueError(f"Unsupported value for {key}.")
        for key in ("skin_color_hex", "eye_color_hex"):
            value = corrections.get(key)
            if value is not None:
                normalized = value if value.startswith("#") else f"#{value}"
                if len(normalized) != 7 or any(
                    char not in "0123456789abcdefABCDEF" for char in normalized[1:]
                ):
                    raise ValueError(f"{key} must be a valid 6-digit HEX color.")
                corrections[key] = normalized.upper()
        return corrections
