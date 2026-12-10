# Phase 4.9 Regression Report

## Status

Phase 4.9 regression fixes and automated validation are complete on `feature/phase-4-data-management`. The user reports that manual website acceptance is complete. Local commits are recorded; no merge, release tag, or push has been performed. Phase 5 has not started.

## Root causes

### Language switching

The landing page, analysis workflow, and catalog previously kept independent component-level language state. A switch therefore affected only the current route, and a refresh or navigation returned the user to the page's default language. There was no shared persisted locale source.

### Selfie upload and analysis workflow

The frontend used an absolute `http://localhost:8000/api/v1` API URL while the website was accessed at `http://127.0.0.1:3000`. That split the browser UI and API across loopback hostnames and made credentialed requests and the `SameSite=Lax` anonymous-session cookie dependent on cross-origin behavior. The configured backend CORS list allowed both local hostnames, so the CORS allowlist itself was not the cause. During the original development session, Next.js also logged rejected HMR/font requests from the unapproved `127.0.0.1` dev origin. The captured pre-fix session did not issue an actual face-analysis POST, so there is no evidence of a MediaPipe, PostgreSQL, or image-validation exception; the demonstrated defect was the inconsistent browser-origin configuration and cross-origin session handling.

## Changes made

- Added one shared `LocaleProvider` for the landing page, analysis workflow, and catalog. It persists `en`/`zh` in a first-party cookie, synchronizes `<html lang>`, and reads the saved locale through `useSyncExternalStore` with a stable English server snapshot to avoid hydration mismatches.
- Changed the browser API default to same-origin `/api/v1` and added a Next.js rewrite to the local FastAPI origin. This keeps the browser session cookie on the website origin. Added both loopback hostnames to Next.js development origins.
- Updated Playwright's backend configuration to use the configured PostgreSQL URL when supplied; the real-face test verifies the active database and database user.
- Expanded browser regression coverage for language persistence, actual image preview and inference, schema 2.0 report rendering, manual correction, recommendation results, deletion, catalog navigation, and mobile overflow.
- Removed server-side `cookies()` access from the root layout. Under Next.js 16 Cache Components, that dynamic request access caused the production build to fail during static prerendering; the shared client locale store now preserves the selection without making the root layout dynamic.

No analysis feature identifiers, database profile fields, session ownership rules, image consent requirements, or Phase 3 scoring logic were changed.

## Verification results

| Validation | Result |
|---|---|
| Backend full Pytest suite | **95 passed** |
| Authorized real-face integration | Passed as part of the backend suite using a local same-participant pair captured under two conditions; actual MediaPipe inference, PostgreSQL, profile/correction persistence, and deletion were exercised |
| PostgreSQL identity | Test verified database `beautymatch_dev` and database user `beautymatch_app` |
| Alembic schema check | Passed; no new upgrade operations detected |
| Frontend ESLint | Passed with no warnings |
| TypeScript (`npx tsc --noEmit`) | Passed |
| Next.js production build | Passed; `/`, `/analysis`, and `/catalog` statically generated |
| Playwright | **4 passed, 0 skipped** |
| Synthetic matching evaluation | Completed against 100 synthetic candidates; implementation-sensitivity check only |
| YouTube live API | Two bounded searches succeeded; the final response contained 3 actual metadata records. Key value was not displayed or stored. |

The real-face tests verified one detected face, 478 finite normalized landmarks, valid normalized geometry, schema 2.0 availability/source metadata, estimated skin and iris RGB/HEX/CIELAB outputs, categories, makeup suggestions, and actual PostgreSQL persistence. The hair result is allowed to be estimated or unknown according to model availability and image quality. The real browser workflow additionally verified its analysis request stayed same-origin, correction persistence, style recommendation, record deletion (subsequent lookup returned 404), catalog navigation, and switching back to English after navigating in Chinese.

The configured YouTube key was used for two bounded live search requests after the first response hit a local Windows output-encoding error. The final request returned three videos with IDs, titles, channel IDs/names, and canonical watch URLs. The results were not imported or persisted; exact API metadata is omitted from repository documents to avoid retaining provider data beyond its permitted freshness window. Provider quota exhaustion was not induced; mocked tests cover quota errors, the local cap, connection failures, and timeouts.

The PostgreSQL catalog had zero creator, tutorial, and product records at inspection time. The separate in-memory synthetic matching dataset contains 20 creators and 100 tutorials. The matching engine remains synthetic-only; real creator/tutorial recommendations are not implemented.

The two-photo comparison is only a smoke observation. Raw landmarks, image files, exact per-person geometry/color values, and stability deltas are not included in this report or committed to the repository.

## Privacy and remaining limitations

- The authorized local photos were not uploaded to a remote service or added to Git. `backend/tests/real_faces/`, `.env`, the local SQLite database, downloaded models, and generated outputs remain ignored.
- The backend still uses an anonymous signed browser session, not formal member authentication. Session isolation is a local prototype boundary, not production account authorization.
- The catalog currently has no creator/product records. Recommendation candidates remain explicitly synthetic.
- Two bounded live YouTube searches were verified, but production quota availability, ongoing provider reliability, and creator authorization are not established. YouTube is not required by the local analysis or matching workflow.
- A successful smoke test does not prove demographic fairness, accuracy, repeatability, recommendation usefulness, or production readiness.
- The development servers used for Playwright were stopped after testing. No merge, release tag, or push was performed.

## Optional local regression instructions

Start PostgreSQL and the backend using the local ignored `backend/.env`:

```powershell
cd D:\BeautyMatch\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --env-file .env
```

In another terminal:

```powershell
cd D:\BeautyMatch\frontend
npm run dev
```

Open `http://127.0.0.1:3000/analysis`. Select 中文, confirm consent, choose an authorized local selfie, preview and validate it, and start analysis. Confirm the report, 478-point visualization, feature measurements, colors, and recommendations; correct a feature and save it; try a makeup style; open the catalog; switch back to English; then delete the report and confirm the deleted record is unavailable.

Do not send test photos to third parties or add them to Git. Manual acceptance is complete; Phase 5 still requires separate explicit user direction.
