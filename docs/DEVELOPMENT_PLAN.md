# BeautyMatch Development Plan

This is the active phase tracker. The original product and architecture decisions remain in [`PROJECT_PLAN.md`](PROJECT_PLAN.md) and [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Status

| Phase | Status | Exit evidence |
|---|---|---|
| 1. Planning and initialization | Complete | Runnable Next.js/FastAPI foundations and planning documents |
| 2. Facial feature analysis | Implemented as a local proof of concept; real-person validation completed in Phase 2.2 | Historical baseline in [`PHASE_2_TEST_REPORT.md`](PHASE_2_TEST_REPORT.md) |
| 2.1 Facial analysis refinement and validation | Complete | Schema v2, feature dictionary, bilingual report, regression tests, and documented limitations |
| 2.2 Final validation and Phase 3 readiness | Validation complete; two-photo results are limited observations | Actual-person backend integration, real-photo Playwright flow, environment checks, and test evidence in [`PHASE_2_2_TEST_REPORT.md`](PHASE_2_2_TEST_REPORT.md) and [`FACIAL_FEATURE_STABILITY_REPORT.md`](FACIAL_FEATURE_STABILITY_REPORT.md) |
| 3. Facial feature matching prototype | Implemented and validated locally on `feature/phase-3-matching-engine`; synthetic candidates only; not merged | Matching tests, synthetic ablation, actual-photo regression, Playwright, and frontend checks in [`PHASE_3_TEST_REPORT.md`](PHASE_3_TEST_REPORT.md) |

Phase 2.2 is complete. Phase 3 is a separate local prototype; it does not include formal member accounts, real creator profiles, or production deployment.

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
- Persistence is SQLite by default and belongs to a signed anonymous browser session, not a member account. APIs enforce this session boundary; formal account authentication and account-level permissions remain future product requirements and are not part of the Phase 3 prototype.
- Schema v2 is the matching prototype's profile contract, has no identity embedding or attractiveness score, and does not itself imply real creator data or production matching.

## Phase 2.2 validation outcome

1. Two authorized local photos from one participant were accepted by the actual MediaPipe model and yielded 478 landmarks each.
2. The real-photo Playwright flow verified report rendering, color/recommendation sections, a mobile-width no-overflow check, a manual eyelid correction, persisted retrieval, Chinese localization, and deletion/404.
3. Measured two-photo differences and category changes are recorded as anonymized deltas only in [`FACIAL_FEATURE_STABILITY_REPORT.md`](FACIAL_FEATURE_STABILITY_REPORT.md); they are not calibration evidence.
4. Rule-derived category availability now carries estimated status and the related measurement quality indicator. Unknown features remain unavailable.

## Phase 3 delivery and boundaries

1. Phase 3.1–3.8 implement the schema 2.0 adapter, experimental configuration, numeric/category/CIELAB similarity, quality-aware coverage and eligibility, fixed 70/30 scoring, deterministic Top 5 ranking, explanations, synthetic catalog, session-scoped API, and bilingual interface.
2. The API reads only the stored schema 2.0 profile owned by the current signed anonymous session. Candidate data is generated in memory and must be explicitly marked synthetic.
3. Missing, unreliable, and out-of-range values are excluded rather than imputed. All weights, tolerances, compatibility rules, and quality thresholds are versioned experimental parameters.
4. The evaluation is a deterministic synthetic feature-ablation check. It measures implementation sensitivity only and is not a recommendation-accuracy evaluation.
5. Real-photo regression and browser tests passed locally using previously authorized photos. The two-photo sample remains a smoke test, not a population or statistical study.
6. This branch is intentionally kept unmerged, untagged, and unpushed. Phase 4 has not started.

## Future production gates

1. Formal authenticated member ownership and account-level authorization.
2. Creator consent/authorization, provenance, a real creator dataset, and suitable retention/deletion controls.
3. Database migrations, deployment security, transport/storage protections, rate limits, privacy/legal review, and independent security review.
4. An authorized and representative evaluation dataset and a reviewed product evaluation plan before real-world recommendation claims.

Formal accounts, real creator data, and product-level evaluation remain out of scope for the local synthetic prototype.
