# Local Data Collection Workspace

## Purpose and privacy

`D:\BeautyMatch\data_collection` is the local workspace for preparing and
reviewing real public product and YouTube metadata. The `raw`, `pending_review`,
`approved`, `rejected`, and `reports` directories are Git-ignored. Only blank
templates under `templates` are intended for version control. Do not place
selfies, private facial profiles, authorization documents, contact details, API
keys, or database credentials in the repository.

YouTube API metadata remains source-labelled, is never published from this
workspace, and must be refreshed or deleted within 30 calendar days. The
collector never writes to PostgreSQL. It does not download videos or
thumbnails. Video descriptions are intentionally omitted because they can
contain personal contact details; the existing adapter and database also
deliberately discard them. Creator facial traits must not be inferred from
channel or video metadata.

The workbook separates API metadata from manual annotations and independently
sourced product candidates. Search keywords are query provenance, not verified
makeup-style labels. All candidates start as `pending_review`. API search
metadata does not establish tutorial suitability, creator authorization,
product use, or a recommendation relationship.

## Generate the workbook

From the repository root:

```powershell
Set-Location D:\BeautyMatch\backend
python -m scripts.prepare_data_collection --template-only
python -m scripts.prepare_data_collection --collect-youtube
```

The first command creates a blank workbook at
`D:\BeautyMatch\data_collection\templates\BeautyMatch_Data_Collection.xlsx`.
The second performs up to four exact `search.list` requests (ten results each),
deduplicates video IDs, obtains durations in one `videos.list` request, writes
the raw API result to the ignored `raw` directory, and creates the review
workbook under `pending_review`. API calls use `backend/.env`; the key is never
printed. The standard API quota is a separate 100 `search.list` calls/day
bucket and `videos.list` costs one unit. The adapter's local limiter/cache is
process-local (100 searches/day and 15-minute identical-query caching).

Run the expiry command before the 30-day retention limit:

```powershell
Set-Location D:\BeautyMatch\backend
python -m scripts.prepare_data_collection --expire-youtube
```

This clears expired API candidate rows and linked annotations/channel metadata
from the review workbook and removes expired raw API/report JSON files. It does
not delete product candidate workbooks, templates, creator-submitted profiles,
database rows, or unrelated files.

## Review and import limits

1. Review product facts against their brand source URLs. Missing color values,
   prices, source URLs, and shopping links remain blank/unknown. Digital
   swatches do not guarantee an applied result.
2. Verify each retailer URL, product, shade, and size manually. The app checks
   HTTPS syntax but does not prove retailer-domain ownership.
3. Keep tutorial suitability annotations based on the tutorial content and
   evidence timestamps. They are not creator facial measurements and are not
   currently part of the creator profile import schema.
4. Public creator metadata does not grant authorization. For creator-submitted
   matching, `directory_listing`, `tutorial_listing`, and `feature_profile`
   must be on the same active, unexpired, unrevoked authorization record.
   `product_mentions` is separately required for creator-confirmed product use.
   Store authorization evidence privately outside Git and enter only a local
   reference in the workbook. The converter does not import creator or tutorial
   rows.
5. Convert only manually approved cosmetic product rows to the existing catalog
   JSON format. First copy the reviewed workbook to the ignored `approved`
   folder; do not overwrite the original pending-review copy:

```powershell
Set-Location D:\BeautyMatch\backend
Copy-Item D:\BeautyMatch\data_collection\pending_review\BeautyMatch_Data_Collection.xlsx D:\BeautyMatch\data_collection\approved\BeautyMatch_Data_Collection.xlsx
python -m scripts.convert_collection_workbook D:\BeautyMatch\data_collection\approved\BeautyMatch_Data_Collection.xlsx --dry-run
python -m scripts.convert_collection_workbook D:\BeautyMatch\data_collection\approved\BeautyMatch_Data_Collection.xlsx --export-json D:\BeautyMatch\data_collection\approved\reviewed-products.json
python scripts\import_catalog.py D:\BeautyMatch\data_collection\approved\reviewed-products.json
```

Inspect the importer dry-run summary and duplicate/source errors before any
write. The importer dry-run checks the configured PostgreSQL catalog without
changing records. Applying an import requires separate explicit approval:

```powershell
python scripts\import_catalog.py D:\BeautyMatch\data_collection\approved\reviewed-products.json --apply
```

After an approved apply, use Navicat to connect to the local `beautymatch_dev`
database using the existing private connection profile. Inspect `products`
(including `status`, `data_source`, and `feature_profile_json`),
`product_price_observations`, `shopping_links`, and `product_alternatives`;
verify foreign keys and confirm records are still drafts unless separately
published through an approved admin workflow. Never enter database credentials
in the workbook or Git.


## Six-style requirement refinement

The active taxonomy is now `natural`, `clean_girl`, `soft_glam`, `cute`, `cool_tone`, and `baddie`. Historical `neutral` and `party` records remain readable and require manual evidence-supported reclassification. New requests reject them. Optional tags use separate aesthetic, technique and preference namespaces; approved evidence coverage determines whether the tag component is available. Facial scoring and the overall 70/30 weights remain unchanged.

See [MAKEUP_STYLE_TAXONOMY.md](MAKEUP_STYLE_TAXONOMY.md) for the matrix, missing-tag normalization, schema/API changes, data collection workflow and proposal update list. Phase 5.4 product ranking and Tutorial Suitability Matching remain unimplemented. See [STYLE_TAXONOMY_TEST_REPORT.md](STYLE_TAXONOMY_TEST_REPORT.md) for this refinement's actual verification.
