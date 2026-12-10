# BeautyMatch

BeautyMatch is a bilingual (English/Chinese) makeup and beauty-creator recommendation platform. It is designed to provide consent-based facial feature analysis and explainable recommendations, not identity recognition, attractiveness scoring, medical advice, or seasonal personal-color classification.

## Project status

- **Phase 1 — Planning and initialization:** complete.
- **Phase 2 — Facial feature analysis:** local proof of concept implemented; validation was completed in Phase 2.2.
- **Phase 2.1 — Facial analysis refinement and validation:** implementation and regression checks are complete.
- **Phase 2.2 — Final validation and Phase 3 readiness:** actual two-photo model validation and the real-photo browser workflow have now passed; this does not establish accuracy or statistical stability.
- **Phase 3 — Facial feature matching prototype:** complete and released as `v0.3.0` on `main`; candidates remain explicitly synthetic.
- **Phase 4 — Data management:** released as `v0.4.0` on `main`.
- **Phase 5.1–5.2 — Tutorial discovery and creator-submitted matching:** complete on `feature/phase-5-personalized-recommendations`; YouTube discovery candidates remain isolated from matching.
- **Phase 5.3 — Cosmetic feature modeling and catalog preparation:** complete on `feature/phase-5-personalized-recommendations`; product feature scoring is not implemented.

- Bilingual Next.js landing and `/analysis` page connect to FastAPI.
- MediaPipe Face Landmarker, optional MediaPipe hair segmentation, OpenCV, NumPy, Pillow, SQLAlchemy/SQLite, upload validation, geometry/color profiles, explainable makeup suggestions, correction and deletion APIs are implemented.
- Versioned schema 2.0 profile adaptation, quality-aware similarity, deterministic Top 5 ranking, the fixed 70/30 score, recommendation APIs, and bilingual style selection are implemented. The candidate catalog is generated in memory and explicitly synthetic.
- Phase 4 adds PostgreSQL/Alembic catalog tables, source-scoped creator authorizations, public-only catalog reads, an operator-local JSON import/revocation tool, YouTube Data API adapter with mock coverage and local quota/cache controls, sourced reference prices, currency-specific budget filters, and a bilingual `/catalog` page. Two bounded live YouTube searches were verified; no full admin UI/API or real creator recommendation integration is claimed.
- Phase 5.3 adds a nullable versioned cosmetic feature profile to existing products, validated HEX/RGB/CIELAB normalization, feature provenance and availability, supported product categories, synthetic draft isolation, duplicate-aware database dry-run validation, and bilingual catalog swatches/tags. No verified real products were imported in this run; actual counts are recorded in [`docs/PHASE_5_3_TEST_REPORT.md`](docs/PHASE_5_3_TEST_REPORT.md). Do not infer product recommendations or real-world suitability from this modeling work.
- Latest Phase 4 validation: backend suite **95 passed**, including the explicitly authorized real-photo PostgreSQL integration and YouTube error-path tests; Alembic schema check passed; frontend ESLint, TypeScript, and production build passed; Playwright **4 passed**. See [`docs/PHASE_4_TEST_REPORT.md`](docs/PHASE_4_TEST_REPORT.md) and [`docs/PHASE_4_9_REGRESSION_REPORT.md`](docs/PHASE_4_9_REGRESSION_REPORT.md).
- The current run used two authorized local photos of the same participant under different conditions and actual MediaPipe inference. The test verified single-face detection, 478 normalized landmarks, schema 2.0, PostgreSQL persistence, estimated skin/iris colors, correction, and deletion. It is a smoke test, not accuracy or statistical stability evidence. Historical stability observations are summarized without photos or raw landmarks in [`docs/FACIAL_FEATURE_STABILITY_REPORT.md`](docs/FACIAL_FEATURE_STABILITY_REPORT.md).
- Two live YouTube searches returned actual metadata; the final response contained three records. The API key was not printed and results were not imported into the catalog. The core browser workflow had already passed without a YouTube key.
- Phase 5.2 creator-submitted matching remains separate from the existing 70/30 synthetic matching workflow. Tutorial Suitability Matching is not implemented: YouTube metadata is not interpreted as tutorial suitability or creator facial features.
- Latest Phase 2.2 run: backend unit/API tests, actual-person integration, ESLint, TypeScript validation, production build, and the complete real-photo Playwright flow are recorded in [`docs/PHASE_2_2_TEST_REPORT.md`](docs/PHASE_2_2_TEST_REPORT.md). Exact final test counts are maintained there after the final rerun.
- Phase 3 validation, including a real-photo regression/browser run and synthetic feature ablation, is recorded in [`docs/PHASE_3_TEST_REPORT.md`](docs/PHASE_3_TEST_REPORT.md) and [`docs/MATCHING_EVALUATION_REPORT.md`](docs/MATCHING_EVALUATION_REPORT.md). These are prototype checks, not accuracy or suitability evidence.
- See [`docs/PHASE_2_1_TEST_REPORT.md`](docs/PHASE_2_1_TEST_REPORT.md) for Phase 2.1 evidence and [`docs/PHASE_2_TEST_REPORT.md`](docs/PHASE_2_TEST_REPORT.md) for the historical baseline. No analysis accuracy or real creator/product data is claimed.

