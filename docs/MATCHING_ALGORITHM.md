# Matching Algorithm

## Input contract

The matching prototype accepts only a validated `FacialFeatureProfile` with `schema_version = "2.0"`. Stable identifiers, units, availability, provenance, quality, ranges, and correction semantics come from the existing profile and [`FEATURE_DICTIONARY.md`](FEATURE_DICTIONARY.md). A populated value alone is not evidence that it is eligible.

The initial feature map is versioned in [`MATCHING_CONFIGURATION.md`](MATCHING_CONFIGURATION.md). It uses normalized ratios, selected relative positions, structured color Lab values, and limited controlled categories already present in schema 2.0. It excludes the unavailable true upper-face fraction, mesh-derived facial thirds, full eye-shape labels, nose-offset/yaw proxy, and redundant lip-thickness ratio.

## Numeric similarity

For configured numeric feature `i`, with values `x_i` and `y_i`, configured tolerance `t_i`, and valid input range:

```text
s_i = max(0, 1 - d_i / t_i)
```

`d_i = abs(x_i - y_i)` for linear features. Angles use the shortest orientation difference for their configured period:

```text
d_i = abs((x_i - y_i + period / 2) mod period - period / 2)
```

For the face-mesh eye-line angle, the period is 180 degrees. Non-finite or out-of-range values are rejected by the pure similarity function and excluded by the profile adapter; the similarity result is always in `[0,1]`.

## Color similarity

Color samples are compared only when both sides contain valid CIELAB triples:

```text
DeltaE76 = sqrt((L1-L2)^2 + (a1-a2)^2 + (b1-b2)^2)
s_color = max(0, 1 - DeltaE76 / configured_delta_e_tolerance)
```

The skin, iris, and hair tolerances are separate experimental values. Color category fallback is limited to hair when a Lab triple is unavailable. Skin image color is not interpreted as intrinsic skin tone or a professional undertone.

## Category compatibility

Categorical features use explicit symmetric matrices in the versioned config:

```text
s_category = compatibility_matrix[key][user_value][candidate_value]
```

There is no implicit match for unequal values. Unknown, Uncertain, and Unconfirmed are excluded (`None` similarity). Face-shape, chin-geometry, and eye-opening categories are fallbacks only when their corresponding continuous group has no comparable numeric feature. User-confirmed eyelid categories are distinct from eye-opening geometry and may be compared without claiming a complete eye-shape classification.

All tolerances and compatibility scores are experimental rules, not calibrated measures of real-world makeup suitability. Subsequent sections of this document are extended with quality weighting, coverage, ranking, and evaluation as those phases are implemented.
