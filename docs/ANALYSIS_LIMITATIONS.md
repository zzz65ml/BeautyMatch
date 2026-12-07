# Analysis Limitations

## Evidence boundary

Automated tests use synthetic images/landmarks only for deterministic unit cases. In addition, two explicitly authorized local photos of one participant under different conditions were processed by the actual MediaPipe models: both passed single-face detection, returned 478 landmarks, and produced schema 2.0 profiles with skin, iris, and hair estimates. The actual-photo Playwright flow exercised the report and correction/deletion workflow. The pairwise deltas are recorded without absolute values or identifiers in [`FACIAL_FEATURE_STABILITY_REPORT.md`](FACIAL_FEATURE_STABILITY_REPORT.md), and commands/results are in [`PHASE_2_2_TEST_REPORT.md`](PHASE_2_2_TEST_REPORT.md).

This is a two-image smoke test, not a statistically meaningful stability, accuracy, demographic parity, clinical, or color-calibration study. The pair does not represent a population and cannot isolate lighting from pose, expression, or camera effects. BeautyMatch makes no accuracy or general stability guarantee.

## Geometry and categories

- Landmark positions vary with camera angle, perspective, expression, focal length, distance, occlusion, glasses, makeup, facial hair, and model inference.
- MediaPipe does not return per-point visibility in this implementation. A plausible point does not prove that the underlying feature was visible.
- The face-shape and chin labels are unvalidated threshold heuristics; uncertain measurements remain Unknown.
- Rule-derived face-shape, chin-geometry, and eye-opening categories carry estimated availability with linked measurement quality. `Unknown`/`Uncertain`/`Unconfirmed` features are unavailable. A category staying the same in two images does not validate it.
- Eye aspect ratio measures visible opening only. It cannot infer monolid, double eyelid, hooding, crease shape, or full eye anatomy. Eyelid type is user-confirmed; automatic full eye-shape values remain Unknown.
- Landmark 10 is a mesh top boundary, not a reliable natural hairline. The profile marks mesh-derived facial thirds as estimates and the true upper-third fraction as unavailable.
- Nose/lip/face ratios are relative image geometry, not medical measurements, beauty judgments, or attractiveness scores.

## Color and segmentation

- Skin and iris RGB/HEX/CIELAB are estimates of visible pixels in one photo. They are affected by illuminant, shadows, highlights, white balance, camera processing, makeup, filters, contact lenses, reflections, compression, and display calibration. They are not intrinsic skin color, undertone, or professional color analysis.
- Low-light, clipped, undersampled, or outlier-dominated regions may return Unknown. A sample quality score describes sample count/spread, not correctness.
- Hair uses an optional MediaPipe Hair Segmenter mask. Mask errors, hair styles, headwear, occlusion, dye, highlights, shadows, and lighting can make the automatic category unavailable or wrong. The classifier is not a validated hair-color system; manual correction is supported.
- The hair segmenter returned an estimate for each of the two test photos, but this does not establish mask quality or color-category validity beyond this pair.
- Makeup suggestions are explainable rule-based starting ideas from available color samples, not scientific conclusions or guaranteed matches. User preference overrides the suggestions. Tutorial matching supports Natural/Neutral/Party/Cute styles; the color-palette rules themselves are not style-specific.

## Privacy and security

- Selfie upload requires explicit consent. The upload is transiently buffered, closed after processing, and not stored as a file or database field. The model assets are downloaded during developer setup; user images are not transmitted to model hosts or third-party analysis services.
- Landmark coordinates are returned for current visualization only and are not persisted. The structured profile remains sensitive derived personal data.
- The real-photo test fixtures are local and ignored by Git. Test reports contain only anonymous pairwise deltas and no images, filenames, participant identifier, absolute color sample, raw landmark coordinate, or full profile.
- SQLite is not encrypted at rest. The current signed anonymous browser session is an isolation mechanism, **not formal authentication**. Shared-device, stolen-cookie, account recovery, account export, and production authorization concerns are not solved.
- Deletion removes the structured analysis record. There is no source selfie file to delete because it is not retained. Production deployments still need a reviewed retention policy, authenticated accounts, TLS, database access controls, request/rate limits, proxy body limits, and independent privacy/security review.

## Out of scope

No identity recognition, face search, face embeddings, attractiveness scoring, medical or ethnicity inference, seasonal color classification, virtual color testing/draping, third-party selfie upload, payments, or large-scale scraping is performed.

## Before making accuracy claims or production use

Collect explicit consent for a representative evaluation set; document data/model rights; evaluate pose, lighting, occlusion, and demographic edge cases; calibrate quality and classification rules; review privacy/legal obligations; implement authenticated ownership, retention/deletion, database migrations, transport/storage protection, rate limits, and deployment safeguards. Do not infer benchmarks from the current local tests. The implemented local matching prototype uses explicitly labeled synthetic profiles only, excludes unavailable or insufficient-quality features, and does not imply real-world validity.
