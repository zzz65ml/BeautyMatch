# Cosmetic Feature Dictionary

This dictionary defines stable, English-only product identifiers. Interface labels are translated by the frontend locale dictionary; product keys and stored data do not vary by language.

## Product identity and category

| Field | Type and legal values | Unit / normalization | Source and missing behavior |
|---|---|---|---|
| `id` | Existing UUID product identifier | UUID string | Assigned by the catalog importer; required. |
| `brand` | String, 1–160 characters | Trim surrounding whitespace; identity comparison is case-insensitive | Brand packaging or official product source; required. |
| `name` | String, 1–240 characters | Trim surrounding whitespace; identity comparison is case-insensitive | Official product source; required. |
| `category` | `lipstick`, `lip_gloss`, `blush`, `eyeshadow`, `foundation`, `concealer`, `eyeliner`, `mascara`, `contour`, `highlighter`, `eyebrow`, `setting_powder`, `other` | Stable lowercase enum | Required; never localized in storage. |
| `shade` | Nullable string, max 120 characters | Preserve the source's shade label | Official source where available; null if no named shade or unknown. |
| `feature_profile.schema_version` | Literal `1.0` | Version string | Required when a profile is present. |
| `feature_profile.shade_code` | Nullable string, 1–80 characters | Preserve source code; no invented code | Manufacturer or approved source; null when unknown. |

The catalog's relational `brand`, `name`, `category`, and `shade` fields form the product record; the feature profile supplements them rather than duplicating them.

## Color

| Field | Type and legal values | Unit / normalization | Source and missing behavior |
|---|---|---|---|
| `representative_color.source` | `manufacturer_provided`, `source_derived_approximate`, `manual_estimate`, `synthetic`, `unknown` | Stable provenance enum | Required; default `unknown`. |
| `representative_color.hex` | Nullable `#RRGGBB` | Uppercase HEX; each channel 00–FF | Supplied, derived from RGB, or null. |
| `representative_color.rgb` | Nullable integer triplet | sRGB channel values `[0,255]` | Supplied, derived from HEX, or null. |
| `representative_color.lab` | Nullable float triplet | OpenCV sRGB-to-CIELAB: `L* [0,100]`, `a* [-128,127]`, `b* [-128,127]` | Derived from HEX/RGB or source-supplied within tolerance; null if unavailable. |
| `representative_color.color_family` | `red`, `pink`, `coral`, `peach`, `orange`, `brown`, `nude`, `mauve`, `purple`, `berry`, `rose`, `bronze`, `gold`, `champagne`, `neutral`, `unknown` | Stable lowercase enum | Only record when supported by the reviewed source; otherwise `unknown`. |
| `representative_color.source_url` | Nullable public HTTPS URL | Must have public DNS host, standard HTTPS port, and no embedded credentials | Required for manufacturer/source-derived color; optional for a manual estimate; null for unknown. |

HEX, RGB, and CIELAB values must be internally consistent. Unknown colors contain no HEX/RGB/Lab values or color source URL. Manufacturer-provided data, approximate values derived from a source image, manual estimates, and synthetic test values are distinct; an estimate is not an in-use swatch guarantee.

## Finish, texture, and style

| Field | Type and legal values | Unit / normalization | Source and missing behavior |
|---|---|---|---|
| `finish_tags` | Unique multi-select of `matte`, `satin`, `glossy`, `shimmer`, `metallic`, `natural`, `dewy` (0–7 values) | Lowercase enum list | Source-supported claims only; empty list means unknown/not collected. |
| `texture_tags` | Unique multi-select of `cream`, `liquid`, `powder`, `gel`, `stick`, `balm` (0–6 values) | Lowercase enum list | Source-supported product format; empty list means unknown/not collected. |
| `makeup_style_tags` | Unique multi-select of `natural`, `neutral`, `party`, `cute` (0–4 values) | Lowercase enum list | Editorial/proposed style association; do not present as manufacturer fact unless the cited source says so. |

## Compatibility and status

