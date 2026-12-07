# System Architecture

## Logical view

```text
Browser (Next.js / React / TypeScript / Tailwind)
  ├── bilingual responsive UI and accessible forms
  └── JSON + multipart requests
          |
          v
FastAPI service (versioned analysis API)
  ├── explicit consent and signed anonymous-session ownership
  ├── bounded upload validation and transient image processing
  ├── analysis: MediaPipe 478-point landmarks + OpenCV/NumPy features
  ├── optional local MediaPipe hair segmentation
  ├── explainable feature-dependent makeup color rules
  └── SQLAlchemy analysis-profile persistence
          |
          +---- SQLite by default; PostgreSQL is configurable

Phase 3 account, creator/catalog, matching, YouTube, and shopping integrations are not implemented.
```

## Responsibilities and boundaries

- **Frontend:** presentation, client-side form feedback, locale selection, and API orchestration. It must not be trusted for authorization, scoring, or image validation.
- **FastAPI:** validates uploads, checks consent, applies anonymous session ownership, orchestrates image analysis, and returns documented response schemas. Uploaded data and masks are transient; no original image is written to application storage.
- **Analysis module:** emits makeup-relevant normalized geometry, visible-color samples, categories, provenance, and availability/quality data. It does not generate face embeddings, identity vectors, or attractiveness scores.
- **Makeup color rules:** select explainable preference-led palette ideas from available color features; they are not scientifically validated and are not matching scores.
- **Persistence:** SQLite is the local default, with PostgreSQL configurable. Saved profile and corrections are owner-scoped; the original selfie and landmark coordinates are not stored.
- **Matching module:** not implemented. Future matching must compare available features only and report coverage/missing reasons.
- **External adapters/catalog/accounts:** not implemented in Phase 2.1.
- **External adapters:** isolate YouTube credentials, quotas, and provider-specific response mapping. No scraping. Shopping links are validated outbound URLs; BeautyMatch does not handle transactions.

## Privacy and security controls

- Require explicit, purpose-specific consent before processing a selfie; provide a clear deletion/retention explanation.
- Enforce MIME sniffing and actual image decoding, size/dimension limits, rate limits, and safe temporary-file cleanup. Never trust filename extensions.
- Do not log image bytes, tokens, credentials, or unnecessary feature data. Use HTTPS in deployment and secure, httpOnly, same-site session cookies or an equivalently reviewed auth design.
- Restrict current analysis records to the signed anonymous session. This is not formal member authentication; future member/account and admin routes require explicit authorization.
- Store secrets only in environment/secret-management facilities. Keep `.env`, user uploads, and generated artifacts out of version control.
- Define retention/deletion behavior before adding durable selfie storage. Apply data minimization to derived descriptors too.
- Treat provider content and creator-product claims as untrusted until sourced and verified; label demo and unverified records.

## Future recommendation contract (not implemented)

```text
facial_feature_similarity ∈ [0, 1]
makeup_style_similarity ∈ [0, 1]
overall = 0.7 * facial_feature_similarity
        + 0.3 * makeup_style_similarity
```

The two components are computed independently and accompanied by explanations. Each component compares only dimensions available and sufficiently reliable for both sides, using a versioned feature schema and documented normalization. Missing dimensions reduce coverage and are not imputed. When either required component is unavailable, return an unavailable/partial result with a reason instead of a fabricated overall score. Confidence thresholds and distance mappings must be selected and evaluated during the proof-of-concept phase, not guessed in production.

## Initial deployment topology

For development, run the Next.js dev server and FastAPI locally, with a developer-managed PostgreSQL instance when persistence is introduced. Production topology (containerization, object storage, CDN, hosting, backups, and monitoring) is deferred until deployment requirements are known. Any future image object store must use private access, short-lived authorization, encryption, and explicit retention/deletion controls.
