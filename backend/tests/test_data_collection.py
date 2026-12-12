from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from openpyxl import load_workbook

from app.catalog.youtube import YouTubeVideo
from scripts import convert_collection_workbook, prepare_data_collection


def _video(
    video_id: str,
    title: str,
    channel_id: str,
    fetched_at: datetime,
) -> YouTubeVideo:
    return YouTubeVideo(
        video_id=video_id,
        title=title,
        description=None,
        channel_id=channel_id,
        channel_title=f"Channel {channel_id}",
        thumbnail_url=f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
        published_at=fetched_at,
        metadata_fetched_at=fetched_at,
    )


def _row(sheet, headers: list[str], values: dict[str, object]) -> None:
    sheet.append([values.get(header) for header in headers])


def test_collect_youtube_candidates_deduplicates_and_keeps_review_pending(
    monkeypatch,
) -> None:
    fetched_at = datetime(2026, 12, 10, tzinfo=timezone.utc)
    results_by_query = {
        "Natural everyday makeup tutorial": [
            _video("video000001", "Everyday steps", "channel_a", fetched_at),
            _video("video000002", "Base routine", "channel_b", fetched_at),
        ],
        "Clean girl makeup tutorial": [
            _video("video000001", "Duplicate title", "channel_a", fetched_at),
            _video("video000003", "Soft eye look", "channel_b", fetched_at),
        ],
        "Easy soft glam makeup tutorial": [],
        "Everyday cool tone makeup tutorial": [],
        "Everyday baddie makeup tutorial": [],
        "Cute pink makeup tutorial": [
            _video("video000003", "Duplicate title", "channel_b", fetched_at),
        ],
    }
    search_queries: list[str] = []
    duration_requests: list[list[str]] = []

    class FakeYouTubeDataAPI:
        def search_videos(self, query: str, max_results: int = 10):
            assert max_results == 2
            search_queries.append(query)
            return results_by_query[query]

        def fetch_video_durations(self, video_ids: list[str]):
            duration_requests.append(video_ids)
            return {"video000001": "PT5M", "video000003": "PT8M30S"}

        def close(self) -> None:
            return None

    monkeypatch.setattr(
        prepare_data_collection,
        "YouTubeDataAPI",
        FakeYouTubeDataAPI,
    )

    videos, report = prepare_data_collection.collect_youtube_candidates()

    assert search_queries == [query for _, query in prepare_data_collection.STYLE_QUERIES]
    assert report["search_result_count_before_deduplication"] == 5
    assert report["unique_video_count"] == 3
    assert report["unique_channel_count"] == 2
    assert duration_requests == [["video000001", "video000002", "video000003"]]
    assert videos[0]["duration"] == "PT5M"
    assert videos[1]["duration"] is None
    assert videos[0]["search_keywords"] == [
        "Natural everyday makeup tutorial",
        "Clean girl makeup tutorial",
    ]
    assert all(video["review_status"] == "pending_review" for video in videos)
    assert all(video["description"] is None for video in videos)


def test_workbook_contains_bilingual_review_sheets_and_controlled_values(
    tmp_path: Path,
) -> None:
    fetched_at = datetime(2026, 12, 10, tzinfo=timezone.utc)
    video = {
        "video_id": "video000001",
        "title": "Everyday steps",
        "channel_id": "channel_a",
        "channel_name": "Channel A",
        "channel_url": "https://www.youtube.com/channel/channel_a",
        "description": None,
        "thumbnail_url": "https://i.ytimg.com/vi/video000001/hqdefault.jpg",
        "original_video_url": "https://www.youtube.com/watch?v=video000001",
        "published_at": fetched_at.isoformat(),
        "duration": "PT5M",
        "search_keywords": ["Natural everyday makeup tutorial"],
        "metadata_retrieval_date": fetched_at.isoformat(),
        "retention_deadline": (fetched_at + timedelta(days=30)).isoformat(),
        "data_source": "YouTube Data API v3",
        "review_status": "pending_review",
    }
    path = tmp_path / "BeautyMatch_Data_Collection.xlsx"

    prepare_data_collection.build_workbook(path, videos=[video])

    workbook = load_workbook(path, data_only=True)
    assert workbook.sheetnames == [
        "Instructions",
        "Collection_Progress",
        *prepare_data_collection.SHEETS,
        "Feature_Dictionary",
    ]
    assert workbook["Instructions"]["C2"].value
    tutorials = workbook["Tutorials"]
    assert tutorials["A2"].value == "video000001"
    assert tutorials["F2"].value is None
    assert tutorials["U2"].value == "pending_review"
    assert tutorials.freeze_panes == "A2"
    assert tutorials.auto_filter.ref is not None
    style_dropdowns = [
        validation.formula1
        for validation in tutorials.data_validations.dataValidation
    ]
    assert any("natural,clean_girl,soft_glam,cute,cool_tone,baddie,neutral,party" in value for value in style_dropdowns)
    assert len(workbook.sheetnames) == 11
    workbook.close()


