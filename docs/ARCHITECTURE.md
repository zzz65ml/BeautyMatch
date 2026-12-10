# System Architecture

## Logical view

```text
Browser (Next.js / React / TypeScript / Tailwind)
  ├── bilingual responsive UI, analysis report, and style selection
  └── JSON + multipart requests
          |
          v
FastAPI service (versioned analysis and recommendation APIs)
  ├── explicit consent and signed anonymous-session ownership
  ├── bounded upload validation and transient image processing
  ├── analysis: MediaPipe 478-point landmarks + OpenCV/NumPy features
  ├── optional local MediaPipe hair segmentation
  ├── explainable feature-dependent makeup color rules
  ├── matching: schema 2.0 adapter, quality-aware scoring, and explanations
  ├── SQLAlchemy persistence for profiles and authorized catalog records
  ├── Alembic-managed PostgreSQL schema; SQLite remains for isolated tests
  └── YouTube metadata adapter (optional key, mock-tested, bounded local quota/cache)

Matching uses versioned experimental parameters and an in-memory synthetic-only creator/tutorial catalog. The separate authorized catalog read APIs do not feed real profiles into the Phase 3 matcher. Two bounded live YouTube searches were verified for adapter behavior, but the catalog does not have a production synchronization workflow. No payment flow, formal account, or protected admin interface is implemented.
```

## Responsibilities and boundaries

- **Frontend:** presentation, client-side form feedback, locale selection, and API orchestration. It must not be trusted for authorization, scoring, or image validation.
- **FastAPI:** validates uploads, checks consent, applies anonymous session ownership, orchestrates image analysis, and returns documented response schemas. Uploaded data and masks are transient; no original image is written to application storage.
- **Analysis module:** emits makeup-relevant normalized geometry, visible-color samples, categories, provenance, and availability/quality data. It does not generate face embeddings, identity vectors, or attractiveness scores.
- **Makeup color rules:** select explainable preference-led palette ideas from available color features; they are not scientifically validated and are not matching scores.
- **Persistence:** PostgreSQL is the local application database with Alembic-controlled migrations. SQLite remains available for isolated tests and existing local records are not automatically migrated. Saved profiles and corrections are owner-scoped; the original selfie and landmark coordinates are not stored.
- **Matching module:** adapts the current session-owned schema 2.0 analysis, excludes unavailable or low-quality features, reports coverage/missing reasons, and ranks synthetic tutorials. The required overall formula is `0.7 * facial_feature_similarity + 0.3 * makeup_style_similarity`.
- **Synthetic catalog:** deterministic and in-memory, with explicit synthetic provenance; it contains no real creator or tutorial records.
- **Catalog operations:** public reads include only published records with active matching creator grants; product prices carry observation time and source. Local JSON import and grant revocation are CLI workflows, not multi-user admin services.
- **External adapters:** YouTube Data API transport, bounded quota/cache, and mocked tests are implemented; two bounded live searches were smoke-verified with the local key, but ongoing provider behavior remains unverified. No scraping. Shopping links are validated outbound URLs; BeautyMatch does not handle transactions.

## Privacy and security controls

- Require explicit, purpose-specific consent before processing a selfie; provide a clear deletion/retention explanation.
- Enforce MIME sniffing and actual image decoding, size/dimension limits, rate limits, and safe temporary-file cleanup. Never trust filename extensions.
- Do not log image bytes, tokens, credentials, or unnecessary feature data. Use HTTPS in deployment and secure, httpOnly, same-site session cookies or an equivalently reviewed auth design.
- Restrict current analysis records to the signed anonymous session. This is not formal member authentication; future member/account and admin routes require explicit authorization.
- Store secrets only in environment/secret-management facilities. Keep `.env`, user uploads, and generated artifacts out of version control.
- Define retention/deletion behavior before adding durable selfie storage. Apply data minimization to derived descriptors too.
- Treat provider content and creator-product claims as untrusted until sourced and verified; label demo and unverified records.

## Local recommendation contract

```text
facial_feature_similarity ∈ [0, 1]
makeup_style_similarity ∈ [0, 1]
overall = 0.7 * facial_feature_similarity
        + 0.3 * makeup_style_similarity
```

The two components are computed independently and accompanied by explanations. The prototype compares only dimensions available and sufficiently reliable for both sides, using FacialFeatureProfile schema 2.0 and [`MATCHING_CONFIGURATION.md`](MATCHING_CONFIGURATION.md). Missing dimensions reduce coverage and are not imputed. Candidates with insufficient facial evidence are excluded. All thresholds and distance mappings are experimental and have not been calibrated for real users or creators.

## Initial deployment topology

For development, run the Next.js dev server and FastAPI locally, with a developer-managed PostgreSQL instance when persistence is introduced. Production topology (containerization, object storage, CDN, hosting, backups, and monitoring) is deferred until deployment requirements are known. Any future image object store must use private access, short-lived authorization, encryption, and explicit retention/deletion controls.
