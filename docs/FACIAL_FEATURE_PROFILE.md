# FacialFeatureProfile

## Contract and scope

`FacialFeatureProfile` is the versioned, language-independent contract shared by current member analyses and future creator profiles. The current schema is `2.0`. API values, category strings, feature keys, and units do not change with the UI locale.

The profile contains only makeup-relevant geometry, visible-color estimates, quality, provenance, and explicit user corrections. It contains no identity embedding, face-recognition vector, attractiveness score, or inferred identity.

## Schema map

```text
FacialFeatureProfile (schema_version = "2.0")
├── analysis_model, analyzed_at, image_quality
├── geometry: normalized Measurement values
├── proportions: normalized/estimated Measurement values
├── categories
│   ├── face_shape, chin_geometry
│   ├── left/right_eye_shape = Unknown unless separately assessed
│   ├── left/right_eye_opening (not a complete eye-shape classification)
│   └── left/right_eyelid_type (Unconfirmed until the user supplies it)
├── colors: skin, eyes, hair → ColorEstimate
├── makeup_color_recommendations
│   ├── style_key: default | natural | neutral | party | cute
│   └── lipstick[], blush[], eyeshadow[]
├── feature_availability: per-feature status, source, quality,
│   valid range, unit, normalization, null policy, and missing reason
├── missing_features[], warnings[], limitations[]
└── user_corrected_features: stable feature key → corrected value
```

### Measurements

Each measurement has `value` (nullable), `unit`, heuristic `confidence` (nullable, 0–1), `source`, and `missing_reason`. Normalized ratios are dimensionless; fractional positions are in `[0,1]`. The UI displays fractional values as percentages, while the profile retains the original numeric fractions.

`feature_availability` defines availability separately:

- `available`: extracted or user-supplied value is available for cautious use.
- `estimated`: a value exists but is rule-derived, including facial-third estimates.
- `unavailable`: no reliable value is present; consumers must exclude it, not impute zero.
- `source`: `automatic`, `rule_estimate`, `manual`, or `missing`.
- `quality`: an engineering quality indicator, not an accuracy probability.
- `valid_range`, `unit`, `normalization`, and `missing_value_handling` describe downstream interpretation.

Feature-by-feature values and formulas are documented in [`FEATURE_DICTIONARY.md`](FEATURE_DICTIONARY.md).

Rule-derived categories such as face shape, chin geometry, and eye-opening category use `status=estimated`, `source=rule_estimate`, and the linked geometry quality indicator. They are not equivalent to verified labels. An `Unknown`, `Uncertain`, or `Unconfirmed` category is `unavailable` and must be excluded. A manually selected category is marked `available` with `source=manual`; its quality is intentionally null because a user selection is not a calibrated confidence score.

### Correction coverage

The current correction API supports face shape, left/right eye-opening categories, left/right user-confirmed eyelid type, hair-color category, and manual skin/eye HEX colors. Numeric geometry and proportion measurements are not user-correctable in this phase; chin geometry and automatic full-eye-shape labels are also not correction inputs. Consumers must use provenance and availability rather than assume that every feature has been manually verified. This is a known limitation for future matching-feature selection.

### Colors

`ColorEstimate` contains `status`, RGB, HEX, CIELAB `[L*, a*, b*]`, category, sample `quality`, `reliability`, `source`, and a caveat note. Unknown colors have null RGB/HEX/Lab. A manual selection is marked `user_corrected` and does not receive an image reliability score. Photo-derived skin values are not professional undertone labels.

### Makeup recommendations

Each suggestion includes English and Chinese names and reasons, HEX, and `relevant_features`. Skin image Lab and eye-region color are used by explainable rules. Manual skin and eye corrections re-run the recommendation rules; corrected categories and colors are persisted with their source. The separate tutorial-matching API supports `natural`, `neutral`, `party`, and `cute`; this does not imply that the makeup-color palette rules are style-specific.

## Source and correction semantics

