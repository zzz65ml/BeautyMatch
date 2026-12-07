# Historical Phase 2 Test Report

This report records the earlier Phase 2 baseline, not the current Phase 2.1 code state. For current regression results and authorized-human test instructions, see [`PHASE_2_1_TEST_REPORT.md`](PHASE_2_1_TEST_REPORT.md).

## Execution record

Results below describe the current local Windows development environment; they are not accuracy or production-readiness claims.

| Check | Result | Scope |
|---|---|---|
| `python -m pytest -q` | **20 passed** | Complete backend suite, including API, upload streaming limits, quality, feature extraction, ownership, correction/deletion, and the actual-model integration case |
| `python -m pytest -q -m "not integration"` | **19 passed**, 1 deselected | Unit/API tests using explicitly labeled fixtures |
| `python -m pytest -q -m integration` | **1 passed**, 19 deselected | Actual downloaded MediaPipe model ran on a generated geometric non-face image and returned `no_face_detected` |
| `npm run build` | **Passed** | Next.js production build and TypeScript check |
| `npm run lint` | **Passed** | ESLint |
| `npm run test:e2e` | **1 passed** | Chromium upload/preview, consent gating, HTTP request to running FastAPI and actual model, localized no-face error |

The e2e scene is generated artwork, not a person; the real-model integration result is a negative case only.

## Test coverage

- JPEG, PNG, and WebP decoding; bad MIME/extension, corrupt file, excessive bytes (declared and streamed), low resolution, blur, poor lighting, and EXIF orientation.
- Face/eye/nose/lip ratios, normalized facial thirds, image ROI color extraction, makeup palette output, Unknown hair/iris handling, excessive roll, missing/invalid landmark set.
- No-face and multiple-face service behavior with clearly marked fixture detectors.
- CRUD API, Pydantic error responses, consent, session isolation, owner-only corrections and deletion, no landmark persistence.
- Actual MediaPipe task bundle initialization and a real inference call on a non-face scene; Playwright calls the live backend and verifies the returned no-face state.

## Not executed / evidence gap

- No consented real-person selfie was present. A positive actual-model test returning 478 landmarks, real face color/geometry validation, manual report viewing with a human image, multiple faces on real people, yaw/occlusion cases, and model performance have not been tested.
- Mocked/synthetic landmarks are used only for deterministic unit/API tests; they are not presented as actual model output.
- No PostgreSQL server, authenticated account system, production deployment, rate-limit test, demographic evaluation, accessibility audit, or model-accuracy benchmark was run.

## Reproduce locally

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -q -m "not integration"
.\.venv\Scripts\python.exe -m pytest -q -m integration
cd ..\frontend
npm run build
npm run lint
npx playwright install chromium
npm run test:e2e
```

To run the positive human-image flow manually, use only a photo you own or have explicit permission to process. Follow [`README.md`](../README.md); inspect the report and landmarks, correct one value, then delete the report. Do not retain or commit a test selfie.
