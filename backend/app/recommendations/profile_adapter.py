from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping

from pydantic import ValidationError

from app.analysis.schemas import FacialFeatureProfile
from app.recommendations.config import FeatureRule, MatchingConfig, load_matching_config


class ProfileAdapterError(ValueError):
    pass


@dataclass(frozen=True)
class AdaptedFeature:
    identifier: str
    kind: str
    value: float | str | tuple[float, ...] | None
    category_value: str | None
    status: str
    source: str
    quality: float | None
    unit: str | None
    missing_reason: str | None
    user_corrected: bool

    @property
    def is_available(self) -> bool:
        return self.status != "unavailable" and self.value is not None


@dataclass(frozen=True)
class AdaptedProfile:
    schema_version: str
    features: Mapping[str, AdaptedFeature]


def adapt_profile(
    raw_profile: FacialFeatureProfile | Mapping[str, object],
    config: MatchingConfig | None = None,
) -> AdaptedProfile:
    config = config or load_matching_config()
    try:
        profile = (
            raw_profile
            if isinstance(raw_profile, FacialFeatureProfile)
            else FacialFeatureProfile.model_validate(raw_profile)
        )
    except ValidationError as exc:
        raise ProfileAdapterError("Profile does not satisfy the schema 2.0 contract.") from exc

    if profile.schema_version != "2.0":
        raise ProfileAdapterError(
            f"Unsupported facial profile schema version: {profile.schema_version}."
        )

    rules = config.feature_rules()
    features = {
        identifier: _adapt_feature(profile, rule)
        for identifier, rule in rules.items()
    }
    return AdaptedProfile(schema_version=profile.schema_version, features=features)


def _adapt_feature(
    profile: FacialFeatureProfile,
    rule: FeatureRule,
) -> AdaptedFeature:
    group, name = rule.id.split(".", maxsplit=1)
    availability = profile.feature_availability.get(rule.id)
    status = availability.status if availability else "unavailable"
    source = availability.source if availability else "missing"
    quality = availability.quality if availability else None
    unit = availability.unit if availability else None
    missing_reason = availability.missing_reason if availability else "availability_metadata_missing"
    user_corrected = source == "manual" or name in profile.user_corrected_features
    value: float | str | tuple[float, ...] | None
    category_value: str | None = None

    if availability is not None and not _consistent_availability(status, source):
        status = "unavailable"
        source = "missing"
        missing_reason = "availability_status_source_mismatch"

    if group in {"geometry", "proportions"}:
        measurement = getattr(getattr(profile, group), name)
        value = measurement.value
        unit = measurement.unit
        if measurement.confidence is not None:
            quality = (
                measurement.confidence
                if quality is None
                else min(quality, measurement.confidence)
            )
        missing_reason = measurement.missing_reason or missing_reason
        if value is not None and not _valid_numeric(value, rule):
            value = None
            status = "unavailable"
            source = "missing"
            missing_reason = "numeric_value_outside_declared_range"
    elif group == "categories":
        value = getattr(profile.categories, name)
        if value not in rule.allowed_values:
            raise ProfileAdapterError(f"{rule.id} contains an unsupported category.")
        if value in {"Unknown", "Uncertain", "Unconfirmed"}:
            value = None
            status = "unavailable"
            source = "missing"
            missing_reason = "category_is_unknown_or_unconfirmed"
    elif group == "colors":
        color = getattr(profile.colors, name)
        value = tuple(color.lab) if color.lab is not None else None
        category_value = color.category
        if color.quality is not None:
            quality = color.quality if quality is None else min(quality, color.quality)
        unit = "CIELAB"
        if value is not None and not _valid_lab(value):
            value = None
            status = "unavailable"
            source = "missing"
            missing_reason = "color_value_outside_cielab_range"
        if (
            value is None
            and rule.category_compatibility_key
            and category_value not in {"unknown", "Unknown", "Uncertain", "uncertain"}
        ):
            if rule.allowed_values and category_value not in rule.allowed_values:
                raise ProfileAdapterError(f"{rule.id} contains an unsupported color category.")
            value = category_value
            unit = "category"
    else:
        raise ProfileAdapterError(f"{rule.id} is not a supported schema 2.0 feature.")

    if availability is None or status == "unavailable":
        value = None
        source = "missing" if status == "unavailable" else source
    if value is None and missing_reason is None:
        missing_reason = "feature_value_missing"

    return AdaptedFeature(
        identifier=rule.id,
        kind=rule.kind,
        value=value,
        category_value=category_value,
        status=status,
        source=source,
        quality=quality,
        unit=unit,
        missing_reason=missing_reason,
        user_corrected=user_corrected,
    )


def _valid_numeric(value: float, rule: FeatureRule) -> bool:
    return (
        math.isfinite(value)
        and rule.valid_range is not None
        and rule.valid_range[0] <= value <= rule.valid_range[1]
    )


def _consistent_availability(status: str, source: str) -> bool:
    if status == "unavailable":
        return source == "missing"
    if status == "estimated":
        return source == "rule_estimate"
    return status == "available" and source in {"automatic", "manual"}


def _valid_lab(value: tuple[float, ...]) -> bool:
    return (
        len(value) == 3
        and all(math.isfinite(component) for component in value)
        and 0 <= value[0] <= 100
        and all(-128 <= component <= 127 for component in value[1:])
    )