## Technology

- Frontend: Next.js, React, TypeScript, Tailwind CSS
- Backend: Python, FastAPI, SQLAlchemy
- Database: PostgreSQL for local application development; SQLite remains available for isolated tests and existing local records
- Vision: MediaPipe Face Landmarker, OpenCV, NumPy
- External data: YouTube Data API and authorized shopping links
- Tests: Pytest and Playwright

## Repository layout

```text
BeautyMatch/
├── backend/                 # FastAPI analysis and persistence
├── frontend/                # Next.js application and analysis report UI
├── docs/                    # Plan, architecture, data/API design, checklist
├── .gitignore
└── README.md
```

See [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md), [`docs/API_ANALYSIS.md`](docs/API_ANALYSIS.md), and [`docs/IMPLEMENTATION_CHECKLIST.md`](docs/IMPLEMENTATION_CHECKLIST.md) for current milestones and API/checklist status. Matching behavior and boundaries are documented in [`docs/MATCHING_ALGORITHM.md`](docs/MATCHING_ALGORITHM.md), [`docs/MATCHING_CONFIGURATION.md`](docs/MATCHING_CONFIGURATION.md), [`docs/MATCHING_API.md`](docs/MATCHING_API.md), and [`docs/SYNTHETIC_DATASET.md`](docs/SYNTHETIC_DATASET.md). Product records and future scoring inputs are described in [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md), [`docs/COSMETIC_FEATURE_SCHEMA.md`](docs/COSMETIC_FEATURE_SCHEMA.md), [`docs/COSMETIC_FEATURE_DICTIONARY.md`](docs/COSMETIC_FEATURE_DICTIONARY.md), and [`docs/PRODUCT_DATA_COLLECTION_GUIDE.md`](docs/PRODUCT_DATA_COLLECTION_GUIDE.md). See [`docs/FACIAL_FEATURE_EXTRACTION.md`](docs/FACIAL_FEATURE_EXTRACTION.md), [`docs/FACIAL_FEATURE_PROFILE.md`](docs/FACIAL_FEATURE_PROFILE.md), and [`docs/ANALYSIS_LIMITATIONS.md`](docs/ANALYSIS_LIMITATIONS.md) for facial feature rules, schema, and limitations.

## Version control

