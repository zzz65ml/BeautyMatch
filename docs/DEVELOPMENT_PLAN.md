# BeautyMatch Development Plan

This is the active phase tracker. The original product and architecture decisions remain in [`PROJECT_PLAN.md`](PROJECT_PLAN.md) and [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Status

| Phase | Status | Exit evidence |
|---|---|---|
| 1. Planning and initialization | Complete | Runnable Next.js/FastAPI foundations and planning documents |
| 2. Facial feature analysis | Implemented as a local proof of concept; real-person validation completed in Phase 2.2 | Historical baseline in [`PHASE_2_TEST_REPORT.md`](PHASE_2_TEST_REPORT.md) |
| 2.1 Facial analysis refinement and validation | Complete | Schema v2, feature dictionary, bilingual report, regression tests, and documented limitations |
| 2.2 Final validation and Phase 3 readiness | Validation complete; two-photo results are limited observations | Actual-person backend integration, real-photo Playwright flow, environment checks, and test evidence in [`PHASE_2_2_TEST_REPORT.md`](PHASE_2_2_TEST_REPORT.md) and [`FACIAL_FEATURE_STABILITY_REPORT.md`](FACIAL_FEATURE_STABILITY_REPORT.md) |
| 3. Facial feature matching prototype | Complete and released as `v0.3.0` on `main`; synthetic candidates only | Matching tests, synthetic ablation, actual-photo regression, Playwright, and frontend checks in [`PHASE_3_TEST_REPORT.md`](PHASE_3_TEST_REPORT.md) |
| 4. Data management | Released as `v0.4.0` on `main` | PostgreSQL catalog, sourced-data workflow, bilingual catalog, and regression evidence in [`PHASE_4_TEST_REPORT.md`](PHASE_4_TEST_REPORT.md) |
| 5.1 YouTube tutorial discovery | Complete | Bounded API adapter, PostgreSQL review queue, quota/error handling, and actual local discovery evidence |
| 5.2 Creator-submitted matching | Complete | Explicit schema 2.0 creator matching with authorization; the existing 70/30 synthetic workflow is unchanged |
| 5.3 Cosmetic product feature modeling | Complete | Versioned profile, color normalization, catalog importer, PostgreSQL migration, UI, and current evidence in [`PHASE_5_3_TEST_REPORT.md`](PHASE_5_3_TEST_REPORT.md) |
| 5.4 Personalized product recommendation | Not started | Phase 5.3 defines input contract only; no product ranking is claimed |

Phase 2.2 and Phase 3 are complete. Phase 4 was released as `v0.4.0`. Phase 5.3 is complete on the dedicated feature branch; do not begin Phase 5.4 until separately requested.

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
- Analysis persistence belongs to a signed anonymous browser session, not a member account. Phase 4 uses local PostgreSQL with Alembic; isolated tests retain SQLite. APIs enforce this session boundary; formal account authentication and account-level permissions remain future product requirements and are not part of the Phase 3 prototype.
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
6. Phase 3 was merged to `main` and released as `v0.3.0` after explicit user approval. Phase 4 is isolated on its own development branch.

## Phase 4 implementation

Phase 4.1–4.9 implementation and final acceptance were completed and released as `v0.4.0`.

1. PostgreSQL uses `DATABASE_URL`, SQLAlchemy, and Alembic; the local database remains separate from the existing SQLite file and isolated SQLite tests.
2. The catalog schema stores creator grants and scopes, creator/tutorial/product provenance, tutorial style tags, outbound links, reference-price observations, tutorial-product evidence, and sourced alternatives.
3. The local importer validates input before commit, supports dry run, grant revocation, and explicit YouTube metadata expiry. There is no public import or admin endpoint.
4. Public creator/tutorial queries require published status and currently valid relevant grants. Product budget filtering requires both a maximum and currency and compares the deterministic latest price observation in that currency.
5. YouTube access is optional. Two bounded searches using the configured local key returned three actual metadata records in the final response; no key was printed and no results were imported. Quota and network error handling are covered by mock tests. YouTube API metadata has a 30-day expiry rule; the local cleanup command must be scheduled/run by the operator.
6. `/catalog` presents bilingual creator/tutorial/product listings, cited reference prices, alternatives, and currency-specific budget input.
7. The PostgreSQL directory currently has zero creator, tutorial, and product records. Phase 3 matching still consumes only 20 explicitly synthetic creator profiles and 100 synthetic tutorials in memory. Real creator/tutorial recommendations are not implemented and real directory data is not connected to matching.

## Phase 5.3 — Cosmetic product feature modeling

1. Added `products.feature_profile_json`, a nullable versioned schema `1.0` profile. Existing product identity, category, provenance, reference-price, shopping-link, and alternative records remain in their current tables.
2. Defined supported product categories, finish/texture/style tags, color provenance, availability, documented compatibility claims, and separately marked experimental proposed rules. HEX/RGB/CIELAB values are normalized consistently with the existing OpenCV sRGB color path.
3. Extended the local JSON importer with schema validation, synthetic-draft isolation, duplicate detection against the database, and dry-run/import summaries. A dry run performs no writes; application uses the existing transaction.
4. Added bilingual display of sourced/manual color swatches, shade codes, finish/texture/style tags, and the no-guarantee color disclaimer.
5. No real product record, source, price, or shopping URL is fabricated to meet the 10 lipstick, 5 blush, and 5 eyeshadow preparation targets. Actual local counts and validation are recorded in [`PHASE_5_3_TEST_REPORT.md`](PHASE_5_3_TEST_REPORT.md).
6. The planned 0.4/0.3/0.2/0.1 product score is not implemented. Foundation/concealer do not receive precise-shade guarantees; unavailable dimensions must be handled explicitly by the future ranker.

## Outstanding tutorial matching work

Tutorial Suitability Matching is not implemented. Phase 5.2 creator-submitted matching uses explicitly authorized schema 2.0 profiles and submitted tutorial style tags; YouTube API candidates remain isolated. A later design must use only compliant, independently sourced suitability evidence with documented authorization and review, and must not infer facial features from video metadata or use YouTube API data to classify tutorial content. Any YouTube policy implications require review before connecting API candidates to matching.

## Future production gates

1. Formal authenticated member ownership and account-level authorization.
2. Creator consent/authorization, provenance, a real creator dataset, and suitable retention/deletion controls.
3. Database migrations, deployment security, transport/storage protections, rate limits, privacy/legal review, and independent security review.
4. An authorized and representative evaluation dataset and a reviewed product evaluation plan before real-world recommendation claims.

Formal accounts, real creator data, and product-level evaluation remain out of scope for the local synthetic prototype.
