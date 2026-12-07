# Phase 3 Test Report

## Scope and status

Phase 3 implements a local facial-feature matching prototype on `feature/phase-3-matching-engine`. It preserves FacialFeatureProfile schema 2.0 and uses only explicitly synthetic creator/tutorial candidates. This branch has not been merged, tagged, or pushed. Phase 4 has not started.

The report records actual local command results. The real-person checks used locally stored photos previously authorized for testing. Source photos and participant-specific profile values are not included here.

## Implemented scope

- Versioned experimental matching parameters and a strict schema 2.0 profile adapter.
- Numeric/angular, categorical, and CIELAB similarity with quality gates, missing-feature handling, coverage, and explicit exclusions.
- Deterministic ranking, Top 5, evidence-linked reasons, and the required formula:

  ```text
  overall = 0.7 * facial_feature_similarity
          + 0.3 * makeup_style_similarity
  ```

- In-memory synthetic creator/tutorial catalog, session-scoped recommendation API, and bilingual frontend style selection/results.
- Synthetic feature-ablation evaluation; see [`MATCHING_EVALUATION_REPORT.md`](MATCHING_EVALUATION_REPORT.md).

## Actual validation results

| Validation | Actual result | Notes |
|---|---:|---|
| Backend full suite: `.\.venv\Scripts\python.exe -m pytest -q` | **73 passed, 1 skipped** | The default run leaves the consent-gated real-photo integration test skipped. |
| Actual real-face integration: consent flag set; `pytest -m integration -q tests\test_real_face_integration.py -s` | **1 passed** | Processed two authorized photos from one participant using the installed MediaPipe models. |
| Frontend ESLint: `npm run lint` | **Passed** | No lint errors reported. |
| TypeScript: `npx tsc --noEmit` | **Passed** | No diagnostics reported. |
| Production build: `npm run build` | **Passed** | Next.js production build and integrated type validation succeeded. |
| Playwright: `npm run test:e2e` with local photo and consent environment variables | **2 passed** | Negative no-face workflow and actual-photo analysis/report/matching/correction/deletion workflow. |
| Synthetic evaluation: `python -m scripts.evaluate_matching` | **Completed** | 100 candidates, 27 configured features ablated; findings are sensitivity observations only. |

The full backend suite and consented real-face integration are separate results: one must not interpret the default skipped test as a positive model result. The separately run consented test passed.

## Real model regression and frontend workflow

The backend integration used the actual configured Face Landmarker and Hair Segmenter locally. For both photos it verified single-face detection; 478 sequential, finite, normalized landmarks; valid normalized measurements; schema 2.0 metadata and missing-feature semantics; estimated skin and iris RGB/HEX/CIELAB; hair output; and makeup recommendations. It then corrected a feature, verified persistence, deleted both records, and confirmed deleted records were unavailable.

The same-participant pair produced the following anonymized stability observations (not accuracy or statistical evidence):

- Geometry absolute differences ranged from **0.00361** (lip-width ratio) to **0.04422** (right-eye aspect ratio).
- Proportion absolute differences ranged from **0.00304** (middle mesh-third estimate) to **0.02179** (nose-tip position).
- CIELAB Delta E comparisons were **14.81 skin**, **8.71 iris**, and **7.81 hair**. Face-shape and iris-color categories differed; the other observed categories were consistent, including explicitly unconfirmed eyelids.
- Full feature-level deltas and interpretation are in [`FACIAL_FEATURE_STABILITY_REPORT.md`](FACIAL_FEATURE_STABILITY_REPORT.md). The pair cannot isolate lighting from pose, expression, camera processing, or other conditions.

The two Playwright tests passed. The real-photo test opened `/analysis`, consented, uploaded and validated the local photo, requested actual inference, verified 478 landmarks and rendered measurements/colors/recommendations, selected a tutorial style, persisted an eyelid correction, checked the report at 390-pixel width without horizontal overflow, switched to Chinese, deleted the report, and confirmed a subsequent lookup returned 404. The other test exercised the no-face negative path.

## Example recommendation calculation

The following values were obtained from the deterministic evaluation run and are for a synthetic query profile and synthetic catalog only:

| Item | Value |
|---|---:|
| Tutorial | `synthetic-tutorial-021` |
| Facial feature similarity | 0.2503 |
| Makeup style similarity (`natural`) | 1.0000 |
| Overall | 0.4752 |
| Formula check | `0.7 × 0.2503 + 0.3 × 1.0000 = 0.4752` |
| Feature coverage | 0.9800 |
| Quality-weighted coverage | 0.8125 |

The result includes feature-linked reasons and an unavailable-hair warning. It demonstrates the implemented arithmetic and output shape only; it is not a recommendation quality claim.

## Privacy and Git boundary

- The real-photo directory, model assets, and local SQLite database were ignored by Git during this validation. No photos, raw landmarks, private profiles, database, model weights, or credentials were added to the Phase 3 change set.
- The API still scopes analysis records to the signed anonymous browser session. This is not formal member authentication.
- No matching data is sent to an external service. The synthetic catalog is generated in memory.
- The local feature branch is intentionally retained without merge, release tag, or push.

## Remaining limitations

- Real-person evidence is limited to one participant and two captures. No accuracy, fairness, general stability, or population claim is supported.
- The matching ablation uses synthetic fixtures and a single deterministic query; it does not evaluate real preference or creator suitability.
- Geometry and category thresholds, quality cutoffs, weights, and compatibility rules are experimental parameters.
- Hair segmentation and photo colors are lighting-/capture-sensitive estimates, not ground truth.
- The prototype has no formal accounts, real creator data, production retention policy, database migrations, or production deployment safeguards.

## Reproduction

For actual-photo tests, use only local photos you own or have explicit permission to process. Keep them in the ignored `backend/tests/real_faces/` directory.

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
$env:BEAUTYMATCH_REAL_FACE_CONSENT = "1"
.\.venv\Scripts\python.exe -m pytest -m integration -q -s tests\test_real_face_integration.py
.\.venv\Scripts\python.exe -m scripts.evaluate_matching
cd ..\frontend
npm run lint
npx tsc --noEmit
npm run build
$env:BEAUTYMATCH_REAL_FACE_CONSENT = "1"
$env:BEAUTYMATCH_REAL_FACE_IMAGE = "D:\BeautyMatch\backend\tests\real_faces\<authorized-local-photo>.jpg"
npm run test:e2e
```

The Playwright real-photo case requires an absolute local photo path. The browser test does not upload the image to a third party.