- Landmark ratios: `automatic`.
- Threshold classifications and three mesh-derived proportion fractions: `rule_estimate`.
- User-confirmed eyelid types and changed values: `manual`.
- Missing/low-quality measurements: null value plus `unavailable`/`missing` source and a reason.
- `user_corrected_features` preserves the corrected API key and selected value. A correction updates the effective feature and dependent color suggestions.

Schema 1.0 records are upgraded in memory and persisted in schema 2.0 on retrieval or correction. Legacy eye-opening labels are moved into `left_eye_opening`/`right_eye_opening`; eye-shape fields become `Unknown`, and old thirds are marked estimates.

## Persistence, privacy, and ownership

- `POST /api/v1/analysis/face` returns this profile and 478 landmark coordinates for the current page view. The database stores only the structured profile, correction values, timestamp, analysis ID, and owner-session key; it does not store raw selfies or landmark coordinates.
- Upload spooling is closed in request cleanup. Decoded image data and temporary masks are not written to persistent storage. Analysis is performed by the BeautyMatch backend; photos are not sent to model hosts or third-party analysis services.
- `GET` returns the profile without landmarks. `PATCH` allows only whitelisted corrections. `DELETE` removes the saved analysis. Analysis API responses use `Cache-Control: no-store`.
- Ownership uses a signed anonymous browser session and blocks cross-session access. This is not formal member authentication; production account controls remain future work.

## Matching readiness

This schema is the input contract for the local matching prototype and a candidate shared contract for future creator data. The adapter validates schema 2.0; the engine compares only features allowed by the versioned availability/quality policy, reports coverage and missing reasons, and records the scoring configuration version. Prototype candidates are synthetic and generated in memory. This does not add formal member accounts, real creator profiles, or production matching.

## Redacted structure example

This is a redacted excerpt from an actual schema 2.0 response produced by the authorized local integration run. All participant-specific values have been replaced with `[REDACTED]`; these placeholders are strings, so the excerpt is intentionally not directly schema-valid. No photo, filename, participant identifier, absolute measurement, color sample, or landmark is retained here.

```json
{
  "schema_version": "2.0",
  "image_quality": {
    "width": "[REDACTED]",
    "height": "[REDACTED]",
    "format": "JPEG",
    "blur_score": "[REDACTED]",
    "mean_luminance": "[REDACTED]",
    "clipped_pixel_fraction": "[REDACTED]"
  },
  "geometry": {
    "face_length_width_ratio": {
      "value": "[REDACTED]",
      "unit": "ratio",
      "confidence": "[REDACTED]",
      "source": "automatic",
      "missing_reason": null
    }
  },
  "proportions": {
    "upper_face_fraction": {
      "value": "[REDACTED]",
      "unit": "fraction",
      "confidence": "[REDACTED]",
      "source": "rule_estimate",
      "missing_reason": null
    }
  },
  "categories": {
    "face_shape": "[REDACTED]",
    "left_eye_shape": "Unknown",
    "left_eye_opening": "[REDACTED]",
    "left_eyelid_type": "Unconfirmed"
  },
  "colors": {
    "skin": {
      "status": "estimated",
      "rgb": "[REDACTED]",
      "hex": "[REDACTED]",
      "lab": "[REDACTED]",
      "category": "[REDACTED]",
      "source": "image_estimate",
      "quality": "[REDACTED]",
      "reliability": "[REDACTED]"
    }
  },
  "feature_availability": {
    "geometry.face_length_width_ratio": {
      "status": "available",
      "source": "automatic",
      "quality": "[REDACTED]",
      "unit": "ratio",
      "valid_range": [0.0, 3.0],
      "normalization": "Distance(10,152) / distance(234,454).",
      "missing_value_handling": "Use null and exclude this feature from downstream matching; never substitute zero.",
      "missing_reason": null
    }
  },
  "user_corrected_features": "[REDACTED]",
  "warnings": [
    "landmark_visibility_unavailable",
    "photo_color_estimates_are_lighting_sensitive"
  ]
}
```
