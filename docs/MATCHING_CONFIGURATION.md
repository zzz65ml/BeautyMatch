# Matching Configuration

## Status and versioning

`backend/app/recommendations/matching_config_v1.json` is the authoritative configuration for `matching-experimental-v1`. Every value in this file is an experimental starting parameter, not a statistically calibrated or scientifically validated threshold. Changes that alter feature eligibility, distances, group weights, coverage, category/style compatibility, or ranking must create a new configuration version and retain the prior file for reproducibility.

The overall formula is fixed:

```text
overall = 0.7 * facial_feature_similarity
        + 0.3 * makeup_style_similarity
```

The configuration loader validates the formula, total feature-group weight, each group's internal feature weights, category matrices, and the style matrix before use.

## Feature groups and initial weights

| Group | Weight | Included schema 2.0 feature identifiers |
|---|---:|---|
| Face geometry | 0.25 | `geometry.face_length_width_ratio`, `geometry.jaw_width_ratio`, `geometry.cheekbone_width_ratio`, `geometry.chin_width_ratio` |
| Eye geometry | 0.25 | Left/right eye aspect ratios, `geometry.eye_width_face_ratio`, `geometry.eye_spacing_ratio`, `geometry.eye_corner_angle_degrees`, and manually confirmed left/right eyelid categories |
| Facial proportions | 0.15 | `proportions.left_eye_center_x`, `proportions.right_eye_center_x`, `proportions.nose_tip_y`, `proportions.mouth_center_y` |
| Skin color | 0.15 | `colors.skin` CIELAB |
| Lip features | 0.10 | `geometry.lip_width_ratio`, `geometry.upper_lip_thickness`, `geometry.lower_lip_thickness` |
| Nose features | 0.05 | `geometry.nose_width_ratio`, `geometry.nose_length_ratio` |
| Iris color | 0.03 | `colors.eyes` CIELAB |
| Hair color | 0.02 | `colors.hair` CIELAB, with a controlled hair-category fallback when Lab is unavailable |

Within-group weights and per-feature tolerances are stored alongside each feature in the versioned JSON. They are intentionally feature-specific. For example, the face length/width ratio has tolerance 0.18, eye spacing ratio 0.12, eye-corner angle 8 degrees, skin Delta E 20, and iris Delta E 16. These values are prototype design assumptions, not values estimated from the two-photo Phase 2.2 comparison.

Face shape, chin geometry, and eye-opening categories are configured only as a fallback when that group's continuous geometric features are unavailable. This avoids counting a rule-derived category and the measurements that produced it as independent evidence. Eye aspect ratios are expression-sensitive and receive an additional configured quality multiplier. `left_eye_shape` and `right_eye_shape` remain excluded because schema 2.0 does not automatically infer complete eye shape.

The `upper_face_fraction`, `middle_face_fraction`, and `lower_face_fraction` mesh segments are excluded from matching. The mesh top is not a reliable natural hairline, and these segments can duplicate face-length information. Relative eye, nose, and mouth positions remain available as explicitly named mesh-relative proportions.

## Quality and eligibility defaults

The experimental defaults in `quality` and `eligibility` are:

- Minimum automatic feature quality: 0.45.
- Minimum estimated feature quality: 0.65.
- Minimum color quality: 0.35.
- Manual value quality fallback: 0.80. This is a matching weight only, not a confidence or correctness claim.
- Estimated-source multiplier: 0.75.
- Expression-sensitive multiplier: 0.60.
- Minimum feature coverage: 0.60.
- Minimum quality-weighted coverage: 0.50.
- Minimum comparable features: 3 across at least 2 groups.
- Maximum returned recommendations: 5.
- Minimum feature similarity shown in a positive feature-specific explanation: 0.70.

Unavailable and missing features are excluded, never replaced with zero. Unknown, Uncertain, and Unconfirmed categories are not eligible. The matching adapter rejects profiles that do not validate as FacialFeatureProfile schema 2.0 and excludes values outside the configured ranges.

## Categorical and style compatibility

All categorical compatibility values are explicit in `category_compatibility`; no implicit partial match is applied. Unknown states are excluded rather than looked up in these matrices. The values express prototype preference rules only.

The four styles (`natural`, `neutral`, `party`, `cute`) use an explicit symmetric compatibility matrix. Exact style is 1.0, configured incompatible styles can be 0.0, and partial compatibility is a configurable value. Missing style tags do not count as an exact match.

## Reproducibility

Every result carries `config_version`. Tests should load this same configuration rather than duplicate weights or tolerances in code. Evaluation reports must state the configuration version and must describe synthetic experiments as logic checks, not real-world recommendation performance.