The Git repository root is this `BeautyMatch/` directory. Keep it independent from parent directories and never stage files from `D:\` or another project. The initial repository snapshot is tagged `v0.2.2` and records the project as of Phase 2.2; it does not recreate or claim earlier Git history.

Before committing, review the staged file list and run `git diff --cached --check`. The root `.gitignore` excludes local environment files and credentials, databases, uploaded or real-person test data, facial landmark/private analysis data, downloaded model weights, virtual environments, dependencies, caches, and build outputs. Keep `.env.example`, dependency lock/configuration files, model download scripts, source, and documentation under version control. Never add photos, local database files, secrets, or model weights to force-include them.

Recommended workflow for future changes:

```powershell
git status --short
git switch -c phase-<number>-<short-name>
# Make and test the scoped changes.
git add <specific-files>
git diff --cached --check
git diff --cached --stat
git diff --cached
git commit -m "Describe the change"
```

Keep phase branches unmerged until the user explicitly approves integration. Use a private GitHub repository. Configure its URL as `origin` only after verifying the account/organization and repository name. Review the exact outgoing commits and files before every push; pushing is a separate, explicit action. Never commit credentials or personal facial data, and do not rewrite history to imply that commits existed before the initial snapshot.

## Local development

Requirements: Python 3.11+, Node.js 20+, npm, and the locally installed PostgreSQL service for the Phase 4 development backend. Navicat Premium is optional and can administer the database. SQLite remains available for isolated tests.

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python scripts\download_face_model.py
if (!(Test-Path .env)) { Copy-Item .env.example .env }
# Configure DATABASE_URL and SESSION_SECRET in the ignored local .env file.
python -m alembic -c alembic.ini upgrade head
python -m uvicorn app.main:app --reload --env-file .env
python -m pytest
```

PostgreSQL must be provisioned locally before running migrations. Follow [`docs/DATABASE_SETUP.md`](docs/DATABASE_SETUP.md) to create the least-privilege development database/user in Navicat and configure `.env`. The migration affects only the PostgreSQL database URL supplied to Alembic; it does not migrate or modify the existing SQLite database or its records.

The face model is downloaded from Google's official pinned MediaPipe model endpoint and checksum-checked. The ignored `backend/models/face_landmarker.task` asset is not committed. Hair segmentation uses the MediaPipe Hair Segmenter model published by `litert-community` under Apache-2.0; its revision and SHA-256 are pinned by the setup script. Download it with `python scripts\download_hair_model.py`. The model runs locally in the backend process; selfies are not sent to the model host or other third parties. If the optional hair model is not installed, hair color is Unknown and remains manually correctable.

Health check: `GET http://localhost:8000/api/v1/health`. OpenAPI documentation: `http://localhost:8000/docs`. Upload bodies are size-bounded and may be spooled to an OS temporary file during the request; temporary upload data is closed after processing. Only the structured report is persisted in the configured database (local PostgreSQL for application development; isolated SQLite for tests).

### Frontend

```powershell
cd frontend
npm install
if (!(Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm run dev
```

The frontend reads `NEXT_PUBLIC_API_BASE_URL` (default `/api/v1`). Next.js proxies that same-origin path to `http://127.0.0.1:8000`, keeping session cookies on the browser origin. Visit `http://127.0.0.1:3000/analysis` or `http://127.0.0.1:3000/catalog`.

### Tests

```powershell
cd backend
python -m pytest -m "not integration" -vv
python -m pytest -m integration -vv -s
python -m scripts.evaluate_matching
cd ..\frontend
npm run test:e2e
```

The evaluation command performs a deterministic, synthetic single-feature ablation; it does not measure real-world accuracy. The Playwright suite starts both local servers and covers a generated negative no-face case, language persistence, catalog behavior, and the consented real-photo workflow. The real-photo test requires `BEAUTYMATCH_REAL_FACE_CONSENT=1` and an absolute local photo path; it runs actual model inference, PostgreSQL persistence, report display, matching, correction, and deletion checks. See [`docs/PHASE_4_9_REGRESSION_REPORT.md`](docs/PHASE_4_9_REGRESSION_REPORT.md) for this run's results and optional local regression instructions.

