# Feature Dictionary

This is the stable, language-independent feature inventory for `FacialFeatureProfile` schema 2.0 and a future shared creator profile. API keys and category values are not translated. Current values are estimates for makeup inspiration, not accuracy-validated measurements or identity data.

## Normalized geometry

For distance features, all points are MediaPipe Face Landmarker indexes. `d(a,b)` is the 2-D pixel Euclidean distance after EXIF orientation. `W = d(234,454)` is mesh face width; `H = d(10,152)` is mesh top-to-chin height. Local horizontal is 33→263; local vertical is its perpendicular. Valid ranges are conservative schema bounds, not clinical or population norms.

| API key | Landmarks and computation | Unit / valid range | Normalization and missing handling |
|---|---|---|---|
| `geometry.face_length_width_ratio` | `d(10,152) / W` | ratio / [0,3] | Dimensionless image ratio; null if face width/height is degenerate; exclude null. |
| `geometry.jaw_width_ratio` | `d(172,397) / W` | ratio / [0,1] | Jaw width normalized by face width; null if W is zero. |
| `geometry.cheekbone_width_ratio` | `d(123,352) / W` | ratio / [0,1] | Cheek width normalized by face width; null if W is zero. |
| `geometry.chin_width_ratio` | `d(176,400) / W` | ratio / [0,1] | Chin width normalized by face width; null if W is zero. |
| `geometry.left_eye_aspect_ratio` | local-vertical gap `159–145` / `d(33,133)` | ratio / [0,1] | Opening height normalized by same-eye width; opening only, never full eye shape. |
| `geometry.right_eye_aspect_ratio` | local-vertical gap `386–374` / `d(362,263)` | ratio / [0,1] | Opening height normalized by same-eye width; null if eye width is degenerate. |
| `geometry.eye_width_face_ratio` | Mean `d(33,133)` and `d(362,263)` / W | ratio / [0,1] | Mean eye width normalized by face width. |
| `geometry.left_eye_width_face_ratio` | `d(33,133) / W` | ratio / [0,1] | Left eye width normalized by face width. |
| `geometry.right_eye_width_face_ratio` | `d(362,263) / W` | ratio / [0,1] | Right eye width normalized by face width. |
| `geometry.left_eye_height_face_ratio` | local-vertical gap `159–145` / W | ratio / [0,1] | Left eye opening height normalized by face width. |
| `geometry.right_eye_height_face_ratio` | local-vertical gap `386–374` / W | ratio / [0,1] | Right eye opening height normalized by face width. |
| `geometry.eye_spacing_ratio` | `d(133,362) / mean_eye_width` | ratio / [0,3] | Inner-corner spacing normalized by mean eye width. |
| `geometry.eye_corner_angle_degrees` | Mean projected angles of 33→133 and 362→263 | degrees / [-90,90] | In-plane roll is removed by local axes; null only for invalid geometry. |
| `geometry.nose_width_ratio` | `d(98,327) / W` | ratio / [0,1] | Alar width normalized by face width. |
| `geometry.nose_length_ratio` | `d(168,2) / H` | ratio / [0,1] | Bridge-to-base distance normalized by mesh face height. |
| `geometry.lip_width_ratio` | `d(61,291) / W` | ratio / [0,1] | Lip corner distance normalized by face width. |
| `geometry.upper_lip_thickness` | Absolute local-vertical gap 0–13 / W | face-width ratio / [0,1] | Relative upper lip height; expression affects landmarks. |
| `geometry.lower_lip_thickness` | Absolute local-vertical gap 14–17 / W | face-width ratio / [0,1] | Relative lower lip height; expression affects landmarks. |
| `geometry.lip_thickness_ratio` | Upper lip thickness / lower lip thickness | ratio / [0,10] | Null with reason if lower lip measurement is zero. |
| `geometry.nose_offset_ratio` | `abs(local_horizontal(1 - midpoint(33,263))) / W` | ratio / [0,1] | Frontal-pose/yaw proxy; yaw is not corrected. |
| `geometry.head_roll_degrees` | `atan2` of 33→263 eye line | degrees / [-90,90] | In-plane head roll estimate. |
| `proportions.upper_face_fraction` | `d(10,168) / [d(10,168)+d(168,2)+d(2,152)]` | fraction / [0,1] | Always `rule_estimate`; point 10 is not a reliable hairline. |
| `proportions.middle_face_fraction` | `d(168,2) / sum(mesh-third segments)` | fraction / [0,1] | Always `rule_estimate`; retain raw fraction, do not claim anatomical thirds. |
| `proportions.lower_face_fraction` | `d(2,152) / sum(mesh-third segments)` | fraction / [0,1] | Always `rule_estimate`; retain raw fraction, do not claim anatomical thirds. |
| `proportions.left_eye_center_x` | Mean left-eye point 33/133/159/145 projected from 234 / projected 234→454 span | face-width fraction / [0,1] | Local horizontal position within mesh face width. |
| `proportions.right_eye_center_x` | Mean right-eye point 362/263/386/374 projected from 234 / projected 234→454 span | face-width fraction / [0,1] | Local horizontal position within mesh face width. |
| `proportions.nose_tip_y` | Point 1 projected from point 10 / projected 10→152 span | face-height fraction / [0,1] | Relative to mesh top/chin, not hairline. |
| `proportions.mouth_center_y` | Mean points 13/14 projected from point 10 / projected 10→152 span | face-height fraction / [0,1] | Relative to mesh top/chin, not hairline. |