| Field | Type and legal values | Unit / normalization | Source and missing behavior |
|---|---|---|---|
| `compatibility_attributes.documented_color_families` | Unique list of up to 16 `CosmeticColorFamily` values | Same enum as color family | A documented attribute; empty if not sourced. |
| `documented_facial_feature_claims[].feature_id` | `categories.face_shape`, `categories.left_eye_shape`, `categories.right_eye_shape`, `categories.chin_geometry`, `colors.skin`, `colors.eyes` | Stable schema 2.0 feature ID | Only a cited product claim, never a guess. |
| `documented_facial_feature_claims[].values` | 1–20 unique non-empty strings | Controlled source text; max 500-character rationale | Requires a public HTTPS evidence URL. |
| `proposed_rules[].rule_id` | Lowercase key matching `[a-z][a-z0-9_.-]{1,63}` | Stable experimental identifier | Proposed recommendation rule, not a product fact. |
| `proposed_rules[].feature_ids` | 1–6 unique feature IDs from the allowlist above | Stable schema 2.0 identifiers | Must remain `experimental`; no evidence URL is asserted by this field. |
| `feature_availability` | Map over the fixed key set listed below | `available`, `unknown`, `not_applicable`, `proposed_rule` plus provenance | Defaults to `unknown`; known profile values must have corresponding availability. |
| Availability `source` | `manufacturer_provided`, `official_source`, `creator_submitted`, `editorial`, `manual_estimate`, `proposed_rule`, `synthetic`, `unknown`, `not_applicable` | Stable provenance enum | Verified factual values from sourced origins need a public HTTPS source URL. |
| `verification_status` | `unverified`, `source_verified`, `reviewed` | Stable status enum | Defaults to `unverified`. |
| `last_verified_at` | Nullable timezone-aware datetime | ISO 8601 | Null if unverified; cannot be future-dated. |
| Product `data_source` | `creator_submitted`, `editorial`, `synthetic` | Existing catalog enum | Synthetic product records remain draft-only. |

Allowed availability map keys:

- `shade_name`
- `shade_code`
- `representative_color`
- `finish_tags`
- `texture_tags`
- `makeup_style_tags`
- `compatibility.documented_color_families`
- `compatibility.documented_facial_feature_claims`
- `compatibility.proposed_rules`

## Price and external shopping links

Prices remain separate observations, not part of the feature profile. Amount must be greater than zero with at most two decimal places; supported currencies are `AUD`, `CAD`, `CNY`, `EUR`, `GBP`, `HKD`, `JPY`, `KRW`, `SGD`, and `USD`. Each observation requires a source name, public HTTPS source URL, and timezone-aware, non-future observation time. No price means unknown price; do not substitute a typical or inferred value.

Shopping links remain administrator-maintained external HTTPS links. The URL validator rejects credentials, IP/localhost and non-standard ports, but does not maintain a retailer-domain allowlist or prove that a merchant display name owns the linked host. `last_checked_at` is an optional timezone-aware, non-future timestamp supplied by the catalog operator and shown in the UI; it records a manual check, not real-time availability or ownership proof. Operators must manually verify the merchant/domain relationship before publication. There is no retailer scraping, Shopee/Lazada API, real-time price synchronization, or checkout.

## Import identity and data classes

Duplicate detection uses trimmed, case-insensitive `brand + name + category + shade` identity and product UUIDs. Dry-run validates the complete input and checks existing database records when a local PostgreSQL connection is configured; it writes nothing. Transactional application is explicit.

Real sourced products, manual estimates, and synthetic fixtures must remain distinguishable by data source and per-feature source. Synthetic fixtures cannot carry real product source URLs, prices, shopping links, verified claims, or published status.

## Recommendation contract for Phase 5.4

The planned experimental dimensions are color compatibility, style compatibility, product-feature compatibility, and tutorial relevance. Lipstick, lip gloss, blush, and eyeshadow can use color only where a color profile exists; finish and texture are product features, while tutorial relevance requires a separately evidenced tutorial-product association. Foundation and concealer do not have a validated exact skin-shade matching claim. Categories without applicable color features must mark color not applicable rather than inventing a match.

The proposed 0.4/0.3/0.2/0.1 score is not implemented in Phase 5.3. Product-feature values and documented claims must not be mixed with experimental proposed rules. The future engine must preserve availability and input quality, explain each applied dimension, and explicitly handle missing inputs.
