# Facial Feature Extraction

## Runtime and coordinates

- Face geometry uses MediaPipe Face Landmarker, image mode, configured for up to five faces. Analysis proceeds only when exactly one face is detected and it returns exactly 478 landmarks.
- Pillow validates and decodes JPEG/PNG/WebP data, applies EXIF orientation, and converts to RGB. The upload is held in request memory/spooling only; the `UploadFile` is closed in `finally`, and no source image is written to application storage.
- MediaPipe normalized coordinates `(x, y, z)` are retained in the response. Pixel coordinates are `x * oriented_width` and `y * oriented_height`; x/y are not clipped.
- 2-D distance ratios use pixel coordinates, so they are scale-independent. A local horizontal axis uses landmarks 33→263; its perpendicular compensates in-plane roll for vertical projections. Yaw is not corrected; large asymmetry is rejected.
- Per-measurement `confidence` is a heuristic from image sharpness, exposure, and pose, not a MediaPipe probability or measured accuracy. The face task does not expose per-point visibility.

## Landmark map and formulas

All indexes refer to the 478-point MediaPipe Face Landmarker mesh. Distances use 2-D pixel coordinates unless stated. The complete feature inventory, ranges, and null behavior is in [`FEATURE_DICTIONARY.md`](FEATURE_DICTIONARY.md).

| Feature | Landmarks | Formula / unit |
|---|---|---|
| Face length / width | face top 10, chin 152, sides 234/454 | `distance(10,152) / distance(234,454)` |
| Jaw width ratio | 172/397 and sides 234/454 | `distance(172,397) / distance(234,454)` |
| Cheekbone width ratio | 123/352 and sides 234/454 | `distance(123,352) / distance(234,454)` |
| Chin width ratio | 176/400 and sides 234/454 | `distance(176,400) / distance(234,454)` |
| Forehead width input | 54/284 | `distance(54,284) / distance(172,397)` for face-shape rules |
| Left eye width | 33/133 | Corner-to-corner distance |
| Right eye width | 362/263 | Corner-to-corner distance |
| Left/right eye height | 159/145 and 386/374 | Absolute projection onto the local vertical axis |
| Left/right eye aspect ratio | respective corners and upper/lower points above | Local vertical eye height / eye width; opening estimate only |
| Eye width / face width | both eye corner pairs; face sides 234/454 | Mean or per-eye width / face width |
| Eye spacing ratio | inner corners 133/362 | `distance(133,362) / mean_eye_width` |
| Eye corner angle | vectors 33→133 and 362→263 | Mean corner-line angle projected onto local axes, degrees |
| Nose width ratio | alar points 98/327; face sides 234/454 | `distance(98,327) / face_width` |
| Nose length ratio | bridge 168, base 2; face top/chin 10/152 | `distance(168,2) / distance(10,152)` |
| Lip width ratio | corners 61/291; face sides 234/454 | `distance(61,291) / face_width` |
| Upper lip thickness | outer upper 0, inner upper 13 | Absolute local-vertical gap / face width |
| Lower lip thickness | inner lower 14, outer lower 17 | Absolute local-vertical gap / face width |
| Lip thickness ratio | upper/lower values above | `upper_lip_thickness / lower_lip_thickness`; null if lower is zero |
| Nose offset (yaw proxy) | nose tip 1 and eye corners 33/263 | `abs(local_horizontal(nose_tip - eye_midpoint)) / face_width` |
| Head roll | outer eye corners 33/263 | `atan2(delta_y, delta_x)` in degrees |
| Mesh upper/middle/lower segments | 10→168, 168→2, 2→152 | Segment length / sum of the three segments; always marked `rule_estimate` |
| Eye center positions | left 33/133/159/145; right 362/263/386/374; face side 234 | Local horizontal projection from face side / face width |
| Nose tip position | nose tip 1, top 10 and chin 152 | Local vertical projection from point 10 / mesh face height |
| Mouth center position | lip inner points 13/14, top 10 and chin 152 | Local vertical projection from point 10 / mesh face height |

### Facial thirds and hairline

Landmark 10 is the upper mesh boundary, **not a reliably detected natural hairline**. Therefore the three displayed segment fractions are preserved as rule-based estimates, and `true_upper_face_fraction` is marked unavailable. They must not be presented as reliable anatomical thirds or used as a high-confidence matching signal.

### Eye terminology

The two eye aspect ratios describe eye-opening geometry only. They are never used as complete eye-shape or eyelid classification. Automatic `left_eye_shape` and `right_eye_shape` stay `Unknown`; opening categories are a separate rule estimate. Left/right eyelid type remains `Unconfirmed` until the user selects a category.

## Classification rules

Thresholds are configured in [`backend/app/analysis/rules.json`](../backend/app/analysis/rules.json); they are engineering heuristics, not empirically calibrated boundaries.