All geometric measurements have a `source` (`automatic` or `rule_estimate`), heuristic `confidence`, and null reason where applicable. Normalized values outside a conservative range are excluded by downstream consumers; values are not clamped into a plausible range.

## Categorical facial features

| Key | Values / computation | Source and null handling |
|---|---|---|
| `categories.face_shape` | `Oval`, `Round`, `Square`, `Heart`, `Oblong`, `Unknown`; rules use face length/width, jaw/cheek ratio, cheek/jaw ratio, forehead/jaw ratio. | `rule_estimate`; borderline or low-quality output is Unknown. |
| `categories.chin_geometry` | `Narrow chin`, `Broad chin`, `Rounded/average chin`; width ratio thresholds 0.16 and 0.29. | `rule_estimate`; Unknown when geometry is unusable. |
| `categories.left_eye_shape` | `Unknown` automatically. | Full eye shape is not inferred from eye aspect ratio. |
| `categories.right_eye_shape` | `Unknown` automatically. | Full eye shape is not inferred from eye aspect ratio. |
| `categories.left_eye_opening` | `Narrow eye opening`, `Average eye opening`, `Round eye opening`, `Uncertain`; left eye aspect ratio and 0.015 boundary margin. | `rule_estimate`; user may correct this separate opening category. |
| `categories.right_eye_opening` | Same controlled values, from right eye aspect ratio. | `rule_estimate`; user may correct this separate opening category. |
| `categories.left_eyelid_type` | `Monolid`, `Double eyelid`, `Hooded`, `Inner double eyelid`, `Uncertain`, `Unconfirmed`. | Manual only; no automatic estimate. |
| `categories.right_eyelid_type` | Same controlled values as left. | Manual only; no automatic estimate. |

## Color features

| Key | Region and method | Unit / valid range | Missing handling |
|---|---|---|---|
| `colors.skin` | Median of three face-relative forehead/cheek elliptical regions, clipped to face polygon; remove eyes/mouth, L* outside 12–94, clipped pixels, and Lab outliers. | RGB per channel [0,255]; HEX `#RRGGBB`; CIELAB L* [0,100], a*/b* approximately [-128,127]. | Null RGB/HEX/Lab, `status=unknown`, source `unavailable`; do not infer undertone. |
| `colors.eyes` | Median pixels from iris annuli centered at 468/473 using boundary rings 469–472 and 474–477; pupil center avoided. | Same RGB/HEX/Lab ranges. | Null if too dark, too few pixels, or not reliably visible. |
| `colors.hair` | Optional MediaPipe Hair Segmenter category-1 mask, confidence threshold 0.55, face polygon excluded, mask eroded; robust median of valid mask pixels. | Same RGB/HEX/Lab ranges; category `Black`, `Dark brown`, `Brown`, `Light brown`, `Blonde`, `Red`, `Gray`, `White`, `Other`, `Unknown`. | Unknown if model absent, mask insufficient, or samples unusable; manual category correction supported. |

