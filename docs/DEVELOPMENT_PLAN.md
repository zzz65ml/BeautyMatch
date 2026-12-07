# BeautyMatch Development Plan

This is the active phase tracker. The original product and architecture decisions remain in [`PROJECT_PLAN.md`](PROJECT_PLAN.md) and [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Status

| Phase | Status | Exit evidence |
|---|---|---|
| 1. Planning and initialization | Complete | Runnable Next.js/FastAPI foundations and planning documents |
| 2. Facial feature analysis | Implemented as a local proof of concept; real-person validation remains outstanding | Test/model results in [`PHASE_2_TEST_REPORT.md`](PHASE_2_TEST_REPORT.md) |
| 2.1 Facial analysis refinement and validation | Complete | Schema v2, feature dictionary, bilingual report, regression tests, and documented limitations |
| 2.2 Final validation and Phase 3 readiness | Validation complete; two-photo results are limited observations | Actual-person backend integration, real-photo Playwright flow, environment checks, and test evidence in [`PHASE_2_2_TEST_REPORT.md`](PHASE_2_2_TEST_REPORT.md) and [`FACIAL_FEATURE_STABILITY_REPORT.md`](FACIAL_FEATURE_STABILITY_REPORT.md) |
| 3. Member accounts and matching | Not started | Requires authenticated accounts, creator profile schema, and scored matching |

Phase 2.2 ends here. This plan does not implement or authorize beginning Phase 3.

## Phase 2 delivered

- Bounded JPEG/PNG/WebP upload decoding; EXIF orientation; resolution, blur, exposure, format, and size checks.
- Official MediaPipe Face Landmarker task loader for the pinned float16/1 model; configured maximum of five faces to reject multiple-face uploads; 478-point output required by this profile version.
- Normalized geometry, conservative rule-based categories, ROI color estimates with CIELAB and uncertainty indicators, feature-dependent makeup color suggestions, and explicit Unknown/Uncertain states.
- Eye opening is a separate measurement from complete eye shape; eyelid type is user-confirmed. Face-mesh top-third values are explicitly estimates because the task does not reliably locate a natural hairline.
- Optional MediaPipe Hair Segmenter integration with a pinned Apache-2.0 model, confidence-filtered mask, robust color sampling, and manual fallback.
- Versioned FacialFeatureProfile schema 2.0 with per-feature source, availability, quality, ranges, normalization, missing-value handling, and persisted manual corrections.
- Session-scoped local analysis persistence, correction, retrieval, and deletion. Raw selfies and landmark coordinates are not persisted.
- Bilingual `/analysis` page with a user-oriented overview, actual landmark overlay, proportion diagram, RGB/HEX/CIELAB swatches, localized recommendations, advanced technical data, and correction/deletion controls.
- Pytest and Playwright coverage. The complete result and known evidence gaps are documented in the phase test report.

## Phase 2 boundaries and open work

- A pair of locally authorized participant photos now exercises actual single-face detection, 478-landmark extraction, profile generation, and the browser workflow. This is a smoke test with two images, not statistical evidence or an accuracy claim.
- Eye/jaw/face-shape rules and image quality thresholds are explainable heuristics, not clinically or statistically validated classifiers.
- MediaPipe does not return per-landmark visibility in this flow. Occlusion cannot be reliably detected; the report warns about this limitation rather than claiming reliable occlusion rejection.
- Hair segmentation is optional. If the pinned model is installed, an estimated mask-based color is returned; otherwise hair color remains Unknown until manual correction.
- Persistence is SQLite by default and belongs to a signed anonymous browser session, not a member account. APIs enforce this session boundary; formal account authentication and account-level permissions remain Phase 3 requirements.
- Schema v2 is a proposed shared member/creator feature contract, has no identity embedding or attractiveness score, and does not implement a matching engine.

## Phase 2.2 validation outcome

1. Two authorized local photos from one participant were accepted by the actual MediaPipe model and yielded 478 landmarks each.
2. The real-photo Playwright flow verified report rendering, color/recommendation sections, a mobile-width no-overflow check, a manual eyelid correction, persisted retrieval, Chinese localization, and deletion/404.
3. Measured two-photo differences and category changes are recorded as anonymized deltas only in [`FACIAL_FEATURE_STABILITY_REPORT.md`](FACIAL_FEATURE_STABILITY_REPORT.md); they are not calibration evidence.
4. Rule-derived category availability now carries estimated status and the related measurement quality indicator. Unknown features remain unavailable.

## Next phase gates (not started)

1. A local, non-identity matching-algorithm prototype can be developed next using clearly labeled synthetic creator/tutorial profiles; formal accounts and a real creator dataset are not prerequisites for that isolated prototype.
2. Keep uncertain/unavailable values out of the prototype's eligible inputs; define weighting, quality thresholds, coverage, provenance, explanations, and synthetic test cases explicitly.
3. Do not use real creator photos or derived face profiles without documented authorization. Synthetic profiles must not be presented as real creator records.
4. Before shared or production use, implement authenticated member ownership, creator consent/authorization and provenance, retention/deletion, migration strategy, deployment security, and independent privacy/security review.
5. Real-world recommendation claims still require an authorized and representative creator dataset plus a reviewed evaluation plan; do not infer quality from the two-photo test.

The local prototype proposal is a future task only. No matching code or Phase 3 feature is implemented in this phase.
