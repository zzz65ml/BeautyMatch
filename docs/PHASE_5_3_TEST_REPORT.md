# Phase 5.3 Test Report

## Scope and outcome

Phase 5.3 adds a versioned cosmetic feature profile to the existing product catalog, consistent color normalization, provenance and availability validation, import safeguards, PostgreSQL persistence, and bilingual catalog display. It does not implement Phase 5.4 recommendation scoring, change the existing 70/30 creator matching formula, add real creator/tutorial matching, or infer tutorial suitability from YouTube metadata.

## Actual PostgreSQL verification

- Applied Alembic revision `20261213_0006` from `20261212_0005` to the local `beautymatch_dev` database.
- `alembic check` reported: `No new upgrade operations detected.`
- Five PostgreSQL-marked integration tests passed. They included cosmetic feature JSON persistence and API output, normalized duplicate import rejection, existing catalog/reference-link behavior, PostgreSQL analysis persistence/deletion, and YouTube candidate persistence.
- The full backend suite also ran with `TEST_DATABASE_URL` pointed at the local PostgreSQL database.
- After tests and the CLI dry run, the PostgreSQL catalog contained **0 creators, 0 tutorial records, and 0 products**. Product totals were **0 total, 0 synthetic, 0 non-synthetic, 0 published, and 0 with feature profiles**; no product category had records. The test fixture was not left in the database.
- The migration adds one nullable JSON column. It did not migrate, overwrite, or delete SQLite records. No existing product rows were present in PostgreSQL at verification time, so preservation of populated PostgreSQL product rows was not empirically demonstrated; the migration itself is additive.

## Actual automated test results

| Validation | Result |
|---|---|
| Full backend suite with local PostgreSQL integration enabled | **130 passed, 1 skipped** |
| Skipped test | Authorized real-face integration; blocked because this run did not set `BEAUTYMATCH_REAL_FACE_CONSENT=1` and provide authorized participant photos |
| PostgreSQL-marked tests | **5 passed, 126 deselected** |
| Focused cosmetic/catalog unit tests | **48 passed, 1 deselected** |
| Frontend ESLint | Passed |
| TypeScript `npx tsc --noEmit` | Passed |
| Next.js production build | Passed; `/`, `/analysis`, and `/catalog` generated |
| Playwright | **3 passed, 1 skipped**; skipped test requires a locally authorized real selfie and consent flag |
| Catalog CLI synthetic-feature dry run against local PostgreSQL | Validated 1 explicitly synthetic draft with 1 feature profile; 0 database records changed |
| Alembic schema check | Passed; no pending operations |

The Playwright catalog test verifies the displayed HEX swatch, color family, finish, texture, manually checked shopping-link timestamp, and color-result disclaimer in both English and Chinese. Its catalog response is a UI fixture, not evidence that a real product exists. The PostgreSQL catalog integration also round-trips the optional link-check timestamp. The selfie-negative test exercised actual backend validation; no real-face inference was performed in this phase run.

## Data sourcing and separation

- Actual verified real products imported: **0**.
- Synthetic product fixtures remaining in PostgreSQL: **0**.
- Pending/draft product records remaining in PostgreSQL: **0**.
- Initial collection target remains 10 lipstick, 5 blush, and 5 eyeshadow products/shades; no target data was fabricated.
- Synthetic product imports are restricted to draft status, rejected from public listings, and cannot assert real product URLs, shopping links, or reference prices.
- Product and feature provenance are distinct from manual estimates and proposed rules. Unknown colors remain null; source-derived/manufacturer-provided colors require source URLs.
- HTTPS validation protects against unsafe URL forms, but the code does not maintain an authoritative retailer-domain allowlist. A human operator must verify the merchant/domain relationship before publication; this is a documented limitation.

## Matching and tutorial boundary

The existing Phase 3 70/30 creator matching formula and Phase 5.2 matching mode were not modified. The proposed product score `0.4/0.3/0.2/0.1` is an input contract only and is not computed. Foundation/concealer have no exact-skin-shade guarantee. Tutorial Suitability Matching remains unimplemented; YouTube metadata is isolated and is not used as creator facial data or tutorial suitability evidence.

## Reproducible commands

Run backend tests from `backend` with `TEST_DATABASE_URL` set locally to the PostgreSQL URL in the ignored `.env`; keep `YOUTUBE_API_KEY` and real-face consent unset for test isolation:

```powershell
python -m pytest -q -rs
python -m pytest -m postgresql -q
python -m alembic -c alembic.ini check
```

Run frontend validation from `frontend`:

```powershell
npm run lint
npx tsc --noEmit
npm run build
npm run test:e2e
```

Do not set the real-face consent flag unless the participant's explicit permission is confirmed and the authorized image is present locally.

## Readiness

Phase 5.3's schema, persistence, validation, importer, and bilingual display are ready as inputs for a separately scoped Phase 5.4 design. Before real recommendations, collect and review real product records, decide how missing scoring dimensions affect ranking, establish a verified retailer-domain review process, and obtain an authorized evaluation set. Phase 5.4 has not started.
