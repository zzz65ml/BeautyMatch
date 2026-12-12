from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from openpyxl import load_workbook
from pydantic import ValidationError

from app.catalog.cosmetic_features import (
    CosmeticColorFeature,
)
from app.catalog.schemas import (
    CatalogImportPayload,
    ProductAlternativeImport,
    ProductImport,
    ReferencePriceImport,
    ShoppingLinkImport,
    SupportedCurrency,
)
from app.catalog.urls import validate_public_https_url


PRODUCT_SHEET = "Cosmetic_Products"
CURRENCY_VALUES = set(SupportedCurrency.__args__)
PRODUCT_CATEGORIES = {
    "lipstick",
    "lip_tint",
    "lip_liner",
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
}
REVIEW_STATUSES = {"pending_review", "approved", "rejected"}
COLOR_SOURCES = {
    "manufacturer_provided",
    "source_derived_approximate",
    "manual_estimate",
    "synthetic",
    "unknown",
}
FINISH_VALUES = {"matte", "satin", "glossy", "shimmer", "metallic", "natural", "dewy"}
TEXTURE_VALUES = {"cream", "liquid", "powder", "gel", "stick", "balm"}
STYLE_VALUES = {"natural", "clean_girl", "soft_glam", "cute", "cool_tone", "baddie", "neutral", "party"}
COLOR_FAMILIES = {
    "red",
    "pink",
    "coral",
    "peach",
    "orange",
    "brown",
    "nude",
    "mauve",
    "purple",
    "berry",
    "rose",
    "bronze",
    "gold",
    "champagne",
    "neutral",
    "unknown",
}


@dataclass(frozen=True)
class ConversionResult:
    payload: dict[str, Any] | None
    approved_products: int
    pending_products: int
    rejected_products: int
    errors: tuple[str, ...]


