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

All tolerances and compatibility scores are experimental rules, not calibrated measures of real-world makeup suitability.

## Quality-aware aggregation and missing data

The adapter treats `feature_availability` as the authoritative gate. Values marked unavailable, missing, unknown, uncertain, unconfirmed, malformed, or outside the declared range do not enter a similarity numerator or denominator. Missing values are not assigned a zero similarity.

For each comparable feature, the conservative pair quality is the lower of the user's effective quality and candidate's effective quality:

```text
q_i = min(q_user_i, q_candidate_i)
```

Automatic values must meet the configured automatic threshold; estimated values must meet the higher estimated threshold and receive the configured rule-estimate multiplier. Manual values with no image quality use the configured manual weighting fallback, which is not an accuracy estimate. Expression-sensitive eye-opening ratios receive a further quality multiplier. Color quality uses its own threshold.

For configured group weight `W_g` and within-group feature weight `u_i`, effective contribution weight is `W_g * u_i * q_i`. Facial similarity follows the required quality-weighted form:

```text
F = sum(W_g * u_i * q_i * s_i) / sum(W_g * u_i * q_i)
```

If the denominator is zero, facial similarity is unavailable (`null`), not a normal score. A group's similarity uses the same weighted average over its comparable members. Rule-derived face shape/chin/eye-opening categories are evaluated only if no comparable continuous numeric feature exists in their group; when continuous evidence is used, these correlated fallback categories are listed as excluded to avoid duplicate evidence.

Coverage makes partial groups visible:

```text
feature_coverage = sum(W_g * sum(u_i for comparable i in group g))
quality_weighted_coverage = sum(W_g * sum(u_i * q_i for comparable i in group g))
```

Both coverages are in `[0,1]`. A group with one available value receives only that feature's configured share of the group coverage; missing features do not cause the available members to be renormalized into full group coverage. The prototype also requires the configured minimum number of comparable features and groups. These coverage and quality thresholds are experimental gates, not empirically validated cutoffs.

## Tutorial style, overall score, and ranking

Style is evaluated per tutorial from its configured style tags, not as a creator-wide preference:

```text
S = max(compatibility[selected_style][tutorial_tag])
```

An empty tag list yields no style score and excludes that tutorial. A zero matrix entry remains a valid `0.0` score with an incompatibility warning; it is not silently treated as an exact or partial match. Multiple tags use the best explicit compatibility value.

For candidates meeting facial coverage/quality requirements and containing style tags:

```text
overall = 0.7 * F + 0.3 * S
```

Both components and the overall score use `[0,1]`. Results sort by overall score descending, quality-weighted feature coverage descending, feature coverage descending, then stable creator and tutorial IDs ascending. The API returns at most the configured Top 5. Candidates with insufficient facial evidence do not receive a normal overall score and are excluded from the ranked list.

## Evidence-based explanations

An explanation is built only from `FeatureMatch` entries that participated in the score and meet the configured explanation threshold. The reason includes the underlying stable feature identifiers for traceability. The selected style reason is derived from the exact tutorial style score. Excluded features retain explicit reasons; an unavailable hair estimate can be surfaced as unavailable, never as a color match. No identity likelihood, attractiveness rating, or accuracy claim is produced.

The engine currently accepts only records explicitly marked as synthetic. Synthetic ranking behavior validates formulas and deterministic mechanics; it does not establish user preference, real creator suitability, recommendation relevance, or real-world accuracy.

## Synthetic prototype catalog

The local catalog is generated by [`synthetic_dataset.py`](../backend/app/recommendations/synthetic_dataset.py) with a fixed seed and dataset version. It contains 20 synthetic creator profiles and 100 synthetic tutorials. Each profile is validated against schema 2.0 before it is adapted for scoring. Generated records explicitly carry synthetic provenance; their colors come from fixed illustrative RGB palettes converted to CIELAB, not from photos. Missing and low-quality samples are intentional test cases. The catalog is generated in memory and is not persisted as creator or user data.
