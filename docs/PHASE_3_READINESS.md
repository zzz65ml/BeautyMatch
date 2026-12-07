# Phase 3 Readiness

## Status

**The local Phase 3 matching prototype is implemented and validated on `feature/phase-3-matching-engine`.** It adapts FacialFeatureProfile schema 2.0, ranks an in-memory synthetic tutorial catalog, and exposes a session-scoped API and bilingual UI. The branch remains unmerged and unpushed. Phase 4 has not started.

The prototype implements algorithm mechanics only. It is not approval for production use and is not evidence that real users or creators can be matched reliably.

## Blocker assessment

| Item | Blocks a local synthetic matching prototype? | Blocks real-data use or formal product deployment? | Current assessment |
|---|---|---|---|
| Real facial-analysis validation | No, not for algorithm mechanics on synthetic fixtures. | Yes, for claims or decisions based on real facial profiles; broad representativeness and accuracy remain unvalidated. | Actual model regression and real-photo browser flow passed with two authorized photos from one participant; this remains a smoke test only. |
| FacialFeatureProfile consistency | No; the prototype validates schema version, stable feature paths, source, status, quality, ranges, and missing handling. | Yes, until creator/member ingestion and migrations enforce the contract end to end. | Schema 2.0 adapter and availability/quality gates are implemented; manual correction coverage remains partial. |
| Formal user authentication | No. | Yes, before shared accounts, history, multi-user access, or production. | Current signed session only isolates an anonymous local demo. |
| Creator data authorization | No, for clearly synthetic profiles only. | Yes, before using any real creator image/profile or publishing related results. | No real creator profiles are part of this project. |
| Real creator dataset availability | No, for prototype behavior on synthetic data. | Yes, for real creator recommendations, validation, and external performance claims. | No authorized creator dataset is present. Never use unauthorized creator photos. |
| Matching algorithm evaluation | No, for exploratory mechanics with synthetic test profiles. | Yes, before real recommendations, ranking claims, or product release. | Deterministic feature ablation ran against 100 synthetic tutorials. It assesses implementation sensitivity, not accuracy or user relevance. |
| Hair segmentation limitations | No. Hair can be excluded or treated unavailable in the prototype. | It blocks any product claim or ranking policy that depends on reliable hair color. | Hair segmentation produced estimates in the two local test photos, but this does not calibrate its mask or color classifier. |

## Feature-contract audit

The profile dictionary uses stable nested identifiers such as `geometry.jaw_width_ratio`, `categories.face_shape`, and `colors.skin`. Numeric measurement bounds, units, normalization, provenance, availability, quality, and null behavior are documented in [`FEATURE_DICTIONARY.md`](FEATURE_DICTIONARY.md). Color is a structured object, not one scalar. Image quality is an extraction-quality signal, not a facial matching input.

- The versioned experimental configuration applies quality thresholds to image-derived values, including those with `status=available`, and a separate multiplier/threshold for estimates. Exclude unavailable, Unknown, Uncertain, and Unconfirmed values; never impute zero.
- Rule-derived face/chin/eye-opening labels now use `estimated` status and linked geometry quality. A rule label is not ground truth.
- Direct user correction is partial: face shape, eye-opening categories, eyelid categories, hair category, and skin/eye HEX are supported. Raw geometric measurements and chin category are not directly correctable.
- Manual source and user correction state must remain distinct from model estimates. A null quality for a manual selection means no image-derived reliability score is assigned.
- The redacted profile structure example in [`FACIAL_FEATURE_PROFILE.md`](FACIAL_FEATURE_PROFILE.md) contains no participant measurements or identifying data.

## Local prototype safeguards

1. The candidate engine accepts only records marked `data_source="synthetic"` and `is_synthetic=true`; synthetic catalog entries are generated in memory.
2. The API reads the user's stored profile by the current signed anonymous-session owner; it does not accept a client-supplied profile or owner ID.
3. Missing, Unknown, Uncertain, out-of-range, and insufficient-quality features are excluded rather than imputed. Coverage and exclusions are returned.
4. Weights, tolerances, compatibility values, and thresholds are isolated in versioned experimental configuration.
5. Do not copy real creator photographs or derive profiles without explicit authorization, documented purpose, and suitable rights.
6. No face embeddings, identity recognition, attractiveness scores, protected-trait inference, or seasonal color typing are used.
7. Do not claim real-world validity from synthetic outputs, feature ablation, or the two-photo smoke comparison.

## Production gates

Before any shared or public product use, implement and review authenticated member ownership, creator consent/authorization and provenance, retention/deletion policy, database migrations, transport/storage protections, rate limits, privacy/legal review, and a representative authorized evaluation plan. Validate real-member and real-creator profile ingestion against the same schema contract.

**Assessment:** the local synthetic matching prototype is ready for local feature-adapter experimentation, not for real-data recommendations or production. Formal authentication and a real creator database do not block isolated local prototype work, but both are required before shared or production use. The branch remains unmerged; Phase 4 has not started.
