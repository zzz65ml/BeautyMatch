# Makeup Style Taxonomy Refinement

## Scope and development status

Phase 5.1–5.3 were already implemented on `feature/phase-5-personalized-recommendations`. Phase 5.4 product ranking was not started and is not started by this refinement. `MATCHING_ENGINE_DESIGN.md` does not exist in this repository; the existing engine design is documented in `MATCHING_ALGORITHM.md` and `MATCHING_CONFIGURATION.md`. The repository has a frontend-only `AGENTS.md`; no root `AGENTS.md` was present.

MediaPipe analysis, schema 2.0, facial weights and quality gates, session ownership, creator authorization, PostgreSQL records and YouTube transport remain in the existing architecture. No external prototype repository was consulted.

## Primary styles

The previous active taxonomy was Natural, Neutral, Party and Cute. New selection controls and recommendation requests accept exactly one of these six values:

| ID | English | Chinese | Definition |
|---|---|---|---|
| natural | Natural / No-Makeup | 日常自然妆 | Sheer base, subtle eyes and natural lips. |
| clean_girl | Clean Girl | 清透干净妆 | Fresh complexion, neat eyebrows and luminous finish. |
| soft_glam | Soft Glam | 精致轻柔美妆 | Blended eyeshadow, soft contour, refined base and defined lashes. |
| cute | Cute / Sweetheart | 甜美少女妆 | Rosy cheeks, pink or peach colors and delicate eye makeup. |
| cool_tone | Cool Tone | 冷调氛围妆 | Muted pink, mauve, gray-brown and cool rose palettes. |
| baddie | Baddie / It Girl | 辣妹网感妆 | Defined eyeliner, sculpted contour, lashes and lip definition. |

These are aesthetics and preferences, not ethnicity, nationality, gender identity, attractiveness or verified facial measurements. `neutral` and `party` remain readable historical values in catalog/product schemas and the database. They are excluded from new request selections. Candidates with only deprecated labels are excluded with `deprecated_tutorial_styles_require_review`. Mixed labels use only active labels. Neither legacy value is automatically converted. A Party tutorial may receive `preference:party_ready` after evidence-supported review.

## Optional tag dictionary

The API uses namespaced IDs. In particular, primary style `cool_tone` is different from tag `preference:cool_tone`.

| Namespace | IDs (prefix each with the namespace and a colon) |
|---|---|
| aesthetic | korean_inspired, douyin_inspired, thai_inspired, japanese_inspired, mood_makeup, bambi_eyes, doll_eyes |
| technique | winged_eyeliner, eye_brightening, rosy_cheeks, glossy_lips, lip_overlining, soft_contour, defined_lashes, nose_shading, dewy_base, matte_base |
| preference | beginner_friendly, no_foundation, everyday, party_ready, eye_focused, lip_focused, warm_tone, cool_tone |

`TagEvidence` contains `tag`, `supported`, `evidence_kind`, `source_reference` and `review_status`. Evidence kinds distinguish `observed_technique`, `tutorial_suitability`, `product_attribute` and `manual_preference`. Tutorials reject product-attribute evidence; products accept only product attributes or manual preference assignments. Duplicate and contradictory annotations are rejected. Pending/rejected evidence cannot affect compatibility. User preference selection itself needs no candidate evidence claim.

## Experimental style matrix

The active matrix lives in `backend/app/recommendations/matching_config_v2.json`, version `matching-experimental-v2`. The original v1 JSON remains unchanged for historical reference. Its historical schema is not accepted by the current six-style configuration loader.

| | Natural | Clean Girl | Soft Glam | Cute | Cool Tone | Baddie |
|---|---:|---:|---:|---:|---:|---:|
| Natural | 1.00 | 0.90 | 0.60 | 0.65 | 0.60 | 0.30 |
| Clean Girl | 0.90 | 1.00 | 0.70 | 0.65 | 0.65 | 0.40 |
| Soft Glam | 0.60 | 0.70 | 1.00 | 0.55 | 0.70 | 0.85 |
| Cute | 0.65 | 0.65 | 0.55 | 1.00 | 0.80 | 0.45 |
| Cool Tone | 0.60 | 0.65 | 0.70 | 0.80 | 1.00 | 0.65 |
| Baddie | 0.30 | 0.40 | 0.85 | 0.45 | 0.65 | 1.00 |

These are proposed experimental assumptions, not scientifically validated measurements. Configuration validation requires exactly six unique active styles, complete rows, symmetry, unit diagonal and values in [0,1]. For multiple reviewed candidate labels, `P = max(matrix[selected][active_label])`. Order and duplicate labels cannot change the score. A primary style can be recorded explicitly in tutorial annotations; additional style labels remain supported through the existing relation table.

## Tag compatibility and missing evidence

Let U be the set of selected optional tags and K its subset with approved positive or explicit negative candidate evidence. Coverage is `|K| / |U|`. Unknown tags do not enter the compatibility numerator or denominator. For coverage of at least 0.5, `T = count(supported tags in K) / |K|`. Below 0.5, or with no known evidence, T is null and style scoring falls back to P. With no selected tags, T is null, coverage is 0 and S = P.

