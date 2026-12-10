from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import cv2
import httpx
import numpy as np
import pytest
from pydantic import ValidationError
from sqlalchemy import delete, func, select

from app.catalog.cosmetic_features import (
    CosmeticColorFeature,
    CosmeticProductFeatureProfile,
    srgb_to_cielab,
)
from app.catalog.importing import (
    CatalogImportError,
    import_catalog_payload,
    validate_catalog_import,
)
from app.catalog.models import Product
from app.catalog.schemas import CatalogImportPayload, ProductImport, ShoppingLinkImport
from app.main import create_app
from app.storage import dispose_session_factory


SOURCE_URL = "https://brand.example.com/products/shade"


def _feature_profile() -> dict[str, object]:
    now = datetime.now(timezone.utc).isoformat()
    sourced = {
        "status": "available",
        "source": "official_source",
        "source_url": SOURCE_URL,
        "verified_at": now,
    }
    return {
        "schema_version": "1.0",
        "shade_code": "R-01",
        "representative_color": {
            "source": "manufacturer_provided",
            "hex": "c08040",
            "color_family": "rose",
            "source_url": SOURCE_URL,
        },
        "finish_tags": ["satin", "matte"],
        "texture_tags": ["cream"],
        "makeup_style_tags": ["natural", "neutral"],
        "compatibility_attributes": {
            "documented_color_families": ["rose"],
            "documented_facial_feature_claims": [],
            "proposed_rules": [
                {
                    "rule_id": "warm-color.experimental-v1",
                    "feature_ids": ["colors.skin"],
                    "description": "Experimental color-family compatibility proposal.",
                    "status": "experimental",
                }
            ],
        },
        "feature_availability": {
            "shade_name": sourced,
            "shade_code": sourced,
            "representative_color": {
                **sourced,
                "source": "manufacturer_provided",
            },
            "finish_tags": sourced,
            "texture_tags": sourced,
            "makeup_style_tags": sourced,
            "compatibility.documented_color_families": sourced,
            "compatibility.proposed_rules": {
                "status": "proposed_rule",
                "source": "proposed_rule",
            },
        },
        "verification_status": "source_verified",
        "last_verified_at": now,
    }


def _product_payload(
    *,
    product_id: str | None = None,
    name: str = "Fixture Product",
    category: str = "lipstick",
    shade: str | None = "Rose",
    data_source: str = "editorial",
    status: str = "draft",
    feature_profile: dict[str, object] | None = None,
) -> dict[str, object]:
    return {
        "id": product_id or str(uuid4()),
        "brand": "Reviewed Fixture",
        "name": name,
        "category": category,
        "shade": shade,
        "locale": "en",
        "tags": [],
        "status": status,
        "data_source": data_source,
        "source_url": SOURCE_URL if status == "published" else None,
        "feature_profile": feature_profile,
    }


def test_color_normalization_uses_compatible_opencv_srgb_to_lab_conversion() -> None:
    color = CosmeticColorFeature(
        source="manual_estimate",
        hex="c08040",
    )
    expected_lab = cv2.cvtColor(
        np.asarray([[[192, 128, 64]]], dtype=np.float32) / 255.0,
        cv2.COLOR_RGB2LAB,
    )[0, 0]

    assert color.hex == "#C08040"
    assert color.rgb == (192, 128, 64)
    assert color.lab == pytest.approx(tuple(round(float(value), 2) for value in expected_lab))
    assert color.lab == srgb_to_cielab((192, 128, 64))


def test_color_accepts_rgb_or_lab_only_and_preserves_unknown_values() -> None:
    rgb_color = CosmeticColorFeature(source="manual_estimate", rgb=[255, 0, 128])
    lab_color = CosmeticColorFeature(
        source="source_derived_approximate",
        lab=[50, 20, -10],
        source_url=SOURCE_URL,
    )
    unknown = CosmeticColorFeature()

    assert rgb_color.hex == "#FF0080"
    assert rgb_color.lab is not None
    assert lab_color.rgb is None and lab_color.hex is None
    assert lab_color.lab == (50, 20, -10)
    assert unknown.hex is None
    assert unknown.rgb is None
    assert unknown.lab is None
    assert unknown.color_family == "unknown"


