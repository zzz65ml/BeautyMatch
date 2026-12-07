# Initial Database and API Design

This is a logical design, not a claim that migrations or endpoints beyond the phase-1 health check already exist. Names/types are provisional until implemented and tested.

**Phase 2 update:** `POST /api/v1/analysis/validate`, `POST /api/v1/analysis/face`, `GET/PATCH/DELETE /api/v1/analysis/{id}` are now implemented with SQLite/SQLAlchemy and signed anonymous browser-session ownership. See [`API_ANALYSIS.md`](API_ANALYSIS.md) for the actual request/response, error, and cookie details. The remaining account/catalog endpoints below are still planned, not implemented.

## Database design

Use PostgreSQL, SQLAlchemy, and versioned Alembic migrations. Primary keys should be UUIDs; timestamps should be stored in UTC. Apply foreign keys, uniqueness constraints, indexes, and ownership checks in the implementation.

| Entity | Important fields and relationships |
|---|---|
| `users` | `id`, unique normalized `email`, `password_hash`, `role` (`member`/`admin`), `locale`, `created_at`, `disabled_at` |
| `consents` | `id`, `user_id`, `purpose`, `policy_version`, `granted_at`, `revoked_at`; retain only the consent evidence required by policy |
| `face_analyses` | `id`, `user_id`, `feature_schema_version`, structured descriptors (JSONB or normalized child rows), confidence/coverage, `created_at`, `deleted_at`; no source image or identity embedding |
| `analysis_history` | `user_id`, `analysis_id`, optional user label, `created_at`; enforce owner scope and deletion behavior |
| `creators` | `id`, display name, bio, locale, public profile URL, status, `data_source`, `authorized_at`, `created_at` |
| `creator_styles` | `creator_id`, controlled `style_id`, optional evidence/source and confidence; many-to-many |
| `makeup_styles` | controlled style key/labels for Natural, Neutral, Party, Cute, with localized names |
| `tutorials` | `id`, `creator_id`, title, description, locale, provider/video ID, canonical URL, status, source, fetched/verified timestamps |
| `products` | `id`, brand, name, category, shade/variant, tags, status, data source, created/updated timestamps |
| `product_prices` | `id`, `product_id`, amount as decimal, ISO currency, merchant, observed time, availability/source URL; price observations are time-bound |
| `creator_products` | `creator_id`, `product_id`, relation (`creator_confirmed`/`editorial`/`demo`), evidence URL, verification status/time |
| `tutorial_products` | `tutorial_id`, `product_id`, relation/evidence/source; do not imply creator endorsement without evidence |
| `product_alternatives` | `product_id`, `alternative_product_id`, rationale/tags; prevent self-reference and duplicates |
| `shopping_links` | `product_id`, merchant, canonical outbound URL, region, last checked, source; no payment/order fields |
| `favorites` | `user_id`, target type/id, created time; unique per user and target |
| `match_history` | `id`, `user_id`, `analysis_id`, selected style IDs, scoring version, component scores, explanations, created time |

Sensitive derived feature JSON should be minimized, access-controlled, and deleted when the user deletes associated history/account according to the documented retention policy. Index common catalog filters (style, category, status, locale) and owner/time history queries. Avoid storing external API credentials or raw response payloads unless there is a specific retention need.

## API conventions

- Base path: `/api/v1`; JSON for ordinary requests and responses, multipart only for selfie upload.
- Use explicit request/response schemas, stable error codes, pagination for catalog lists, ISO-8601 UTC timestamps, and ISO currency codes.
- Require authenticated member access for analysis/history/favorites and admin role for catalog/user administration. Enforce ownership on every member resource.
- API keys/passwords are never returned. Provider credentials and database URLs come from environment variables.

## Endpoint specification

| Method and path | Access | Purpose and key contract |
|---|---|---|
| `GET /health` | public | Service liveness/version; phase 1 returns `{"status":"ok"}` |
| `POST /auth/register` | public | Create member account; validate email/password and return safe account/session response |
| `POST /auth/login` | public | Authenticate; use reviewed secure session strategy |
| `POST /auth/logout` | member | Revoke current session |
| `GET /me` | member | Return current profile and locale |
| `POST /analyses` | member + consent | Multipart selfie; validate/decode, analyze transiently, persist compact report only; return analysis ID, schema version, descriptors, confidence/coverage and makeup-color suggestions |
| `GET /analyses/{analysis_id}` | owner/admin | Read saved structured report |
| `DELETE /analyses/{analysis_id}` | owner/admin | Delete report and associated history as policy specifies |
| `POST /matches` | member | Input analysis ID and selected style keys; return candidate IDs, both component scores, weighted score, coverage, explanations, and unavailable reasons |
| `GET /creators` | public/member | Filter/paginate authorized active creator catalog by style/locale |
| `GET /tutorials` | public/member | Filter/paginate by style, creator, locale; identify provider/source |
| `GET /products` | public/member | Filter by category/tags/budget/currency; include price timestamp, source, availability, alternative and outbound-link metadata |
| `GET /history` / `DELETE /history` | member | List or remove the current member's history |
| `GET /favorites` / `PUT /favorites` / `DELETE /favorites/{target}` | member | Manage owner-scoped favorites |
| `/admin/users`, `/admin/creators`, `/admin/tutorials`, `/admin/products` | admin | Paginated management APIs; changes preserve provenance and validate URLs/prices |

## Error behavior

Return consistent problem responses, for example `{"error":{"code":"invalid_image","message":"...","request_id":"..."}}`, with suitable HTTP status codes. Expected categories include `unauthorized`, `forbidden`, `validation_error`, `invalid_image`, `image_too_large`, `no_face_detected`, `analysis_low_confidence`, `not_found`, `rate_limited`, and `provider_unavailable`. Do not turn analysis failures into success-shaped empty recommendations.

## Environment variables (planned)

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string; required when persistence is enabled |
| `SECRET_KEY` | Session/token signing secret; never commit |
| `YOUTUBE_API_KEY` | Optional authorized YouTube Data API access |
| `NEXT_PUBLIC_API_BASE_URL` | Browser-visible backend API base URL |
| `MAX_UPLOAD_BYTES` | Server-side upload limit, with a conservative default selected and documented during implementation |

Local `.env.example` files contain placeholders only. Actual credentials belong in ignored local `.env` files or deployment secret management.
