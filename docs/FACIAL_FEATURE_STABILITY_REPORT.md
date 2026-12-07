# Facial Feature Stability Report

## Scope and privacy

This is a local, two-photo smoke comparison using two explicitly authorized photos of the same participant under daylight and indoor conditions. The real MediaPipe Face Landmarker and configured hair segmenter ran on both photos. The report stores only anonymized pairwise differences and category-consistency flags: it contains no image, filename, participant identifier, raw landmark coordinates, absolute color sample, or full feature profile.

This is one participant and two images. It is not a statistical stability study, accuracy estimate, calibration set, or evidence of population performance. The measurements cannot isolate lighting from pose, expression, camera processing, or other capture differences.

## Observed continuous-feature differences

Geometry and proportion values are absolute pairwise differences between the two extracted profiles. Ratios/fractions are dimensionless; angle is in degrees.

| Feature | Absolute difference |
|---|---:|
| Face length-to-width ratio | 0.01034 |
| Jaw width ratio | 0.01678 |
| Left eye aspect ratio | 0.03328 |
| Right eye aspect ratio | 0.04422 |
| Eye spacing ratio | 0.01521 |
| Eye corner angle | 0.1117° |
| Nose width ratio | 0.00957 |
| Lip width ratio | 0.00361 |
| Upper mesh-third fraction (estimate) | 0.01546 |
| Middle mesh-third fraction (estimate) | 0.00304 |
| Lower mesh-third fraction (estimate) | 0.01850 |
| Left eye center horizontal fraction | 0.01204 |
| Right eye center horizontal fraction | 0.01147 |
| Nose-tip vertical fraction | 0.02179 |
| Mouth-center vertical fraction | 0.01477 |

These are observed differences only. Relative differences in the eye-opening measurements were larger than several other listed ratios in this pair. Facial thirds remain mesh-top estimates, not true hairline-based proportions.

## Color comparisons

Color differences use Euclidean distance in the extracted CIELAB coordinates (Delta E 76-style). Absolute RGB/HEX/Lab colors are deliberately omitted.

| Estimate | CIELAB Delta E | Category consistent? | Availability |
|---|---:|---|---|
| Skin image sample | 14.81 | Yes | Estimated in both |
| Iris image sample | 8.71 | No | Estimated in both |
| Hair segmentation sample | 7.81 | Yes | Estimated in both |

The skin sample had the largest Lab difference in this pair. The iris category changed despite a finite Lab comparison. These outputs are sensitive to lighting, white balance, reflections, contact lenses, hair dye, mask boundaries, and camera processing; category agreement does not imply correctness.

## Categorical consistency

| Category | Consistent? | Interpretation |
|---|---|---|
| Face shape | No | Rule-based label changed between the two inputs; not a stable verified class. |
| Chin geometry | Yes | Same rule label in this pair only. |
| Left/right complete eye shape | Yes (`Unknown` in both) | No complete eye-shape classification was made. |
| Left/right eye opening | Yes | Rule labels matched; opening estimates are not complete eye shape. |
| Left/right eyelid type | Both `Unconfirmed` | No automatic eyelid classification; this is not evidence of stability. |
| Skin color category | Yes | Coarse image-lightness category only. |
| Iris color category | No | Color category changed between captures. |
| Hair color category | Yes | Optional model returned an estimate in both; category agreement is not a correctness claim. |

## Practical interpretation

- Face length/width, nose width, lip width, and eye spacing had relatively small observed absolute differences in this pair; this should not be generalized to other poses or people.
- Eye-opening ratios and the upper/lower mesh-third estimates shifted more than the smallest geometric deltas. Expression and viewpoint can move those landmarks.
- Face-shape and iris categories were not consistent. Treat these labels as uncertain, and retain Unknown/Uncertain/manual review rather than presenting them as definitive.
- Skin and hair color categories agreed while their underlying colors still differed. Prefer the raw availability/reliability indicators over category agreement.
- Future matching must gate by availability, source, quality policy, and coverage; do not infer reliability from one pairwise comparison.

## Reproduction

With the authorized files present locally in `backend/tests/real_faces/`, run:

```powershell
cd backend
$env:BEAUTYMATCH_REAL_FACE_CONSENT = "1"
.\.venv\Scripts\python.exe -m pytest -m integration -vv -s tests\test_real_face_integration.py
```

The test prints anonymized pairwise deltas and does not print filenames, absolute color samples, or landmark coordinates. Keep the consented source photos local and ignored by Git.