Rule-derived face-shape, chin-geometry, and eye-opening category values are marked `estimated` and carry the linked geometric quality indicator in `feature_availability`. `Unknown`, `Uncertain`, and `Unconfirmed` values are unavailable. A downstream consumer must set its own explicit quality policy; availability by itself does not make an estimate suitable for matching.

- Face shape uses face length/width, jaw/cheek width, cheek/jaw width, and forehead/jaw width. Current rules are applied in order: oblong at length/width ≥1.55; square when jaw/cheek ≥0.88 and within 0.08 of 1; heart when cheek/jaw ≥1.18 and forehead/jaw ≥1.08; round at length/width ≤1.24; oval at length/width ≥1.32 and cheek/jaw ≥1 but below oblong; otherwise `Unknown`. Low heuristic quality (<0.45) also returns `Unknown`.
- Chin width/face width <0.16 → “Narrow chin”; >0.29 → “Broad chin”; otherwise “Rounded/average chin”. This is a geometric label only.
- Eye-opening rule: aspect ratio <0.205 → narrow; >0.335 → round opening; near either boundary → `Uncertain`; otherwise average opening. This rule does not infer a crease.
- User-confirmed eyelid values: `Monolid`, `Double eyelid`, `Hooded`, `Inner double eyelid`, `Uncertain`, or `Unconfirmed`. Stored enum strings are language-independent.

## Skin and iris color

- OpenCV samples three face-relative elliptical regions: forehead and both cheeks. Samples are clipped to a face-oval polygon and exclude eye and mouth regions. The forehead sample still depends on a mesh boundary and may be unreliable with bangs, hair, or heavy makeup.
- RGB is converted to float OpenCV CIELAB. Values outside L* 12–94 and clipped pixels are rejected; pixels farther than ΔE-like Lab distance 24 from the sample median are treated as outliers. The median RGB and Lab values are returned. This is a photo sample, not intrinsic skin color, professional undertone, or calibrated colorimetry.
- Iris sampling uses an annulus around centers 468/473 and boundary indexes 469–472/474–477. The pupil center is avoided; very dark and bright samples are excluded. Fewer than five useful pixels or low-light samples return `Unknown`. Low-saturation samples are treated conservatively; the eye-category thresholds are image-color heuristics and may be affected by contacts/reflections.
- Color `quality` is a sample count/spread indicator, not probability. `reliability` is labeled low/moderate/usable. RGB, HEX, and CIELAB are kept together when available.

## Hair color

The optional model is MediaPipe Hair Segmenter `hair_segmenter.tflite`, published by `litert-community` under Apache-2.0. Its immutable revision and SHA-256 are pinned in `backend/scripts/download_hair_model.py`. Install locally with `python scripts\download_hair_model.py` from `backend`.

The backend runs MediaPipe Image Segmenter in image mode with category and confidence masks. Only category 1 (hair) pixels above 0.55 confidence are used; the mask is eroded, the detected face oval is excluded, and shadow/highlight/clipped pixels are filtered before robust OpenCV RGB/HEX/CIELAB sampling. A color category and heuristic reliability indicator are returned only when enough usable pixels remain. A missing model, small/uncertain mask, dye, occlusion, or difficult lighting leaves the value Unknown and available for manual correction. This is not a validated hair-color classifier.

## Makeup suggestions

Three lipstick, blush, and eyeshadow options are chosen by explainable rules. Skin Lab `a*`/`b*` guide lipstick/blush palette families; iris Lab/category guides eyeshadow, and manually corrected colors feed the same rules. If a color is unavailable, the response explicitly notes limited personalization and uses only available eye/face features. Suggestions include English/Chinese names and reasons, HEX, and stable relevant feature keys. They are preference-led ideas, not scientific conclusions. Tutorial matching supports `natural`, `neutral`, `party`, and `cute`; style-specific makeup-color palette rules are not implemented.

## Pose, quality, and errors

| Check | Current rule | Behavior |
|---|---:|---|
| File size | 10 MiB default, `MAX_UPLOAD_BYTES` override | HTTP 413 |
| Minimum dimensions | 256 × 256 | HTTP 422 |
| Maximum dimensions/pixels | 6000 per side, 24 million pixels | HTTP 413 |
| Blur | Laplacian variance ≥25 | HTTP 422 below threshold |
| Mean luminance | OpenCV grayscale Lab L in 35–225 | HTTP 422 outside range |
| Clipped pixels | ≤0.35 fraction of all pixels | HTTP 422 above threshold |
| Roll | absolute eye-line roll ≤15° | HTTP 422 above threshold |
| Yaw proxy | nose offset / face width ≤0.18 | HTTP 422 above threshold |
| Face count | exactly one; detector checks up to five | HTTP 422 otherwise |

These are starting engineering thresholds. Global-image quality checks cannot guarantee face-region quality, and the task cannot reliably detect partial occlusion.
