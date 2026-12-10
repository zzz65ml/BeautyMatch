# Implementation Checklist

## Phase 1 — Planning and initialization

- [x] Define product scope, exclusions, assumptions, and phase gates.
- [x] Document logical architecture and privacy/security boundaries.
- [x] Draft PostgreSQL entities and versioned REST API contracts.
- [x] Initialize frontend and backend scaffolds.
- [x] Add local environment templates and ignore rules.
- [x] Run backend test and frontend production build; record actual results.

Phase 1 verification: `python -m pytest` — 1 passed; `npm run build` — passed; `npm run lint` — passed.

## Phase 2 — Facial analysis and matching proof of concept (priority)

- [x] Define explicit consent, transient image processing, and no-original-retention behavior.
- [x] Implement JPEG/PNG/WebP content checks, size/dimension/blur/exposure validation, EXIF orientation, and upload cleanup.
- [x] Download the pinned official MediaPipe task asset with checksum verification; verify 478-point result contract and run real-model no-face integration.
- [x] Implement explainable normalized geometry and coarse color descriptors using MediaPipe/OpenCV/NumPy.
- [x] Define a versioned profile, heuristic quality values, missing fields, and Unknown/Uncertain handling.
- [x] Implement skin/iris ROI sampling, Unknown hair status, and named/HEX makeup color ideas.
- [x] Add profile persistence, correction, retrieval, deletion, and signed anonymous-session ownership (not member authentication).
- [x] Add bilingual upload/report UI, local preview, landmark overlay, manual correction, and Playwright coverage.
- [x] Add tests for invalid images, format/size/resolution/blur/exposure, mocked no/multiple faces, ratios, colors, missing features, session isolation, and deletion.
- [x] Document model/source, feature rules, API, test evidence, and limitations; do not claim unmeasured accuracy.
- [x] Run positive actual-model extraction and manual report/color review with locally authorized real-person photos; record the limited evidence in the Phase 2.2 and Phase 3 reports.
- [ ] Add reliable occlusion detection and representative validation of hair segmentation; these require appropriate model/data evidence.

## Phase 3 — Facial feature matching prototype

- [x] 3.1 Add versioned experimental matching configuration and a strict FacialFeatureProfile schema 2.0 adapter.
- [x] 3.2 Implement normalized numeric, angular, categorical, and CIELAB similarity functions.
- [x] 3.3 Add source/quality gates, grouped missing-feature handling, coverage, and insufficient-data outcomes.
- [x] 3.4 Implement tutorial style compatibility, fixed 70/30 scoring, deterministic ranking, Top 5, and evidence-based explanations.
- [x] 3.5 Add deterministic synthetic creator and tutorial profiles with explicit demo-data provenance.
- [x] 3.6 Add styles, match, and demo-candidates APIs using the existing anonymous-session ownership boundary.
- [x] 3.7 Add bilingual makeup-style selection and real API-backed recommendation results to the existing analysis flow.
- [x] 3.8 Run synthetic feature-ablation evaluation, backend/model regression, frontend validation, and real-photo Playwright workflow; document actual results and limitations.

Formal member authentication, real creator data, and production deployment are outside this local prototype phase.

## Phase 4 — Data management

- [x] 4.1 Configure PostgreSQL through environment-based `DATABASE_URL`, SQLAlchemy, Alembic migrations, and local integration tests; keep SQLite tests and existing records separate.
- [x] 4.2 Add creator/tutorial/product, authorization-scope, provenance, style, and reference-price schemas.
- [x] 4.3 Add validation-first local catalog import and grant revocation; keep admin operations out of public routes.
- [x] 4.4 Expose only published creator/tutorial records with current required grants; add paginated filters and stable ordering.
- [x] 4.5 Add optional YouTube adapter with mocked response tests, quota errors, per-process daily call limit, bounded short-lived cache, and metadata expiry cleanup.
- [x] 4.6 Add sourced product prices, product alternatives, validated HTTPS outbound links, and explicit currency/maximum-price filtering.
- [x] 4.7 Add responsive bilingual catalog browsing with price provenance and budget controls.
- [x] 4.8–4.9 Run final backend/PostgreSQL/frontend/Playwright regression, actual consented MediaPipe inference, two bounded live YouTube searches, and database integrity review; record current results.
- [x] Confirm PostgreSQL directory counts and keep real catalog data separate from synthetic matching candidates.
- [x] Review release diff and sensitive-file exclusions; create local English-language commits without merging or pushing.

## Phase 5 — Member experience

- [ ] Implement bilingual landing/authentication/upload/report/style/results pages.
- [ ] Integrate API loading, validation, failure, empty, consent, and deletion states.
- [ ] Add creator/tutorial/product detail, budget filters, history, and favorites.
- [ ] Validate mobile layout, accessibility, and keyboard navigation.

## Phase 6 — Admin and data operations

- [ ] Implement admin screens and protected catalog/user management workflows.
- [ ] Ensure all edits retain provenance and validation; label demo records clearly.
- [ ] Add pagination, search, price refresh/source timestamps, and safe URL validation.

## Phase 7 — Quality and release readiness

- [ ] Expand Pytest coverage for API, vision, matching, authorization, and privacy.
- [ ] Add Playwright end-to-end coverage for member and admin flows.
- [ ] Run accessibility, dependency, and security checks.
- [ ] Document deployment, secrets, backups, retention, data sourcing, and limitations.
- [ ] Verify all results and demo claims against actual test/evaluation evidence.
