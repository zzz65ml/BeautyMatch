# Phase 2.2 Final Validation Report

## Result summary

All commands below were run locally on Windows on the final Phase 2.2 code state. The authorized photos remained local; no image, absolute color value, participant identifier, or raw landmark coordinate is included in this report.

| Validation | Actual result | Scope |
|---|---|---|
| Backend unit/API: `python -m pytest -m "not integration" -q` | **24 passed, 3 deselected** | Feature extraction, profile metadata, migration, API ownership/correction/deletion, image validation, upload cleanup, and synthetic-fixture edge cases |
| Backend full suite with `BEAUTYMATCH_REAL_FACE_CONSENT=1`: `python -m pytest -q` | **27 passed** | Complete backend suite, including authorized real-face positive inference |
| Backend model integration with consent: `python -m pytest -m integration -vv -s` | **3 passed, 24 deselected** | Real hair model negative blank-scene test, authorized two-photo positive test, and real face-model no-face negative test |
| Real-photo backend flow: `pytest -m integration -vv -s tests\test_real_face_integration.py` | **1 passed** | Actual 478-landmark extraction for both authorized photos, profile validation, correction persistence, deletion, and anonymized cross-condition deltas |
| Frontend ESLint: `npm run lint` | **Passed** | Next.js and Playwright source |
| TypeScript: `npx tsc --noEmit` | **Passed** | Standalone type check |
| Production build: `npm run build` | **Passed** | Next.js production build and integrated type check |
| Playwright with `BEAUTYMATCH_REAL_FACE_CONSENT=1` and a local image path: `npm run test:e2e` | **2 passed** | Generated non-face negative workflow and actual-person full browser workflow |

No accuracy, fairness, calibration, or general repeatability claim is made.

## Actual positive facial-analysis results

Two locally authorized photos of the same participant under different conditions were processed by the configured MediaPipe Face Landmarker and optional Hair Segmenter. For each photo, the integration test verified:

- Image validation passed and exactly one face was detected.
- Exactly 478 landmarks were returned, with sequential indices, finite normalized and pixel coordinates, normalized x/y in `[0,1]`, and pixel coordinates consistent with image dimensions.
- Geometric measurements were finite and within their declared schema ranges; facial proportions were normalized to `[0,1]`.
- Face/chin/eye categories and Unknown/Uncertain/unconfirmed handling were represented in the profile.
- `FacialFeatureProfile` schema `2.0` and every `feature_availability` entry contained status, source, quality field, unit/range, normalization, missing-value handling, and missing reason.
- Skin and iris colors were estimated with RGB, HEX, and CIELAB. Hair segmentation also returned estimated colors for both photos in this run.
- Each makeup category returned three feature-linked suggestions.
- Landmark coordinates were not persisted. A manual correction was persisted, and deletion made the record unavailable.

The actual cross-condition deltas are in [`FACIAL_FEATURE_STABILITY_REPORT.md`](FACIAL_FEATURE_STABILITY_REPORT.md). That report contains only anonymized pairwise differences and category-consistency flags.

## Frontend workflow result

The actual-photo Playwright test completed the following sequence:

1. Opened `/analysis` and selected consent.
2. Uploaded a local authorized photo and passed backend validation.
3. Requested actual model analysis and checked for 478 landmarks and extracted skin/iris estimates.
4. Verified the overview, face map, measurements, color estimates, and personalized makeup suggestions rendered.
5. Checked the report at a 390-pixel viewport for horizontal overflow, then returned to desktop width.
6. Corrected an eyelid category and verified the persisted API value.
7. Switched to Chinese and checked localized report headings.
8. Deleted the report and verified a subsequent GET returned 404.

The other Playwright test submits generated geometric artwork only to verify the negative no-face path; it is not used as positive face evidence.

Playwright now uses an in-memory SQLite database. A stale local database created by earlier failed browser runs was removed after verifying it contained only two failed-run analysis records. Generated test metadata was also cleared.

## Profile readiness findings and repair

- Rule-derived face shape, chin geometry, and eye-opening categories were previously marked `available` without a category-level quality indicator. They are now marked `estimated` with the linked geometry confidence indicator. Unknown/Uncertain/Unconfirmed categories remain `unavailable`.
- Manual category values are marked `available` with source `manual`; their quality remains null because user input is not an image-derived confidence score.
- Numeric geometry and facial proportions have stable keys, data type, units/ranges, normalization, automatic/rule source, availability, confidence, and null behavior. They are not directly user-correctable in this phase.
- Category and color correction support is partial and is explicitly documented; chin geometry and raw numeric measurements cannot currently be manually corrected.
- The feature dictionary now separates geometry, proportions, categories, structured colors, and image-quality metadata, and identifies correction support and missing-value handling.
- A redacted excerpt from an actual profile was added. Participant-specific values are replaced with placeholders; no full profile is stored in the example.

## Git and privacy verification

- The previous `D:\Git\cmd\git.exe` was an ARM64 PE (`0xAA64`) on an AMD64 Windows host. Git for Windows x64 was installed/upgraded locally through WinGet; `git --version` now reports `2.56.1.windows.2`, and the resolved executable is x64 (`0x8664`).
- `D:\Git\cmd` remains on PATH; no `git.path` override was present in the VS Code user settings, so the default PATH resolution now launches the working x64 binary.
- The Git root is `D:\`, branch `master`, with **no commits** and **no remotes**. BeautyMatch files appear untracked (`??`) under that root. Nothing was staged, committed, initialized, or uploaded. Because there is no tracked baseline, Git cannot distinguish prior project changes from the current untracked files.
- `git check-ignore` confirmed the local real-photo directory is ignored. The test did not add photos to Git, and no remote was configured.
- The Git executable and workspace ACLs are readable/writable for the current account and show no explicit deny. Their inherited entries also grant `Authenticated Users` modify access and `Users` read/execute access. ACLs were not changed because they are inherited from broader directories; if this Windows host has other untrusted accounts, review and narrow the parent ACLs separately.

## Remaining risks and limitations

- Stability is based on one participant and two captures. Face-shape and iris categories disagreed; skin/iris/hair colors differed in CIELAB. See the stability report. This does not support accuracy or population claims.
- Face shape, chin geometry, eye-opening, hair category, and color rules remain uncalibrated. Landmark visibility and natural hairline are not reliably available.
- Manual correction coverage is intentionally incomplete for raw geometric features.
- SQLite is not encrypted at rest; browser-session ownership is not formal authentication. No PostgreSQL, production deployment, or independent privacy/security review was tested.
- Real creator photos/data are not present or authorized for use. Do not use real creator images without explicit rights and consent.

## Reproduce

```powershell
cd backend
$env:BEAUTYMATCH_REAL_FACE_CONSENT = "1"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -m integration -vv -s
cd ..\frontend
npm run lint
npx tsc --noEmit
npm run build
$env:BEAUTYMATCH_REAL_FACE_CONSENT = "1"
$env:BEAUTYMATCH_REAL_FACE_IMAGE = "D:\BeautyMatch\backend\tests\real_faces\<authorized-local-photo>.jpg"
npm run test:e2e
```

Keep the two-photo input local under the ignored `backend/tests/real_faces/` path. The stability test requires two conditions for the same participant; the browser workflow takes one photo path.
