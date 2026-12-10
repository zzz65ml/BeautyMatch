# Real Data Collection Guide

## YouTube discovery

Use the backend CLI to request a small, style-specific set of public search
results. The CLI loads `backend/.env`; the API key is never returned in output
or sent to the frontend.

```powershell
Set-Location D:\BeautyMatch\backend
alembic upgrade head
python -m scripts.discover_youtube discover --style natural --max-results 5
python -m scripts.discover_youtube discover --style natural --max-results 5 --persist
python -m scripts.discover_youtube list --status pending
python -m scripts.discover_youtube review VIDEO_ID --status approved --note "Reviewed the public video."
```

Discovery is read-only unless `--persist` is supplied. The local review queue
stores only the API-returned video ID, title, channel identity, thumbnail URL,
publication time and separate internal review workflow fields. It deliberately
does not retain video descriptions, which may contain contact details. It does
not assign tutorial-suitability tags, infer creator facial measurements,
download video or thumbnail files, or publish candidates.
Repeated video IDs refresh the metadata rather than creating duplicate
candidates. Results missing a video ID, title, or channel identity are rejected;
missing thumbnail or publication time is surfaced as a warning.

Approval means that a reviewer has inspected the returned metadata; it is not
creator authorization, product-use evidence, or a verified suitability
annotation. The current YouTube API policy guide prohibits combining API data
with other data and inferring a video's content category/type. Therefore API
discovery candidates must remain separate from any non-API tutorial matching
records unless a policy review establishes a compliant design. Do not place
editorial labels, creator features, product data, or BeautyMatch scores
alongside or into a recommendation based on these API results until that
review establishes a compliant design. Public availability is not consent to
process a creator's facial features. Do not derive a creator profile from a
video without explicit feature-processing authorization.

Display YouTube search result data without modifying it and link to the
original YouTube video. Do not download or re-host video or thumbnails.

## API quota and retention

The current YouTube quota documentation describes `search.list` as one quota
unit per request with a separate daily limit of 100 requests, resetting at
midnight Pacific Time. The adapter enforces a local maximum of 100 requests per
Pacific calendar day per running process and caches identical searches for 15
minutes. The in-memory limiter resets on process restart and is not shared
between workers; production use requires a shared quota ledger.

The discovery queue is intended for short-lived review. YouTube public API
metadata must be refreshed or deleted within 30 calendar days. Run the expiry
command daily (for example, using Windows Task Scheduler) and after restoring a
local database:

```powershell
Set-Location D:\BeautyMatch\backend
python -m scripts.discover_youtube expire
```

The CLI list command hides expired candidates, and the expiry command deletes
them from PostgreSQL. Local development does not install a Windows scheduled
task automatically; the operator must schedule this command for any environment
that persistently stores discovery results.

Official references:

- [YouTube API quota costs](https://developers.google.com/youtube/data/determine_quota_cost)
- [YouTube Search: list](https://developers.google.com/youtube/data/reference/rest/v3/search/list)
- [YouTube API developer policies](https://developers.google.com/youtube/terms/developer-policies)
- [YouTube API developer policy guide](https://developers.google.com/youtube/terms/developer-policies-guide)

## Independent creator and product data

Use the existing catalog import validator for records that have independently
verified sources and authorization evidence:

```powershell
Set-Location D:\BeautyMatch\backend
python -m scripts.import_catalog path\to\reviewed-catalog.json
python -m scripts.import_catalog path\to\reviewed-catalog.json --apply
```

Review the validation output before applying an import. Keep real creator
feature profiles empty unless the required authorization is recorded. Do not
invent product attributes, prices, shopping links, creator statements, or
verified creator-used relationships to fill the catalog.

Creator-submitted profiles may be imported only with `data_source` set to
`creator_submitted`, a complete FacialFeatureProfile schema 2.0 object, and an
authorization grant containing the `feature_profile` scope. A creator and
tutorial are eligible for matching only when their records are published and
creator-submitted, the tutorial has creator-submitted style tags, and one
currently active, unexpired grant contains all of `directory_listing`,
`tutorial_listing`, and `feature_profile`. Revoked or expired grants exclude
the records from subsequent matches.

The profile is stored in the private `creators.feature_profile_json` column and
is not included in public creator/catalog responses. The matching API keeps
`candidate_mode` defaulted to `synthetic`; creator-submitted matching must be
explicitly requested. YouTube discovery candidates remain in their separate
review table and are never queried, joined, or scored by either matching mode.
Do not use the test fixtures or synthetic dataset as real creator data.

## Cosmetic product features (Phase 5.3)

The initial catalog preparation target is 10 lipstick products or shades, 5
blush products or shades, and 5 eyeshadow products or shades. These are targets
only; check actual PostgreSQL counts in
[`PHASE_5_3_TEST_REPORT.md`](./PHASE_5_3_TEST_REPORT.md). Do not fabricate
product records or source information to fill a target.

Use the existing importer with a reviewed JSON file. Its first pass validates
the feature schema and checks database duplicates without writing. Review all
sources and then explicitly apply in a separate command:

```powershell
Set-Location D:\BeautyMatch\backend
python scripts\import_catalog.py D:\local-data\reviewed-products.json
python scripts\import_catalog.py D:\local-data\reviewed-products.json --apply
```

See [`COSMETIC_FEATURE_SCHEMA.md`](./COSMETIC_FEATURE_SCHEMA.md),
[`COSMETIC_FEATURE_DICTIONARY.md`](./COSMETIC_FEATURE_DICTIONARY.md), and
[`PRODUCT_DATA_COLLECTION_GUIDE.md`](./PRODUCT_DATA_COLLECTION_GUIDE.md) for
field ranges, provenance, source verification, prices, external links, and
synthetic fixture restrictions. Product colors are digital estimates/swatches,
not guaranteed on-skin results. Foundation and concealer do not promise exact
skin-shade matches. Synthetic products must be marked `synthetic`, remain
draft-only, and have no real prices or shopping URLs.

The catalog validates public HTTPS URL syntax but does not maintain a verified
retailer-domain allowlist. Before publication, an operator must confirm that
the named merchant and linked host correspond and that the link leads to the
intended product. No Shopee/Lazada API, automatic scraping, price
synchronization, or checkout is used.

Tutorial Suitability Matching is also still unimplemented. Do not treat
YouTube API metadata as suitability evidence or creator facial features.
