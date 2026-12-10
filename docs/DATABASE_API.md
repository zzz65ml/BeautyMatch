# Database and API Design

This document describes the implemented local persistence contract and distinguishes the local prototype from future account and administration work. PostgreSQL schema changes are managed by Alembic. The current schema contains facial-analysis persistence and catalog entities for creators, scoped authorizations, tutorials, products, sourced price observations, shopping links, tutorial-product references, and product alternatives.

**Analysis API:** `POST /api/v1/analysis/validate`, `POST /api/v1/analysis/face`, and `GET/PATCH/DELETE /api/v1/analysis/{id}` use SQLAlchemy and signed anonymous browser-session ownership. The same record model is supported by SQLite for isolated tests and by PostgreSQL for local development. See [`API_ANALYSIS.md`](API_ANALYSIS.md) for request/response, error, and cookie details. Public catalog reads are implemented; import, revocation, and metadata expiry are local CLI operations rather than authenticated admin APIs.

PostgreSQL connection provisioning, Navicat settings, migration commands, and the real database integration test are documented in [`DATABASE_SETUP.md`](DATABASE_SETUP.md).

## Database design

Use PostgreSQL, SQLAlchemy, and versioned Alembic migrations. Catalog identifiers are UUID-formatted strings; timestamps are stored with timezone information. Foreign keys, uniqueness constraints, indexes, and catalog visibility checks are enforced by the schema and services.

| Entity | Important fields and relationships |
|---|---|
| `facial_analyses` | Implemented: `id`, signed anonymous `owner_session_id`, `created_at`, `profile_json`, `corrections_json`; no source image or raw landmarks |
| `creators` | Implemented: identity for public display only, locale, source, status, profile URL; listing requires an active `directory_listing` grant |
| `creator_authorizations` / `creator_authorization_scopes` | Implemented: evidence reference, granted/expiry/revocation timestamps, reason, and scoped grants (`directory_listing`, `tutorial_listing`, `product_mentions`) |
| `tutorials` / `tutorial_makeup_styles` | Implemented: creator, provider/video ID, URL, source, verification and YouTube metadata fetch timestamps, controlled makeup styles |
| `products` | Implemented: brand, name, category, shade, tags, status, provenance, source URL |
| `product_price_observations` | Implemented: decimal amount, ISO currency, named source URL, and observed timestamp; returned as an informational reference, not a live retail guarantee |
| `tutorial_products` | Implemented: editorial or creator-confirmed relation with evidence URL; creator-confirmed mentions require the corresponding grant |
| `product_alternatives` | Implemented: sourced rationale and distinct product references |
| `shopping_links` | Implemented: HTTPS outbound merchant URL and region; no payment/order fields |
| `users`, `consents`, `analysis_history`, `favorites`, `match_history` | Planned only; formal accounts and account-scoped history are not implemented |

Sensitive derived feature JSON should be minimized, access-controlled, and deleted when the user deletes associated history/account according to the documented retention policy. Index common catalog filters (style, category, status, locale) and owner/time history queries. Avoid storing external API credentials or raw response payloads unless there is a specific retention need.

## API conventions

- Base path: `/api/v1`; JSON for ordinary requests and responses, multipart only for selfie upload.
- Use explicit request/response schemas, stable error codes, pagination for catalog lists, ISO-8601 UTC timestamps, and ISO currency codes.
- Current analysis records remain scoped to a signed anonymous browser session, not a formal account. Authenticated member access and protected catalog/user administration are future work.
- API keys/passwords are never returned. Provider credentials and database URLs come from environment variables.

## Endpoint specification

| Method and path | Access | Purpose and key contract |
|---|---|---|
| `GET /api/v1/health` | public, implemented | Service liveness; returns `{"status":"ok"}` |
| `POST /auth/register`, `/auth/login`, `/auth/logout`, `GET /me` | planned | Formal account lifecycle and member profile |
| `POST /api/v1/analysis/validate` | public + explicit consent, implemented | Multipart photo validation; image is processed transiently |
| `POST /api/v1/analysis/face` | signed anonymous session + consent, implemented | Analyze photo; persist structured profile only |
| `GET/PATCH/DELETE /api/v1/analysis/{analysis_id}` | owning signed anonymous session, implemented | Read, correct, or delete an owned report |
| `GET /api/v1/recommendations/styles` | public, implemented | Return controlled makeup styles |
| `GET /api/v1/recommendations/demo-candidates` | public, implemented | Return labeled synthetic candidates only |
| `POST /api/v1/recommendations/match` | signed anonymous session, implemented | Rank synthetic candidates for an owned analysis and selected style |
| `GET /api/v1/catalog/creators` | public | Paginate published creators with a current `directory_listing` grant; optional locale |
| `GET /api/v1/catalog/tutorials` | public | Paginate published tutorials with current directory and tutorial grants; optional locale and `makeup_style`; stale YouTube API metadata is excluded |
| `GET /api/v1/catalog/products` | public | Paginate published products; optional locale/category; `max_price` and supported ISO `currency` must be supplied together and filter using the latest observation per currency |
| `backend/scripts/import_catalog.py` | local operator only | Validate/import JSON, revoke a grant, or delete expired YouTube metadata; this CLI is not an authenticated or multi-user admin interface |
| `GET /history` / `DELETE /history`; favorites APIs | planned | Require formal member ownership |
| `/admin/users`, `/admin/creators`, `/admin/tutorials`, `/admin/products` | planned | Protected paginated management APIs; local catalog mutation currently uses the operator CLI |

## Error behavior

Request validation errors use the API's stable error envelope. Catalog JSON import validation reports field paths in the local CLI. Expected analysis categories include `invalid_image`, `image_too_large`, `no_face_detected`, `analysis_low_confidence`, and `not_found`. Do not turn analysis failures into success-shaped empty recommendations.

## Environment variables

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy URL; use `postgresql+psycopg://` for PostgreSQL, or SQLite for isolated tests |
| `SESSION_SECRET` | Signed anonymous-session secret; never commit |
| `YOUTUBE_API_KEY` | Optional authorized YouTube Data API access |
| `NEXT_PUBLIC_API_BASE_URL` | Browser-visible backend API base URL |
| `MAX_UPLOAD_BYTES` | Server-side upload limit, with a conservative default selected and documented during implementation |

Local `.env.example` files contain placeholders only. Actual credentials belong in ignored local `.env` files or deployment secret management. PostgreSQL schema changes must use Alembic; application startup does not create PostgreSQL tables.
