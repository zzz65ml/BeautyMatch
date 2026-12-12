"""Makeup aesthetics are preferences, never facial measurements or identity labels."""
from typing import Literal, Sequence, get_args

from pydantic import BaseModel, ConfigDict, Field, model_validator

ActiveStyle = Literal["natural", "clean_girl", "soft_glam", "cute", "cool_tone", "baddie"]
HistoricalStyle = Literal["natural", "clean_girl", "soft_glam", "cute", "cool_tone", "baddie", "neutral", "party"]
ACTIVE_STYLES = get_args(ActiveStyle)
LEGACY_STYLES = ("neutral", "party")
OptionalTag = Literal[
    "aesthetic:korean_inspired", "aesthetic:douyin_inspired", "aesthetic:thai_inspired",
    "aesthetic:japanese_inspired", "aesthetic:mood_makeup", "aesthetic:bambi_eyes", "aesthetic:doll_eyes",
    "technique:winged_eyeliner", "technique:eye_brightening", "technique:rosy_cheeks",
    "technique:glossy_lips", "technique:lip_overlining", "technique:soft_contour",
    "technique:defined_lashes", "technique:nose_shading", "technique:dewy_base", "technique:matte_base",
    "preference:beginner_friendly", "preference:no_foundation", "preference:everyday",
    "preference:party_ready", "preference:eye_focused", "preference:lip_focused",
    "preference:warm_tone", "preference:cool_tone",
]


class TagEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    tag: OptionalTag
    supported: bool
    evidence_kind: Literal["observed_technique", "tutorial_suitability", "product_attribute", "manual_preference"]
    source_reference: str = Field(min_length=1, max_length=2048)
    review_status: Literal["pending", "approved", "rejected"] = "pending"


class TutorialAnnotations(BaseModel):
    model_config = ConfigDict(extra="forbid")
    primary_style: ActiveStyle | None = None
    review_status: Literal["pending", "approved", "rejected"] = "pending"
    source_reference: str | None = Field(default=None, min_length=1, max_length=2048)
    tags: list[TagEvidence] = Field(default_factory=list, max_length=25)

    @model_validator(mode="after")
    def validate_evidence(self):
        if self.review_status == "approved" and not self.source_reference:
            raise ValueError("Approved classifications require source evidence.")
        if len({item.tag for item in self.tags}) != len(self.tags):
            raise ValueError("Tag evidence must be unique, including negative evidence.")
        if any(item.evidence_kind == "product_attribute" for item in self.tags):
            raise ValueError("Product attributes belong to products, not tutorials.")
        return self


def tag_compatibility(
    selected: Sequence[str],
    evidence: Sequence[TagEvidence],
    minimum_coverage: float = 0.5,
) -> tuple[float | None, float]:
    """Normalize over reviewed known tags; fall back below 50% coverage."""
    selected = set(selected)
    if not selected.issubset(get_args(OptionalTag)):
        raise ValueError("Unsupported optional tag.")
    if not selected:
        return None, 0.0
    known = {}
    for item in evidence:
        if item.review_status == "approved" and item.tag in selected:
            if item.tag in known and known[item.tag] != item.supported:
                raise ValueError("Conflicting tag evidence.")
            known[item.tag] = item.supported
    coverage = len(known) / len(selected)
    if not known or coverage < minimum_coverage:
        return None, coverage
    return sum(known.values()) / len(known), coverage
