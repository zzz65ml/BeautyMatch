# Phase 4 Data Management Test Report

## Scope and status

Phase 4.1–4.7 implementation and Phase 4.8–4.9 regression checks were performed on `feature/phase-4-data-management`. The Phase 3 matching implementation and its fixed 70/30 scoring rule were not changed. The user reports that manual website acceptance is complete. Local commits have been recorded; merging, tagging, and pushing remain pending explicit approval. Phase 5 has not started.

The local catalog is separate from the Phase 3 recommendation candidates. Phase 3 still uses only its labeled synthetic dataset.

## Implemented

- PostgreSQL 19.0 local database access through `DATABASE_URL`, SQLAlchemy, and Alembic. Revision `20261210_0003` was applied to `beautymatch_dev`; `alembic check` reported no pending schema operations.
- SQLite in-memory tests remain supported. The existing SQLite database was not migrated, rewritten, or deleted.
- Creator, scoped authorization, tutorial, controlled style, product, outbound link, price observation, tutorial-product evidence, and sourced alternative records.
- Public catalog read APIs filter published creator/tutorial records through active, unexpired, non-revoked required scopes.
- Local JSON catalog import with validation-only mode, transactional apply, grant revocation, and explicit removal of expired or timestamp-less YouTube API metadata.
- Optional YouTube Data API adapter with response validation, typed provider/quota errors, a bounded 15-minute process-local cache, and a per-key UTC daily request limit. Two bounded live searches were also verified.
- Product prices are source-linked observations, not live price or stock claims. Currency and maximum price are required together. Same-timestamp price observations use a deterministic conservative ordering.
- Responsive bilingual `/catalog` page with creator/tutorial/product listings, source links, price timestamps, alternatives, and currency-specific budget filtering.

## Phase 4.9 actual verification

| Check | Result |
|---|---|
| Full backend suite | **95 passed**. Explicit real-photo consent was enabled; the same-participant, two-condition MediaPipe integration ran rather than skipping. Includes quota and network-error tests. |
| PostgreSQL verification | Passed against `beautymatch_dev` as `beautymatch_app`; the real-face test verified schema 2.0 report persistence, correction persistence, and deletion. |
| Alembic schema check | Passed; no new upgrade operations detected. |
| Frontend ESLint | Passed with no warnings. |
| TypeScript validation (`npx tsc --noEmit`) | Passed. |
| Production build (`npm run build`) | Passed; all app routes were statically generated. |
| Playwright suite | **4 passed, 0 skipped**; includes language persistence, negative no-face validation, catalog navigation, and actual real-face analysis. |
| Real-face Playwright regression | Passed; verified same-origin API response, 478 landmarks, report rendering, correction persistence, synthetic tutorial recommendation, deletion/404, Chinese-to-English switching, refresh, and catalog navigation. |
| Synthetic matching evaluation | Completed; details below. It uses synthetic profiles only and is not accuracy evidence. |
| Live YouTube API | Succeeded. Two small `search.list` requests were made; the final response returned 3 metadata records. The API key was not printed and records were not imported. |

The real-photo test used two locally authorized images captured under different conditions. It verified actual single-face inference, 478 finite normalized landmarks, geometric features and categories, skin/iris RGB/HEX/CIELAB estimates, the schema 2.0 profile, makeup suggestions, and PostgreSQL persistence. Hair output is handled as estimated or unknown according to model availability and image quality. Exact biometric deltas and raw landmarks are intentionally not copied into this repository.

### Live YouTube metadata

The local `backend/.env` contained a configured `YOUTUBE_API_KEY`; its value was never displayed. Two `search.list` requests for `makeup tutorial` succeeded, each returning three results. The first successful response encountered a Windows console encoding error while printing a Unicode title; the second request used UTF-8 output. Video IDs, titles, channel IDs/names, and canonical watch URLs were present and verified. Search results were not imported or persisted; exact API metadata is omitted from this repository to avoid retaining provider data beyond its permitted freshness window.