From `backend`, the local catalog importer accepts explicitly authorized JSON records and supports dry-run validation before `--apply` (for example, `python scripts\import_catalog.py path\to\authorized-catalog.json`). Review the source and grants before import. Revoke a grant or run `python scripts\import_catalog.py --expire-youtube-data --apply` periodically to remove YouTube API metadata older than 30 days. This command is a local operator utility, not a protected multi-user administration system. The adapter has mock coverage and two successful bounded live searches; ongoing provider reliability, live quota exhaustion, and policy compliance remain unverified.

### Authorized real-person positive test

Only use photos you own or have explicit informed permission to process. Do not commit photos or place them outside the ignored local test directory.

1. Put at least two photos of the same participant, captured under different conditions, in `backend/tests/real_faces/`.
2. Name them `<participant>__<condition>.jpg` (for example `consented01__daylight.jpg` and `consented01__indoor.jpg`). The directory ignores all photos by default.
3. From `backend`, explicitly confirm authorization and run the actual MediaPipe integration:

```powershell
$env:BEAUTYMATCH_REAL_FACE_CONSENT = "1"
.\.venv\Scripts\python.exe -m pytest -m integration -vv -s tests\test_real_face_integration.py
```

The test checks the actual 478-point result, normalized geometry, skin and iris RGB/HEX/CIELAB, schema output, correction persistence, and report deletion, then prints preliminary cross-condition deltas. It makes no accuracy or stability guarantee. Without the consent flag and matching photo pair, pytest marks this positive test **skipped/blocked**, not passed.

To also validate the rendered report with the actual photo, start Playwright with the same authorization flag and an absolute local photo path:

```powershell
$env:BEAUTYMATCH_REAL_FACE_CONSENT = "1"
$env:BEAUTYMATCH_REAL_FACE_IMAGE = "D:\BeautyMatch\backend\tests\real_faces\consented01__daylight.jpg"
npm run test:e2e
```

This conditional browser test exercises the real upload and report, Chinese localization, manual correction/persistence, recommendation, catalog navigation, and deletion. It is skipped unless the local photo and explicit consent flag are present. Delete the report in the UI when done; the raw image is never saved by the API.

## Data, privacy, and demo status

- Selfies are sensitive personal data. Consent is required before validation or analysis. Upload spooling is closed in request cleanup; the decoded image and segmentation masks are transient and are never written to persistent storage. Photos are sent only to this BeautyMatch backend, not third-party analysis services. Landmark coordinates are returned only for the current report view and are not persisted.
- Saved reports are associated with a signed anonymous browser session, not formal member authentication. APIs enforce this session scope; do not use shared or production data. Formal account authentication, production retention policy, and encryption-at-rest are not implemented; PostgreSQL schema changes use Alembic migrations.
- Creator, tutorial, product, and pricing data must be authorized or supplied by the creator/administrator. Do not scrape at scale without permission.
- Demo records must be labeled as demo data; external API responses and validation results must never be fabricated.
- External shopping links lead away from BeautyMatch. The platform does not process payments or orders.

## Limitations

The two-photo positive test is a narrow smoke/stability observation, not an accuracy, fairness, or repeatability study. Hair segmentation can return Unknown; occlusion cannot be reliably detected from face-model outputs; facial and color rules remain uncalibrated heuristics. Formal authentication and creator-data governance remain absent. See [`docs/ANALYSIS_LIMITATIONS.md`](docs/ANALYSIS_LIMITATIONS.md), [`docs/PHASE_2_2_TEST_REPORT.md`](docs/PHASE_2_2_TEST_REPORT.md), [`docs/FACIAL_FEATURE_STABILITY_REPORT.md`](docs/FACIAL_FEATURE_STABILITY_REPORT.md), and [`docs/PHASE_3_READINESS.md`](docs/PHASE_3_READINESS.md).