def _read_rows(path: Path, sheet_name: str) -> list[tuple[int, dict[str, Any]]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    if sheet_name not in workbook.sheetnames:
        raise ValueError(f"Workbook is missing the {sheet_name} worksheet.")
    sheet = workbook[sheet_name]
    headers = [str(cell.value or "").strip() for cell in sheet[1]]
    rows: list[tuple[int, dict[str, Any]]] = []
    for row_number, values in enumerate(
        sheet.iter_rows(min_row=2, values_only=True),
        start=2,
    ):
        record = {
            headers[index]: value
            for index, value in enumerate(values)
            if index < len(headers) and headers[index]
        }
        if any(value not in (None, "") for value in record.values()):
            rows.append((row_number, record))
    workbook.close()
    return rows


def _text(row: dict[str, Any], key: str) -> str | None:
    value = row.get(key)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _tags(value: str | None, allowed: set[str], field: str, row_number: int, errors: list[str]) -> list[str]:
    if not value:
        return []
    values = [tag.strip().lower() for tag in re.split(r"[;,]", value) if tag.strip()]
    if len(values) != len(set(values)):
        errors.append(f"{PRODUCT_SHEET} row {row_number}: duplicate {field} values.")
    invalid = sorted(set(values) - allowed)
    if invalid:
        errors.append(
            f"{PRODUCT_SHEET} row {row_number}: unsupported {field} values: "
            f"{', '.join(invalid)}."
        )
    return values


def _parse_triple(
    value: str | None,
    field: str,
    row_number: int,
    errors: list[str],
    converter: Any,
) -> tuple[Any, Any, Any] | None:
    if not value:
        return None
    try:
        parts = [converter(part.strip()) for part in re.split(r"[,;]", value)]
        if len(parts) != 3:
            raise ValueError
        return (parts[0], parts[1], parts[2])
    except (TypeError, ValueError, InvalidOperation):
        errors.append(f"{PRODUCT_SHEET} row {row_number}: {field} must have three values.")
        return None


def _parse_timestamp(
    value: str | None,
    field: str,
    row_number: int,
    errors: list[str],
) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        errors.append(
            f"{PRODUCT_SHEET} row {row_number}: {field} must be ISO 8601 with a timezone."
        )
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        errors.append(
            f"{PRODUCT_SHEET} row {row_number}: {field} must include a timezone."
        )
        return None
    return parsed


def _validate_candidate_row(
    row: dict[str, Any],
    row_number: int,
    errors: list[str],
) -> tuple[str | None, str | None]:
    status = _text(row, "Review status")
    category = _text(row, "Category")
    if status not in REVIEW_STATUSES:
        errors.append(
            f"{PRODUCT_SHEET} row {row_number}: review status must be "
            f"one of {', '.join(sorted(REVIEW_STATUSES))}."
        )
    if category and category not in PRODUCT_CATEGORIES:
        errors.append(f"{PRODUCT_SHEET} row {row_number}: unsupported product category.")

    color_source = _text(row, "Color source") or "unknown"
    if color_source not in COLOR_SOURCES:
        errors.append(f"{PRODUCT_SHEET} row {row_number}: unsupported color source.")
    if (_text(row, "Color family") or "unknown") not in COLOR_FAMILIES:
        errors.append(f"{PRODUCT_SHEET} row {row_number}: unsupported color family.")
    rgb = _parse_triple(
        _text(row, "RGB (R,G,B)"),
        "RGB",
        row_number,
        errors,
        int,
    )
    lab = _parse_triple(
        _text(row, "CIELAB (L*,a*,b*)"),
        "CIELAB",
        row_number,
        errors,
        float,
    )
    color_data = {
        "source": color_source,
        "hex": _text(row, "Representative HEX"),
        "rgb": rgb,
        "lab": lab,
        "color_family": _text(row, "Color family") or "unknown",
        "source_url": (
            _text(row, "Feature evidence URL")
            if color_source != "unknown"
            else None
        ),
    }
    try:
        CosmeticColorFeature.model_validate(color_data)
    except ValidationError:
        errors.append(f"{PRODUCT_SHEET} row {row_number}: invalid or inconsistent color data.")

    source_url = _text(row, "Source URL")
    if source_url:
        try:
            validate_public_https_url(source_url, "Product source URL")
        except ValueError:
            errors.append(f"{PRODUCT_SHEET} row {row_number}: invalid product source URL.")

    price_value = _text(row, "Reference price")
    currency = _text(row, "Currency")
    if currency and currency not in CURRENCY_VALUES:
        errors.append(f"{PRODUCT_SHEET} row {row_number}: unsupported reference price currency.")
    if price_value:
        try:
            amount = Decimal(price_value)
            if amount <= 0 or amount.as_tuple().exponent < -2:
                raise InvalidOperation
        except InvalidOperation:
            errors.append(f"{PRODUCT_SHEET} row {row_number}: reference price must be positive with at most two decimals.")
        price_source_url = _text(row, "Price source URL")
        if price_source_url:
            try:
                validate_public_https_url(price_source_url, "Price source URL")
            except ValueError:
                errors.append(f"{PRODUCT_SHEET} row {row_number}: invalid price source URL.")

    _tags(_text(row, "Finish"), FINISH_VALUES, "finish", row_number, errors)
    _tags(_text(row, "Texture"), TEXTURE_VALUES, "texture", row_number, errors)
    _tags(
        _text(row, "Makeup style tags (semicolon-separated)"),
        STYLE_VALUES,
        "makeup style",
        row_number,
        errors,
    )
    return status, category


def _build_product(
    row: dict[str, Any],
    row_number: int,
    errors: list[str],
    shopping_links: list[dict[str, Any]],
    link_prices: list[dict[str, Any]],
) -> dict[str, Any] | None:
    product_id = _text(row, "Product ID (required for import)")
    brand = _text(row, "Brand")
    name = _text(row, "Product name")
    category = _text(row, "Category")
    locale = _text(row, "Locale")
    source_url = _text(row, "Source URL")
    verification_time = _parse_timestamp(
        _text(row, "Product verification at (ISO 8601 with timezone)"),
        "Product verification timestamp",
        row_number,
        errors,
    )
    if not product_id or not brand or not name or not category or not locale or not source_url:
        errors.append(
            f"{PRODUCT_SHEET} row {row_number}: product ID, brand, name, category, locale, and source URL are required."
        )
        return None
    try:
        UUID(product_id)
    except ValueError:
        errors.append(f"{PRODUCT_SHEET} row {row_number}: product ID must be a UUID.")
        return None
    if verification_time is None:
        errors.append(
            f"{PRODUCT_SHEET} row {row_number}: approved products require a product verification timestamp."
        )

    color_source = _text(row, "Color source") or "unknown"
    rgb = _parse_triple(_text(row, "RGB (R,G,B)"), "RGB", row_number, errors, int)
    lab = _parse_triple(_text(row, "CIELAB (L*,a*,b*)"), "CIELAB", row_number, errors, float)
    feature_url = _text(row, "Feature evidence URL")
    color = {
        "source": color_source,
        "hex": _text(row, "Representative HEX"),
        "rgb": rgb,
        "lab": lab,
        "color_family": _text(row, "Color family") or "unknown",
        "source_url": feature_url if color_source != "unknown" else None,
    }

    availability: dict[str, Any] = {}
    source_provenance = "official_source"
    verified_at = verification_time.isoformat() if verification_time else None
    shade = _text(row, "Shade name")
    shade_code = _text(row, "Shade code")
    if shade:
        availability["shade_name"] = {
            "status": "available",
            "source": source_provenance,
            "source_url": source_url,
            "verified_at": verified_at,
        }
    if shade_code:
        availability["shade_code"] = {
            "status": "available",
            "source": source_provenance,
            "source_url": source_url,
            "verified_at": verified_at,
        }
    if color_source != "unknown":
        availability["representative_color"] = {
            "status": "available",
            "source": {
                "manufacturer_provided": "manufacturer_provided",
                "source_derived_approximate": "official_source",
                "manual_estimate": "manual_estimate",
                "synthetic": "synthetic",
            }[color_source],
            "source_url": feature_url,
            "verified_at": verified_at,
        }

    finish_tags = _tags(_text(row, "Finish"), FINISH_VALUES, "finish", row_number, errors)
    texture_tags = _tags(_text(row, "Texture"), TEXTURE_VALUES, "texture", row_number, errors)
    style_tags = _tags(
        _text(row, "Makeup style tags (semicolon-separated)"),
        STYLE_VALUES,
        "makeup style",
        row_number,
        errors,
    )
    for field_name, values, provenance in (
        ("finish_tags", finish_tags, source_provenance),
        ("texture_tags", texture_tags, source_provenance),
        ("makeup_style_tags", style_tags, "editorial"),
    ):
        if values:
            availability[field_name] = {
                "status": "available",
                "source": provenance,
                "source_url": feature_url or source_url,
                "verified_at": verified_at,
            }

    from typing import get_args
    from app.recommendations.taxonomy import OptionalTag
    optional_tags = _tags(
        _text(row, "Optional product attribute tags"),
        set(get_args(OptionalTag)), "optional product tag", row_number, errors,
    )
    optional_evidence = []
    if optional_tags:
        tag_source = _text(row, "Optional tag evidence source")
        tag_review = _text(row, "Optional tag review status")
        if not tag_source or tag_review not in {"pending", "approved", "rejected"}:
            errors.append(f"{PRODUCT_SHEET} row {row_number}: optional tags require an evidence source and pending/approved/rejected review status.")
        else:
            optional_evidence = [
                {"tag": tag, "supported": True, "evidence_kind": "product_attribute",
                 "source_reference": tag_source, "review_status": tag_review}
                for tag in optional_tags
            ]
    profile_data = {
        "schema_version": "1.0",
        "shade_code": shade_code,
        "representative_color": color,
        "finish_tags": finish_tags,
        "texture_tags": texture_tags,
        "makeup_style_tags": style_tags,
        "optional_tag_evidence": optional_evidence,
        "feature_availability": availability,
        "verification_status": "reviewed" if verification_time else "unverified",
        "last_verified_at": verified_at,
    }

    reference_prices: list[dict[str, Any]] = []
    amount = _text(row, "Reference price")
    if amount:
        source_name = _text(row, "Price source name")
        price_source_url = _text(row, "Price source URL")
        observed_at = _parse_timestamp(
            _text(row, "Price observation at (ISO 8601 with timezone)"),
            "Price observation timestamp",
            row_number,
            errors,
        )
        if not source_name or not price_source_url or observed_at is None:
            errors.append(
                f"{PRODUCT_SHEET} row {row_number}: priced products require a price source name, HTTPS source URL, and timezone-aware observation timestamp."
            )
        else:
            reference_prices.append(
                {
                    "amount": amount,
                    "currency": _text(row, "Currency"),
                    "source_name": source_name,
                    "source_url": price_source_url,
                    "observed_at": observed_at.isoformat(),
                }
            )
    reference_prices.extend(link_prices)

    product_data: dict[str, Any] = {
        "id": product_id,
        "brand": brand,
        "name": name,
        "category": category,
        "shade": shade,
        "locale": locale,
        "tags": style_tags,
        "status": "draft",
        "data_source": _text(row, "Data source") or "editorial",
        "source_url": source_url,
        "feature_profile": profile_data,
        "shopping_links": shopping_links,
        "reference_prices": reference_prices,
    }
    try:
        return ProductImport.model_validate(product_data).model_dump(mode="json")
    except ValidationError as exc:
        errors.extend(
            f"{PRODUCT_SHEET} row {row_number}: "
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in exc.errors(include_input=False)
        )
        return None


def _build_shopping_records(
    rows: list[tuple[int, dict[str, Any]]],
    approved_product_ids: set[str],
    errors: list[str],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, list[dict[str, Any]]]]:
    links_by_product: dict[str, list[dict[str, Any]]] = {}
    prices_by_product: dict[str, list[dict[str, Any]]] = {}
    for row_number, row in rows:
        status = _text(row, "Review status")
        if status not in REVIEW_STATUSES:
            errors.append(f"Shopping_Links row {row_number}: invalid review status.")
            continue
        if status != "approved":
            continue
        product_id = _text(row, "Product ID")
        if not product_id or product_id not in approved_product_ids:
            errors.append(
                f"Shopping_Links row {row_number}: product ID must reference an approved product in this workbook."
            )
            continue
        link_time = _parse_timestamp(
            _text(row, "Link verification date/time (ISO 8601 with timezone)"),
            "Link verification timestamp",
            row_number,
            errors,
        )
        link_data = {
            "id": str(uuid4()),
            "merchant": _text(row, "Retailer name"),
            "url": _text(row, "Product URL"),
            "region": _text(row, "Region"),
            "last_checked_at": link_time.isoformat() if link_time else None,
        }
        try:
            link = ShoppingLinkImport.model_validate(link_data).model_dump(mode="json")
            links_by_product.setdefault(product_id, []).append(link)
        except ValidationError as exc:
            errors.extend(
                f"Shopping_Links row {row_number}: "
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in exc.errors(include_input=False)
            )
        amount = _text(row, "Reference price")
        if amount:
            currency = _text(row, "Currency")
            source_name = _text(row, "Price source name")
            source_url = _text(row, "Price source URL")
            observed_at = _parse_timestamp(
                _text(row, "Price observation at (ISO 8601 with timezone)"),
                "Price observation timestamp",
                row_number,
                errors,
            )
            if not currency or currency not in CURRENCY_VALUES:
                errors.append(f"Shopping_Links row {row_number}: invalid price currency.")
            if not source_name or not source_url or observed_at is None:
                errors.append(
                    f"Shopping_Links row {row_number}: priced links require a source name, HTTPS source URL, and timezone-aware observation timestamp."
                )
            elif currency in CURRENCY_VALUES:
                try:
                    price = ReferencePriceImport.model_validate(
                        {
                            "amount": amount,
                            "currency": currency,
                            "source_name": source_name,
                            "source_url": source_url,
                            "observed_at": observed_at,
                        }
                    ).model_dump(mode="json")
                    prices_by_product.setdefault(product_id, []).append(price)
                except ValidationError as exc:
                    errors.extend(
                        f"Shopping_Links row {row_number}: "
                        f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                        for item in exc.errors(include_input=False)
                    )
    return links_by_product, prices_by_product


