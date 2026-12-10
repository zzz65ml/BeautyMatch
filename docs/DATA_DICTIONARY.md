# Data Dictionary

## Catalog data

| Entity / field | Type | Meaning and constraints |
|---|---|---|
| `products` | Existing catalog table | Product identity and publication fields, keyed by UUID. |
| `products.category` | Stable enum string | Cosmetic category key; see [COSMETIC_FEATURE_DICTIONARY.md](./COSMETIC_FEATURE_DICTIONARY.md). |
| `products.feature_profile_json` | Nullable JSON | Optional versioned cosmetic feature profile, schema `1.0`; migration adds the column without rewriting existing products. |
| `products.data_source` | Enum string | `creator_submitted`, `editorial`, or `synthetic`; synthetic products are draft-only and excluded from public listings. |
| `products.source_url` | Nullable HTTPS URL | Product-level provenance; published product requires a traceable source. |
| `product_price_observations.amount` | Decimal(12,2) | Positive reference price; no real-time synchronization. |
| `product_price_observations.currency` | Three-letter uppercase enum | One of the supported currencies in the feature dictionary. Price filtering compares only observations with the requested currency. |
| `shopping_links.url` | HTTPS URL | External retailer destination, validated for safe public HTTPS syntax; merchant-host relationship requires manual verification. |
| `feature_profile.representative_color` | Structured nullable color | HEX, RGB, CIELAB, family, source, and provenance; unknown is represented without guessed values. |
| `feature_profile.feature_availability` | Per-feature map | Distinguishes available facts, unknown values, not-applicable features, and proposed rules. |

See [COSMETIC_FEATURE_SCHEMA.md](./COSMETIC_FEATURE_SCHEMA.md) for profile structure and compatibility, and [COSMETIC_FEATURE_DICTIONARY.md](./COSMETIC_FEATURE_DICTIONARY.md) for all enums, ranges, source rules, and missing-value handling.

## Existing facial-analysis and matching data

Facial reports use the versioned `FacialFeatureProfile` schema 2.0. Geometry, categories, colors, quality, availability, provenance, and manual corrections retain the stable identifiers in [FEATURE_DICTIONARY.md](./FEATURE_DICTIONARY.md). Raw selfies and raw face landmarks are not persisted as catalog product features.

The Phase 3 creator matching prototype continues to use its existing 70/30 formula and synthetic candidate dataset by default. Phase 5.3 does not change that algorithm and does not implement a product recommendation score.

## Data classes

- **Verified/source-derived real catalog data:** carries a traceable source and editorial verification workflow.
- **Manual estimate:** explicitly identified and not represented as a manufacturer fact.
- **Synthetic fixture:** marked `synthetic`, remains unpublished and cannot have real commercial provenance or price.
- **Unknown/unavailable:** null, empty, or explicit `unknown`; never silently imputed.
- **Proposed recommendation rule:** marked `proposed_rule` and experimental; not product evidence.