@pytest.mark.parametrize(
    "values",
    [
        {"source": "manual_estimate", "hex": "#12FG89"},
        {"source": "manual_estimate", "rgb": [256, 0, 0]},
        {"source": "manual_estimate", "hex": "#C08040", "rgb": [1, 2, 3]},
        {"source": "manual_estimate", "lab": [101, 0, 0]},
        {"source": "source_derived_approximate", "hex": "#C08040"},
    ],
)
def test_color_rejects_invalid_values_and_missing_source_provenance(
    values: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        CosmeticColorFeature.model_validate(values)


def test_product_feature_profile_validates_tags_sources_and_proposed_rules() -> None:
    profile = CosmeticProductFeatureProfile.model_validate(_feature_profile())
    assert profile.schema_version == "1.0"
    assert profile.shade_code == "R-01"
    assert profile.finish_tags == ["satin", "matte"]
    assert profile.texture_tags == ["cream"]
    assert profile.makeup_style_tags == ["natural", "neutral"]
    assert profile.feature_availability["shade_name"].status == "available"
    assert profile.feature_availability["compatibility.proposed_rules"].status == (
        "proposed_rule"
    )

    for field, value in (
        ("finish_tags", ["sparkle"]),
        ("texture_tags", ["mousse"]),
        ("makeup_style_tags", ["glam"]),
    ):
        invalid = _feature_profile()
        invalid[field] = value
        with pytest.raises(ValidationError):
            CosmeticProductFeatureProfile.model_validate(invalid)


def test_product_feature_availability_rejects_null_mapping_cleanly() -> None:
    with pytest.raises(ValidationError):
        CosmeticProductFeatureProfile.model_validate(
            {"feature_availability": None}
        )


def test_shopping_link_verification_timestamp_requires_aware_past_time() -> None:
    base = {
        "id": str(uuid4()),
        "merchant": "Example Shop",
        "url": "https://shop.example.com/product",
        "region": "US",
    }
    checked = datetime.now(timezone.utc).isoformat()
    link = ShoppingLinkImport.model_validate(
        {**base, "last_checked_at": checked}
    )
    assert link.last_checked_at is not None
    assert link.last_checked_at.tzinfo is not None

    for invalid_timestamp in (
        datetime.now().replace(microsecond=0).isoformat(),
        (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
    ):
        with pytest.raises(ValidationError):
            ShoppingLinkImport.model_validate(
                {**base, "last_checked_at": invalid_timestamp}
            )


@pytest.mark.parametrize(
    "category",
    [
        "lipstick",
        "lip_gloss",
        "blush",
        "eyeshadow",
        "foundation",
        "concealer",
        "eyeliner",
        "mascara",
        "contour",
        "highlighter",
        "eyebrow",
        "setting_powder",
        "other",
    ],
)
def test_supported_product_categories_allow_missing_color_features(category: str) -> None:
    product = ProductImport.model_validate(
        _product_payload(category=category, shade=None)
    )
    assert product.category == category


def test_published_features_need_verification_and_synthetic_products_stay_unpublished() -> None:
    profile = _feature_profile()
    profile["verification_status"] = "unverified"
    profile["last_verified_at"] = None
    with pytest.raises(ValidationError, match="verified source and timestamp"):
        ProductImport.model_validate(
            _product_payload(
                status="published",
                shade=None,
                feature_profile=profile,
            )
        )

    with pytest.raises(ValidationError, match="cannot be published"):
        ProductImport.model_validate(
            _product_payload(
                data_source="synthetic",
                status="published",
                shade=None,
            )
        )

    synthetic_profile = {
        "schema_version": "1.0",
        "representative_color": {
            "source": "synthetic",
            "hex": "#C06080",
            "color_family": "rose",
            "source_url": SOURCE_URL,
        },
        "feature_availability": {
            "representative_color": {
                "status": "available",
                "source": "synthetic",
                "source_url": SOURCE_URL,
            }
        },
    }
    with pytest.raises(ValidationError, match="Synthetic product features"):
        ProductImport.model_validate(
            _product_payload(
                data_source="synthetic",
                shade=None,
                feature_profile=synthetic_profile,
            )
        )


def test_catalog_dry_run_checks_database_duplicates_without_writing() -> None:
    app = create_app(database_url="sqlite:///:memory:")
    factory = app.state.session_factory
    first = CatalogImportPayload.model_validate(
        {"products": [_product_payload(shade=None)]}
    )
    duplicate = CatalogImportPayload.model_validate(
        {
            "products": [
                _product_payload(
                    product_id=str(uuid4()),
                    name="  FIXTURE PRODUCT  ",
                    shade=None,
                )
            ]
        }
    )
    try:
        with factory.begin() as session:
            import_catalog_payload(session, first)

        with factory() as session:
            with pytest.raises(CatalogImportError, match="duplicates an existing"):
                validate_catalog_import(session, duplicate)
            count = session.scalar(select(func.count()).select_from(Product))
        assert count == 1
    finally:
        dispose_session_factory(factory)


@pytest.mark.anyio
async def test_synthetic_product_fixture_is_stored_as_draft_and_not_listed() -> None:
    app = create_app(database_url="sqlite:///:memory:")
    factory = app.state.session_factory
    profile = {
        "schema_version": "1.0",
        "representative_color": {
            "source": "synthetic",
            "hex": "#C08040",
            "color_family": "rose",
        },
        "feature_availability": {
            "representative_color": {
                "status": "available",
                "source": "synthetic",
            }
        },
    }
    payload = CatalogImportPayload.model_validate(
        {
            "products": [
                _product_payload(
                    name="Synthetic lipstick fixture; not a real product",
                    shade=None,
                    data_source="synthetic",
                    feature_profile=profile,
                )
            ]
        }
    )
    try:
        with factory.begin() as session:
            counts = import_catalog_payload(session, payload)
        assert counts["synthetic_products"] == 1
        assert counts["product_feature_profiles"] == 1

        transport = httpx.ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/catalog/products")
        assert response.status_code == 200
        assert response.json()["total"] == 0
    finally:
        dispose_session_factory(factory)


@pytest.mark.postgresql
@pytest.mark.anyio
async def test_postgresql_persists_cosmetic_feature_profile_and_rejects_duplicate_import() -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set TEST_DATABASE_URL to a migrated local PostgreSQL database.")
    if not database_url.startswith("postgresql+psycopg://"):
        pytest.fail("TEST_DATABASE_URL must use the postgresql+psycopg driver.")

    app = create_app(database_url=database_url)
    factory = app.state.session_factory
    product_payload = _product_payload(
        product_id=str(uuid4()),
        status="published",
        feature_profile=_feature_profile(),
    )
    payload = CatalogImportPayload.model_validate({"products": [product_payload]})
    product_id = str(payload.products[0].id)
    duplicate = CatalogImportPayload.model_validate(
        {
            "products": [
                _product_payload(
                    product_id=str(uuid4()),
                    status="published",
                    feature_profile=_feature_profile(),
                )
            ]
        }
    )
    try:
        with factory.begin() as session:
            import_catalog_payload(session, payload)

        with factory() as session:
            row = session.scalar(
                select(Product).where(Product.id == product_id)
            )
            assert row is not None
            assert row.feature_profile_json is not None
            assert row.feature_profile_json["schema_version"] == "1.0"
            with pytest.raises(CatalogImportError, match="duplicates an existing"):
                validate_catalog_import(session, duplicate)

        transport = httpx.ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/catalog/products")
        assert response.status_code == 200
        item = next(record for record in response.json()["items"] if record["id"] == product_id)
        assert item["feature_profile"]["schema_version"] == "1.0"
        assert item["feature_profile"]["representative_color"]["hex"] == "#C08040"
    finally:
        with factory.begin() as session:
            session.execute(delete(Product).where(Product.id == product_id))
        dispose_session_factory(factory)