def test_csv_templates_match_workbook_column_contracts() -> None:
    template_root = (
        prepare_data_collection.COLLECTION_ROOT / "templates"
    )
    template_sheets = {
        "COSMETIC_PRODUCT_TEMPLATE.csv": "Cosmetic_Products",
        "CREATOR_AUTHORIZATION_TEMPLATE.csv": "Creator_Authorizations",
        "SHOPPING_LINK_TEMPLATE.csv": "Shopping_Links",
        "TUTORIAL_ANNOTATION_TEMPLATE.csv": "Tutorial_Annotations",
        "TUTORIAL_PRODUCT_EVIDENCE_TEMPLATE.csv": "Tutorial_Products",
        "PRODUCT_ALTERNATIVES_TEMPLATE.csv": "Product_Alternatives",
    }

    for template_name, sheet_name in template_sheets.items():
        with (template_root / template_name).open(
            encoding="utf-8-sig",
            newline="",
        ) as stream:
            rows = list(csv.reader(stream))
        assert rows[0] == prepare_data_collection.SHEETS[sheet_name]
        assert all(len(row) == len(rows[0]) for row in rows[1:])


def test_converter_excludes_pending_products_and_rejects_bad_color(tmp_path: Path) -> None:
    path = tmp_path / "review.xlsx"
    product = {
        "Brand": "Review Example",
        "Product name": "Unreviewed Lip Color",
        "Category": "lipstick",
        "Shade name": "Unverified shade",
        "Locale": "en",
        "Source URL": "https://example.com/product",
        "Feature evidence URL": "https://example.com/product",
        "Review status": "pending_review",
        "Color source": "unknown",
        "Color family": "unknown",
    }
    prepare_data_collection.build_workbook(path, products=[product])

    result = convert_collection_workbook.convert_workbook(path)

    assert result.errors == ()
    assert result.payload is None
    assert result.approved_products == 0
    assert result.pending_products == 1

    workbook = load_workbook(path)
    sheet = workbook["Cosmetic_Products"]
    headers = [cell.value for cell in sheet[1]]
    _row(
        sheet,
        headers,
        {
            **product,
            "Product name": "Invalid color record",
            "Color source": "manufacturer_provided",
            "Representative HEX": "not-a-hex",
            "Feature evidence URL": "https://example.com/color",
        },
    )
    workbook.save(path)
    workbook.close()

    invalid_result = convert_collection_workbook.convert_workbook(path)
    assert invalid_result.payload is None
    assert any("invalid or inconsistent color data" in error for error in invalid_result.errors)


def test_converter_rejects_orphan_shopping_link(tmp_path: Path) -> None:
    path = tmp_path / "review.xlsx"
    verified_at = datetime.now(timezone.utc).isoformat()
    product_id = str(uuid4())
    product = {
        "Product ID (required for import)": product_id,
        "Brand": "Reviewed Example",
        "Product name": "Reviewed Lip Color",
        "Category": "lipstick",
        "Shade name": "Rose",
        "Locale": "en",
        "Source URL": "https://example.com/product",
        "Product verification at (ISO 8601 with timezone)": verified_at,
        "Review status": "approved",
        "Color source": "unknown",
        "Color family": "unknown",
    }
    prepare_data_collection.build_workbook(path, products=[product])

    workbook = load_workbook(path)
    sheet = workbook["Shopping_Links"]
    headers = [cell.value for cell in sheet[1]]
    _row(
        sheet,
        headers,
        {
            "Product ID": str(uuid4()),
            "Retailer name": "Example retailer",
            "Product URL": "https://shop.example.com/product",
            "Region": "TH",
            "Review status": "approved",
        },
    )
    workbook.save(path)
    workbook.close()

    result = convert_collection_workbook.convert_workbook(path)

    assert result.payload is None
    assert any("must reference an approved product" in error for error in result.errors)


