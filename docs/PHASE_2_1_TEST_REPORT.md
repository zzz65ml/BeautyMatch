# Phase 2.1 Test Report

This is the historical Phase 2.1 run record. At that time, no authorized real-person photos were available, so positive inference was blocked. Phase 2.2 later completed actual two-photo and frontend validation; see [`PHASE_2_2_TEST_REPORT.md`](PHASE_2_2_TEST_REPORT.md) and [`FACIAL_FEATURE_STABILITY_REPORT.md`](FACIAL_FEATURE_STABILITY_REPORT.md) for current evidence.

## Result summary

Results below were collected in the local Windows workspace. They verify current code paths and configured model execution; they are not accuracy, fairness, or production-readiness claims.

| Check | Result | Evidence |
|---|---|---|
| `backend\.venv\Scripts\python.exe -m pytest -q` | **26 passed, 1 skipped** | Complete backend suite, including profile extraction, API ownership/correction/deletion, upload limits/cleanup, migration, color rules, optional hair model, and actual face-model negative inference |
| `python -m pytest -m integration -vv -s` (from `backend`) | **2 passed, 1 skipped, 24 deselected** | Hair model ran on a blank scene and did not force a hair color; real Face Landmarker ran on a generated non-face scene and rejected it; authorized-human positive test was skipped |
| `npm run lint` (from `frontend`) | **Passed** | ESLint |
| `npm run build` (from `frontend`) | **Passed** | Production Next.js build and TypeScript check |
| `npm run test:e2e` (from `frontend`) | **1 passed, 1 skipped** | Chromium consent/upload, actual backend no-face response, localized error; real-person browser flow skipped |

## What was and was not proven

- The configured Face Landmarker executed inference on an actual image and rejected a non-face scene. This is negative integration evidence only.
- The optional hair segmentation model initialized and returned Unknown on a blank scene. This does not validate real hair masks or color classification.
- Automated API tests cover normalized feature/profile output using clearly labeled synthetic fixtures, correction persistence/recommendation refresh, session isolation, deletion, and upload closure. Synthetic fixture landmarks are not actual model detections.
- At the time of this Phase 2.1 run, no authorized human photos were available in `backend/tests/real_faces/`; positive human detection, actual human landmarks/colors, and same-participant comparisons were blocked then. Those smoke-test flows were subsequently run in Phase 2.2. Broader real-person evaluation, multiple-face, yaw/occlusion, and model-performance evidence remain outstanding.
- The browser e2e pass used generated geometric artwork to test the no-face path; it is not a human-face test.
- No accuracy, demographic parity, color calibration, or stability claim is made. The two-condition check is a preliminary observation only, not a benchmark.

## Running authorized positive tests

Use only photos you own or have explicit informed permission to process. Do not commit the files. The repository ignores `backend/tests/real_faces/`.

1. Add at least two photos of the same participant under different conditions, for example:

   ```text
   backend/tests/real_faces/consented01__daylight.jpg
   backend/tests/real_faces/consented01__indoor.jpg
   ```

2. From `backend`, explicitly confirm authorization and run:

   ```powershell
   $env:BEAUTYMATCH_REAL_FACE_CONSENT = "1"
   .\.venv\Scripts\python.exe -m pytest -m integration -vv -s tests\test_real_face_integration.py
   ```

   This checks 478 returned landmarks, finite normalized measurements, skin/iris RGB/HEX/CIELAB, schema output, correction persistence, deletion, and reports observed differences between the same participant's photos. It does not evaluate accuracy.

3. For the actual-photo frontend flow, run from `frontend` while the test runner can start the local backend and frontend:

   ```powershell
   $env:BEAUTYMATCH_REAL_FACE_CONSENT = "1"
   $env:BEAUTYMATCH_REAL_FACE_IMAGE = "D:\BeautyMatch\backend\tests\real_faces\consented01__daylight.jpg"
   npm run test:e2e
   ```

   The test validates the real report display, Chinese UI, manual correction and persistence, and report deletion. It is skipped unless the path exists and consent is explicitly confirmed.

## Reproducible regression commands

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -m integration -vv -s
cd ..\frontend
npm run lint
npm run build
npm run test:e2e
```

## Remaining gaps

- Real-person positive integration and actual-photo browser testing require the authorized local photo pair above.
- Real hair segmentation and representative skin/iris sampling have not been validated with a person.
- Feature thresholds, color categorization, and makeup recommendations are uncalibrated heuristics; no accuracy claim should be made.
- PostgreSQL, formal member authentication, production deployment controls, and independent privacy/security review were not tested or implemented in this phase.
