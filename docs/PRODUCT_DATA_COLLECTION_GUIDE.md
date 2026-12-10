# Product Data Collection Guide

## Collection target and evidence

Initial preparation target: 10 lipstick products or shades, 5 blush products or shades, and 5 eyeshadow products or shades. This is a target, not a claim that data exists. The PostgreSQL catalog currently has no verified real-product records; keep the actual count in [PHASE_5_3_TEST_REPORT.md](./PHASE_5_3_TEST_REPORT.md) aligned with the database query.

Prefer official manufacturer product and shade pages. Record the canonical source URL and verification date for each fact. Do not copy data from sources whose terms do not allow the intended use. No automatic retailer scraping, Shopee/Lazada API integration, real-time price sync, or checkout is included.

Capture only fields supported by evidence:

- Brand, exact product name, category, manufacturer shade name/code.
- Manufacturer swatch or a source-derived approximate color, with its source classification. Do not describe a screen swatch as the actual worn result.
- Finish, texture, and style tags when supported by a reliable source.
- Reference price, currency, observation date, and source URL only when checked.
- External shopping URL and merchant label only after a person confirms that the public HTTPS host belongs to the named retailer and the link points to the intended product. Record `last_checked_at` only when a human actually checks the link; it is not stock or price synchronization.
- Product and feature verification status with a real, timezone-aware review timestamp.

Leave unavailable fields null, empty, or `unknown`. Do not invent brands, products, shades, prices, source URLs, or creator-use claims to meet the target count.

## Import workflow

Create a UTF-8 JSON file outside Git-tracked folders. Validate it without changing records:

```powershell
Set-Location D:\BeautyMatch\backend
python scripts\import_catalog.py D:\local-data\reviewed-products.json
```

When `DATABASE_URL` is configured in local `backend/.env`, dry-run also checks product UUID and normalized brand/name/category/shade duplicates against PostgreSQL. The command prints only aggregate import counts and errors, not credentials. The importer loads `.env` locally but the file must remain ignored.

Review the validation output and each source record. Only then apply through the existing transaction:

```powershell
python scripts\import_catalog.py D:\local-data\reviewed-products.json --apply
```

The CLI uses `DATABASE_URL` and accepts only the local `beautymatch_dev` PostgreSQL endpoint and `beautymatch_app` role. It does not import into the existing SQLite database. A failed transactional import rolls back; do not treat a successful dry-run as a publication approval.

Synthetic fixtures may be applied for test purposes only when marked `data_source: "synthetic"` and `status: "draft"`. They cannot include real product URLs, prices, shopping links, or verified features and never appear in public product listings. Keep synthetic fixtures out of any real catalog data file.

## Import record shape

The following is intentionally an incomplete template, not an actual product. Replace every placeholder with reviewed data; remove unknown keys and leave unsupported facts absent. For factual `available` values, provide their source and verification record. Use `data_source: "synthetic"` only for explicit synthetic test fixtures, not to disguise an unverified real product.

```json
{
  "products": [
    {
      "id": "REPLACE_WITH_UUID",
      "brand": "REPLACE_WITH_VERIFIED_BRAND",
      "name": "REPLACE_WITH_VERIFIED_PRODUCT_NAME",
      "category": "lipstick",
      "shade": null,
      "locale": "en",
      "tags": [],
      "status": "draft",
      "data_source": "editorial",
      "source_url": "https://REPLACE_WITH_OFFICIAL_SOURCE",
      "feature_profile": {
        "schema_version": "1.0",
        "shade_code": null,
        "representative_color": {
          "source": "unknown",
          "hex": null,
          "rgb": null,
          "lab": null,
          "color_family": "unknown",
          "source_url": null
        },
        "finish_tags": [],
        "texture_tags": [],
        "makeup_style_tags": [],
        "compatibility_attributes": {
          "documented_color_families": [],
          "documented_facial_feature_claims": [],
          "proposed_rules": []
        },
        "feature_availability": {},
        "verification_status": "unverified",
        "last_verified_at": null
      },
      "shopping_links": [],
      "reference_prices": []
    }
  ]
}
```

This template passes only after replacing placeholders with a valid UUID and a real, reviewed public HTTPS source. A published product additionally requires verified profile metadata when a profile is present. For foundation or concealer, do not add an exact-skin-shade guarantee.

## Governance and boundaries

Catalog import is an operator workflow, not an admin API. Keep source records and any review notes local or in an approved data store; never commit secrets, private analysis data, or unauthorized personal data. Product facts, estimates, unknowns, and proposed rules must remain separate. Tutorial Suitability Matching is not implemented: YouTube metadata is not evidence of tutorial suitability or creator facial features.