Provider quota exhaustion was not intentionally triggered; mocked tests cover provider `quotaExceeded`, the local daily request limit, connection errors, and timeouts. Core analysis/matching browser tests have also passed with the API key empty.

### Current local database contents

At inspection time, PostgreSQL was `beautymatch_dev`, connected as `beautymatch_app`, at Alembic head `20261210_0003`. Catalog table counts were zero for creators, authorizations, tutorials, products, shopping links, reference prices, and alternatives. Public authorized creator/tutorial counts and published product counts were also zero; invalid price/link counts were zero over the empty tables. PostgreSQL integration tests exercise import, active-scope publication, revocation, source-linked prices, and external shopping links using disposable fixtures and clean them up. The in-memory synthetic matching dataset remains separate, with 20 creator profiles and 100 tutorials. No real directory records are connected to the matching engine.

The earlier Phase 4.8 counts in prior working notes are historical and superseded by this final acceptance run.

The YouTube adapter tests use `httpx.MockTransport`; they verify parsing, malformed-item handling, quota errors, configuration errors, local limits, caching, connection errors, and timeouts. The two live searches verify the configured credential and current search endpoint response, but do not establish future quota availability or provider reliability.

## Matching regression observation

The deterministic local ablation script was rerun and reported:

- Dataset: `synthetic-catalog-v1`; 100 generated tutorial candidates.
- Selected style: `natural`.
- Baseline Top 5: `synthetic-tutorial-021`, `synthetic-tutorial-025`, `synthetic-tutorial-001`, `synthetic-tutorial-005`, `synthetic-tutorial-069`.
- Removing `geometry.cheekbone_width_ratio` retained 3 of 5 baseline candidates (Jaccard 0.4286) and changed the mean score by 0.00869.

These are synthetic implementation-sensitivity results only. They are not recommendation accuracy, effectiveness, fairness, or user-outcome evidence.

## Privacy and operational limits

- `backend/.env`, local SQLite files, real-face test images, downloaded vision models, and frontend dependencies/build outputs are ignored by Git. Tracked-file review found only the safe `.env.example` templates; no local database, real photo, model weight, or private analysis artifact is tracked.
- Database credentials, API key, and session secret values were not printed or committed. Search metadata was retrieved from YouTube only; no selfie, facial profile, or database record was sent to an external provider.
- Catalog authorization is only as trustworthy as the local operator's evidence reference and import process. There is no authenticated admin API/UI or formal account authorization in this phase.
- The metadata expiration command is manual. Operators using YouTube API data must schedule or regularly run the cleanup command; no Windows Task Scheduler job was created.
- HTTPS URL validation excludes credentials, IP literals, nonstandard ports, localhost, and reserved/local suffixes. It does not resolve DNS or verify that a cited source page is authoritative. BeautyMatch does not fetch shopping URLs.
- Product price observations are not refreshed automatically and do not guarantee current retail price, inventory, or availability.

## Manual checks

1. Follow `DATABASE_SETUP.md` to configure the local PostgreSQL connection. Use Navicat to inspect the `beautymatch_dev` schema at revision `20261210_0003`.
2. From `backend`, run `python scripts/import_catalog.py path\to\authorized-catalog.json` for validation only. For `--apply`, first load `DATABASE_URL` from `.env` in PowerShell as described in `DATABASE_SETUP.md`; review authorization, evidence, sources, and locales before importing.
3. Revoke a grant with `python scripts/import_catalog.py --revoke-authorization <id> --reason "<reason>" --apply`.
4. Run `python scripts/import_catalog.py --expire-youtube-data --apply` regularly if YouTube API metadata has been imported.
5. Start the frontend and backend, open `/analysis`, switch languages, and run the complete consented selfie flow. Then open `/catalog`, switch languages, and try a maximum price with each supported currency. The authorized catalog is expected to remain empty until records are explicitly imported.
6. To repeat the actual-person regression, set `BEAUTYMATCH_REAL_FACE_CONSENT=1` and provide an absolute local photo path via `BEAUTYMATCH_REAL_FACE_IMAGE`. Keep the image under the ignored local test directory and never commit or send it to a third party.
