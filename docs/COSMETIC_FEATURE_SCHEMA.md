# Cosmetic Product Feature Schema

## Status and scope

Phase 5.3 adds a versioned feature profile to the existing `products` record. It does not create a duplicate product table or implement product recommendation scoring. Product identity, category, shade name, locale, tags, publication status, provenance, source URL, prices, and shopping links remain in the existing catalog columns and related tables. `feature_profile_json` stores the optional profile described here.

The current profile version is `1.0`. Unknown values remain null, empty, or explicitly marked `unknown`; import must not infer missing facts. Product details and sampled colors are not guarantees of in-use appearance or personalized shade match.

## Profile shape

```json
{
  "schema_version": "1.0",
  "shade_code": null,
  "representative_color": {
    "source": "unknown",
    "hex": null,
    "rgb": null,
    "lab": null,
    "color_family": "unknown",
    "source_url": null
  },
  "finish_tags": [],
  "texture_tags": [],
  "makeup_style_tags": [],
  "compatibility_attributes": {
    "documented_color_families": [],
    "documented_facial_feature_claims": [],
    "proposed_rules": []
  },
  "feature_availability": {},
  "verification_status": "unverified",
  "last_verified_at": null
}
```

The API fills omitted availability entries as `unknown`. The accepted keys are `shade_name`, `shade_code`, `representative_color`, `finish_tags`, `texture_tags`, `makeup_style_tags`, `compatibility.documented_color_families`, `compatibility.documented_facial_feature_claims`, and `compatibility.proposed_rules`. An availability record has a status, source, optional public HTTPS `source_url`, and optional timezone-aware `verified_at`.

The profile is validated by Pydantic before import and again when returned by the product API. Unsupported keys, enum values, malformed colors, invalid provenance, inconsistent availability, duplicate tags, and invalid timestamps are rejected. Consult [COSMETIC_FEATURE_DICTIONARY.md](./COSMETIC_FEATURE_DICTIONARY.md) for all stable identifiers, ranges, provenance, and missing-value rules.

## Color representation

- HEX is normalized to uppercase `#RRGGBB`.
- RGB is an integer triplet with each channel in `[0, 255]`.
- CIELAB is a triplet using OpenCV's `COLOR_RGB2LAB` conversion from normalized sRGB float input, matching the existing user-photo color pipeline. `L*` is `[0, 100]`; `a*` and `b*` are `[-128, 127]`.
- When HEX or RGB is supplied, the other representation and CIELAB are derived. If more than one representation is supplied, they must agree within the validation tolerance.
- Source-derived and manufacturer-provided color values require a public HTTPS source URL. Manual estimates are distinct from manufacturer facts; unknown colors carry no fabricated numeric values.
- A digital swatch may differ from packaging, display rendering, lighting, application, or the wearer's skin. It does not establish a guaranteed color result.

## Product categories

The stable category keys are `lipstick`, `lip_gloss`, `blush`, `eyeshadow`, `foundation`, `concealer`, `eyeliner`, `mascara`, `contour`, `highlighter`, `eyebrow`, `setting_powder`, and `other`.

Color, finish, texture, and style attributes are optional by category. Missing or inapplicable fields stay absent or are marked `not_applicable`; not every product requires a color or shade. In particular, foundation and concealer records do not imply a verified exact skin-tone match.

## Provenance and publication

Product-level `data_source` is `creator_submitted`, `editorial`, or `synthetic`. Synthetic products must remain drafts and cannot include real product source URLs, shopping links, reference prices, or verified feature claims. They are excluded from public listings by the existing published-status filter.

Feature-level availability distinguishes factual `available` values from `unknown`, `not_applicable`, and `proposed_rule`. `proposed_rule` is experimental recommendation logic and must never be represented as a product fact. Real product profiles cannot contain synthetic feature sources. Published products must have traceable product provenance; when a feature profile is supplied for publication, it also needs a verification status and timestamp.

Timestamps must include a timezone and cannot be in the future. A missing `last_verified_at` remains null; import does not assign a made-up review date.

## Phase 5.4 input boundary (not implemented)

The planned product ranker may consume the user's FacialFeatureProfile schema 2.0, existing makeup color recommendations, selected makeup style, product category and feature profile, per-feature availability/quality, latest currency-specific reference price, and a tutorial-product relationship. Tutorial relevance must be based on a recorded relationship with evidence, not inferred from YouTube metadata.

The proposed experimental score is:

`0.4 × Color Compatibility + 0.3 × Style Compatibility + 0.2 × Product Feature Compatibility + 0.1 × Tutorial Relevance`.

This phase only defines the data inputs; no score is computed here. Lip, blush, and eyeshadow can use color, style, documented finish/texture, and evidenced tutorial relevance when those inputs exist. Foundation and concealer must not promise exact skin-tone matching; color scoring for them is unavailable until a separately validated method exists. Non-color categories may mark color as not applicable. Missing dimensions must not be silently treated as a perfect score; the future ranker must define and test how unavailable dimensions affect eligibility and score coverage before release.

## Migration and compatibility

Alembic revision `20261213_0006` adds nullable `products.feature_profile_json`. It preserves existing product rows and all analysis records. A null profile is valid for pre-existing products and products whose feature facts have not been collected. SQLite remains the isolated test backend; the migration target is the configured database only.