`quality` is a sample-count/spread or segmentation heuristic in [0,1], not correctness probability. `reliability` is `low`, `moderate`, `usable`, or `not_assessed`. Camera/lighting effects mean that color is photo-specific, not intrinsic personal color.

## Quality, provenance, and correction metadata

- `feature_availability` contains each feature's `status` (`available`, `estimated`, `unavailable`), `source` (`automatic`, `rule_estimate`, `manual`, `missing`), quality, unit, legal range, normalization, missing-value handling, and reason.
- `image_quality` stores image size/format, blur proxy, mean luminance, clipped-pixel fraction, and warnings.
- `user_corrected_features` stores corrected stable keys. The effective category/color and `feature_availability` are updated; skin/eye color corrections rerun dependent makeup suggestions.
- `missing_features` uses stable feature codes. Missing means null/unavailable, not a numeric zero or a default category.
- Recommendation keys are `lipstick`, `blush`, `eyeshadow`. Each option has bilingual label/reason, HEX, and `relevant_features`. Tutorial matching supports `natural`, `neutral`, `party`, and `cute`; separate style-specific makeup-color generation is not implemented.

No identity embedding, face-match vector, or attractiveness score is permitted in this contract.

## Identifier and matching-readiness audit

The stable feature identifier is the language-independent profile path in the first column of the tables above (for example `geometry.jaw_width_ratio` or `colors.skin`). A color identifier points to a typed color object containing RGB channels, HEX, CIELAB, category, provenance, sample quality, and reliability; it is not one interchangeable scalar. Recommendation `relevant_features` are evidence references, not extra facial measurements.

| Feature family | Data type and unit | Range, normalization, source, and availability | Quality and missing handling | User correction support |
|---|---|---|---|---|
| `geometry.*` | Nullable float measurements; ratio/degrees as listed | Per-feature ranges and landmark formulas are listed above; source is automatic; `feature_availability` stores status and normalization | `Measurement.confidence` is an engineering heuristic. Null/unavailable values must be excluded, never imputed. | No direct numeric correction in this phase. |
| `proportions.*` | Nullable float measurements; fractions as listed | Per-feature range and mesh-coordinate normalization are listed above; mesh thirds are `rule_estimate` | Same confidence indicator; null/unavailable values excluded. Facial thirds remain estimates because no true hairline is detected. | No direct numeric correction in this phase. |
| `categories.*` | Stable controlled string; unit/range are not numeric and are represented as N/A, with allowed values documented above | Rule labels use `estimated`/`rule_estimate`; explicit Unknown/Uncertain/Unconfirmed uses `unavailable`/`missing`; corrected values use `available`/`manual` | Rule-category quality is derived from its linked geometric measurement confidence; unavailable labels must be skipped, not converted to a category. | Face shape, eye opening, and eyelid categories are correctable; chin geometry and automatic full-eye-shape labels are not correction inputs. |
| `colors.skin`, `colors.eyes`, `colors.hair` | Structured color estimate: RGB integer triplet, HEX string, CIELAB float triplet, category string | RGB channel range [0,255]; CIELAB ranges are specified above; photo model source is `automatic`, correction source is `manual` | Sample/mask quality is not correctness probability. Unknown colors have null color values and are excluded. | Skin/eye HEX and hair category are correctable; manual colors do not receive image-derived reliability. |
| `image_quality.*` | Numeric input-quality metadata, not a facial matching feature | Units/ranges are described by image validation and API schemas | Used to qualify image extraction; do not compare people by image-quality values. | Not user-correctable. |

`feature_availability` is the authoritative per-feature gate. The local matching adapter excludes unavailable, malformed, out-of-range, or below-threshold features and applies the versioned experimental quality policy to image-derived inputs, including entries marked `available`. Estimated values use an explicit configured multiplier and threshold. A populated value alone is not proof of reliability. Manual correction coverage is intentionally partial; do not imply that raw measurements are user-verified.

Color subfields are identified within their parent typed objects (`colors.skin.lab`, for example) for explanation/recommendation provenance. Their availability and quality are inherited from the parent `colors.skin` estimate. They are not independent sensor outputs.