When T is available, `S = 0.8 * P + 0.2 * T`. The primary-style weight and minimum coverage are configurable experimental values. Partial coverage is returned explicitly; T describes the known subset, not all requested preferences. Missing evidence is neither a confirmed mismatch nor a perfect match. Negative evidence is a real zero contribution. Contradictory approved evidence raises an error.

The unchanged overall formula is `0.7 * F + 0.3 * S`. With tag evidence this expands to `0.7 * F + 0.24 * P + 0.06 * T`; with fallback it is `0.7 * F + 0.3 * P`. Facial feature adaptation, scoring and coverage are unchanged.

## Database and API

Migration `20261214_0007` extends `ck_tutorial_makeup_styles_key` to six active plus two deprecated values and adds nullable `tutorials.annotations_json`. It performs no data reclassification or deletion. The existing product feature JSON holds optional product tags; no duplicate tables are introduced. Downgrade refuses to discard populated annotations or invalidate new-style records.

The local tutorial importer accepts optional `annotations` with `primary_style`, `review_status`, `source_reference` and typed `tags`. Approved classification requires a source reference, and primary style must also appear in the tutorial's existing style labels. When annotations are supplied, pending/rejected classifications are excluded from creator matching. Historical verified creator submissions without this optional JSON retain their previous eligibility, subject to active labels and authorization.

`POST /api/v1/recommendations/match` adds optional `optional_tags` (up to 25 supported namespaced values) and retains the existing `candidate_mode`. Responses include `primary_style_similarity`, nullable `tag_compatibility_score`, `tag_evidence_coverage`, facial and combined style scores, overall score, reasons, source, mode and limitations. The batch status is `ok` or `insufficient_data`. Invalid new primary styles and unsupported tags receive validation errors. Analysis ownership is still checked through the existing signed session.

`synthetic` and `creator_submitted` remain separate explicit modes. Real matching still requires one active, unexpired, non-revoked grant covering `directory_listing`, `tutorial_listing` and `feature_profile`, plus a valid authorized schema 2.0 profile. No real candidates means an explicit empty result; there is no synthetic fallback in real mode. Tutorial Suitability Matching remains unimplemented and is explained as unavailable in the UI. Storing suitability evidence does not make it measured creator geometry or enable a suitability ranker.

## Frontend

Six responsive, mutually exclusive cards use original inline SVG illustrations and bilingual names/descriptions. Optional tags are grouped into three multi-select sections. The shared LocaleProvider remains the only language state. The matching page exposes synthetic/authorized-creator modes and reports tag coverage and fallback. No creator photographs are built-in assets. The historical catalog can still display legacy labels.

## Product compatibility boundary

`lip_tint` and `lip_liner` are now explicit categories alongside existing `eyeliner`; they must not be forced into lip gloss or lipstick. Products support active and historical style tags plus typed optional evidence. A style tag is not evidence of skin-tone compatibility. No colors, retailer links or prices are fabricated.

The proposed product design is stored in `product_scoring_design.json`: `0.4 * color + 0.3 * style + 0.2 * product features + 0.1 * tutorial relevance`. It is marked experimental and unimplemented. Priority categories are lipstick, lip tint, lip gloss, blush and eyeshadow. Missing-dimension eligibility/normalization still requires a separately scoped Phase 5.4 implementation and evaluation.

## Collection and evidence workflow

The latest source was `data_collection/reports/BeautyMatch_Data_Collection_Final_Review.xlsx`, newer than the open 40-video workbook. The new version is `data_collection/pending_review/BeautyMatch_Data_Collection_Style_Updated.xlsx`. Originals remain intact. The update retains the 40 original tutorials, 211 product mention rows, 210 deduplicated variants, 20 catalog candidates and later priority/review queues.

Fifteen bounded API queries returned 26 metadata candidates (two per named missing tutorial query, one per four facial-technique queries). IDs are deduplicated against the original workbook. Search keywords are never verified annotations. Close title matches, original/updated tutorials and similarly named channels remain pending identity review. Darcie Baby's exact Sweetheart tutorial was unresolved and has no invented ID. No video/image downloading, creator facial extraction, catalog import or publication occurred.

Fifteen owner-supplied style proposals remain separate from approved fields. Thirteen product observation candidates contribute 19 separately typed evidence rows. Owner-reported screenshots were not independently inspected. Product shown, verbal identification, intended use, swatch, direct application, shopping showcase, description mention and official metadata remain distinct. Missing timestamps stay blank; uncertain variants use Unknown. The THB 900 MAKE UP FOR EVER observation is a showcase reference with unknown retailer/observation details, not actual-use proof. Peripera lip liner 01 is not merged into the previously collected lip tint 17.

API metadata must be refreshed/deleted by its recorded 30-day deadline. The existing expiry workflow covers the new pending workbook filename; the raw taxonomy lookup is included in raw-data expiry. Copies in reports, priority excerpts and derived review records also require operator review for retention. No pending workbook rows are automatically imported. All real-data outputs and authorizations remain Git-ignored.

## Proposal sections requiring owner review

Update the requirements and use cases, makeup taxonomy, ER/data dictionary, API contracts, recommendation methodology and formulas, interface mockups, data sourcing/consent, evaluation plan and limitations. Explain experimental weights and separate creator facial matching from tutorial suitability and product ranking. The formally submitted proposal was not modified.