def _build_alternatives(
    rows: list[tuple[int, dict[str, Any]]],
    approved_product_ids: set[str],
    errors: list[str],
) -> list[dict[str, Any]]:
    alternatives: list[dict[str, Any]] = []
    for row_number, row in rows:
        status = _text(row, "Review status")
        if status not in REVIEW_STATUSES:
            errors.append(f"Product_Alternatives row {row_number}: invalid review status.")
            continue
        if status != "approved":
            continue
        product_id = _text(row, "Product ID")
        alternative_id = _text(row, "Alternative product ID")
        if product_id not in approved_product_ids or alternative_id not in approved_product_ids:
            errors.append(
                f"Product_Alternatives row {row_number}: both product IDs must reference approved products in this workbook."
            )
            continue
        try:
            alternative = ProductAlternativeImport.model_validate(
                {
                    "product_id": product_id,
                    "alternative_product_id": alternative_id,
                    "rationale": _text(row, "Rationale"),
                    "source_url": _text(row, "Source URL"),
                }
            )
            alternatives.append(alternative.model_dump(mode="json"))
        except ValidationError as exc:
            errors.extend(
                f"Product_Alternatives row {row_number}: "
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in exc.errors(include_input=False)
            )
    return alternatives


def convert_workbook(path: Path) -> ConversionResult:
    rows = _read_rows(path, PRODUCT_SHEET)
    shopping_rows = _read_rows(path, "Shopping_Links")
    alternative_rows = _read_rows(path, "Product_Alternatives")
    tutorial_product_rows = _read_rows(path, "Tutorial_Products")
    creator_rows = _read_rows(path, "Creators")
    tutorial_rows = _read_rows(path, "Tutorials")
    errors: list[str] = []
    seen_identities: set[tuple[str, str, str, str]] = set()
    product_rows: list[tuple[int, dict[str, Any]]] = []
    pending_count = 0
    rejected_count = 0
    for row_number, row in rows:
        status, category = _validate_candidate_row(row, row_number, errors)
        identity = (
            (_text(row, "Brand") or "").casefold(),
            (_text(row, "Product name") or "").casefold(),
            (category or "").casefold(),
            (_text(row, "Shade name") or "").casefold(),
        )
        if any(identity) and identity in seen_identities:
            errors.append(f"{PRODUCT_SHEET} row {row_number}: duplicate product identity.")
        if any(identity):
            seen_identities.add(identity)
        if status == "pending_review":
            pending_count += 1
        elif status == "rejected":
            rejected_count += 1
        elif status == "approved":
            product_rows.append((row_number, row))

    approved_product_ids = {
        product_id
        for _, row in product_rows
        if (product_id := _text(row, "Product ID (required for import)"))
    }
    links_by_product, prices_by_product = _build_shopping_records(
        shopping_rows,
        approved_product_ids,
        errors,
    )
    alternatives = _build_alternatives(
        alternative_rows,
        approved_product_ids,
        errors,
    )
    if any(_text(row, "Review status") == "approved" for _, row in creator_rows):
        errors.append(
            "Creator directory rows are not imported from public API candidates; "
            "authorization and a separate policy review are required."
        )
    if any(_text(row, "Review status") == "approved" for _, row in tutorial_rows):
        errors.append(
            "YouTube API tutorial candidates are not imported by this workflow; "
            "manual suitability review does not make API metadata importable."
        )
    if tutorial_product_rows:
        errors.append(
            "Tutorial-product relationships are not converted from this workbook; "
            "they require a separately authorized and reviewed tutorial record."
        )

    products: list[dict[str, Any]] = []
    for row_number, row in product_rows:
        product_id = _text(row, "Product ID (required for import)") or ""
        product = _build_product(
            row,
            row_number,
            errors,
            links_by_product.get(product_id, []),
            prices_by_product.get(product_id, []),
        )
        if product is not None:
            products.append(product)
    if errors:
        return ConversionResult(None, len(products), pending_count, rejected_count, tuple(errors))

    try:
        payload = CatalogImportPayload.model_validate(
            {"products": products, "product_alternatives": alternatives}
        ).model_dump(mode="json")
    except ValidationError as exc:
        errors.extend(
            f"Catalog payload: {'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in exc.errors(include_input=False)
        )
        return ConversionResult(None, 0, pending_count, rejected_count, tuple(errors))

    if not products:
        payload = None
    return ConversionResult(payload, len(products), pending_count, rejected_count, ())


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate approved workbook product rows and export catalog JSON."
    )
    parser.add_argument("workbook", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--export-json", type=Path)
    args = parser.parse_args()
    try:
        result = convert_workbook(args.workbook)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    for error in result.errors:
        print(error, file=sys.stderr)
    if result.errors:
        return 2
    print(
        f"Validated: {result.approved_products} approved products; "
        f"{result.pending_products} pending; {result.rejected_products} rejected. "
        "Creator and YouTube tutorial rows are not converted by this product-only workflow."
    )
    if args.export_json:
        if result.payload is None:
            print("No approved product rows; no JSON file was written.", file=sys.stderr)
            return 2
        args.export_json.parent.mkdir(parents=True, exist_ok=True)
        args.export_json.write_text(
            json.dumps(result.payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Exported catalog JSON to {args.export_json}. No database records were changed.")
    elif result.payload is None:
        print("No approved product rows; no JSON was generated.")
    print(
        "YouTube candidate metadata remains pending and is excluded from imports. "
        "The existing catalog importer must be run separately in dry-run mode."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