def test_converter_validates_optional_product_tag_evidence(tmp_path: Path) -> None:
    path = tmp_path / "optional-tags.xlsx"
    product = {
        "Product ID (required for import)": str(uuid4()),
        "Brand": "Test fixture", "Product name": "Test tint", "Category": "lip_tint",
        "Product verification at (ISO 8601 with timezone)": datetime.now(timezone.utc).isoformat(),
        "Locale": "en", "Source URL": "https://example.com/product",
        "Review status": "approved", "Color source": "unknown", "Color family": "unknown",
        "Optional product attribute tags": "technique:glossy_lips",
        "Optional tag evidence source": "https://example.com/product",
        "Optional tag review status": "approved",
    }
    prepare_data_collection.build_workbook(path, products=[product])
    result = convert_collection_workbook.convert_workbook(path)
    assert not result.errors
    assert result.payload["products"][0]["feature_profile"]["optional_tag_evidence"][0]["tag"] == "technique:glossy_lips"
    product["Optional product attribute tags"] = "invented:tag"
    prepare_data_collection.build_workbook(path, products=[product])
    assert convert_collection_workbook.convert_workbook(path).errors


def test_expiry_clears_api_metadata_and_linked_annotations(tmp_path: Path) -> None:
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    fetched_at = now - timedelta(days=31)
    video = {
        "video_id": "video000001",
        "title": "Expired candidate",
        "channel_id": "channel_a",
        "channel_name": "Channel A",
        "channel_url": "https://www.youtube.com/channel/channel_a",
        "description": None,
        "thumbnail_url": None,
        "original_video_url": "https://www.youtube.com/watch?v=video000001",
        "published_at": fetched_at.isoformat(),
        "duration": None,
        "search_keywords": ["Natural everyday makeup tutorial"],
        "metadata_retrieval_date": fetched_at.isoformat(),
        "retention_deadline": (fetched_at + timedelta(days=30)).isoformat(),
        "data_source": "YouTube Data API v3",
        "review_status": "pending_review",
    }
    path = tmp_path / "review.xlsx"
    prepare_data_collection.build_workbook(path, videos=[video])

    workbook = load_workbook(path)
    annotation = workbook["Tutorial_Annotations"]
    annotation_headers = [cell.value for cell in annotation[1]]
    _row(
        annotation,
        annotation_headers,
        {
            "Video ID (manual reference)": "video000001",
            "Review status": "approved",
            "Evidence notes": "Reviewed timestamped tutorial content.",
        },
    )
    tutorial_products = workbook["Tutorial_Products"]
    _row(
        tutorial_products,
        [cell.value for cell in tutorial_products[1]],
        {
            "Tutorial ID": "video000001",
            "Video URL": "https://www.youtube.com/watch?v=video000001",
            "Verification status": "unverified",
        },
    )
    workbook.save(path)
    workbook.close()

    assert prepare_data_collection._clear_expired_youtube_rows(path, now) == 1

    expired_workbook = load_workbook(path, data_only=True)
    assert expired_workbook["Tutorials"]["A2"].value is None
    assert expired_workbook["Tutorial_Annotations"]["A2"].value is None
    assert expired_workbook["Tutorial_Products"]["A2"].value is None
    creator_sheet = expired_workbook["Creators"]
    assert all(
        creator_sheet.cell(row=2, column=column).value is None
        for column in range(1, creator_sheet.max_column + 1)
    )
    expired_workbook.close()


def test_expiry_preserves_and_refreshes_channel_with_live_video(tmp_path: Path) -> None:
    now = datetime.now(timezone.utc)
    expired_at = now - timedelta(days=31)
    expired_video = {
        "video_id": "video000001",
        "title": "Expired candidate",
        "channel_id": "channel_a",
        "channel_name": "Old channel title",
        "channel_url": "https://www.youtube.com/channel/channel_a",
        "description": None,
        "thumbnail_url": None,
        "original_video_url": "https://www.youtube.com/watch?v=video000001",
        "published_at": expired_at.isoformat(),
        "duration": None,
        "search_keywords": ["Natural everyday makeup tutorial"],
        "metadata_retrieval_date": expired_at.isoformat(),
        "retention_deadline": (expired_at + timedelta(days=30)).isoformat(),
        "data_source": "YouTube Data API v3",
        "review_status": "pending_review",
    }
    active_video = {
        **expired_video,
        "video_id": "video000002",
        "title": "Current candidate",
        "channel_name": "Current channel title",
        "original_video_url": "https://www.youtube.com/watch?v=video000002",
        "metadata_retrieval_date": now.isoformat(),
        "retention_deadline": (now + timedelta(days=30)).isoformat(),
    }
    path = tmp_path / "review.xlsx"
    prepare_data_collection.build_workbook(
        path,
        videos=[expired_video, active_video],
    )

    assert prepare_data_collection._clear_expired_youtube_rows(path, now) == 1

    workbook = load_workbook(path, data_only=True)
    assert workbook["Tutorials"]["A2"].value is None
    assert workbook["Tutorials"]["A3"].value == "video000002"
    assert workbook["Creators"]["B2"].value == "Current channel title"
    assert workbook["Creators"]["J2"].value == now.isoformat()
    workbook.close()
