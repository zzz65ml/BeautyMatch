from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from dotenv import load_dotenv

from app.catalog.importing import (
    CatalogImportError,
    expire_stale_youtube_metadata,
    import_catalog_payload,
    revoke_authorization,
    validate_catalog_import,
)
from app.catalog.schemas import CatalogImportPayload
from app.storage import dispose_session_factory, get_session_factory


def main() -> int:
    load_dotenv(Path(__file__).parents[1] / ".env", override=False)
    parser = argparse.ArgumentParser(
        description="Validate or import an explicitly authorized local catalog JSON file."
    )
    parser.add_argument("input", nargs="?", type=Path)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Persist validated records to DATABASE_URL. Omit for validation only.",
    )
    parser.add_argument(
        "--revoke-authorization",
        metavar="ID",
        help="Revoke one creator authorization by its internal ID.",
    )
    parser.add_argument(
        "--reason",
        help="Required reason for an authorization revocation.",
    )
    parser.add_argument(
        "--expire-youtube-data",
        action="store_true",
        help="Delete YouTube API metadata older than 30 days.",
    )
    args = parser.parse_args()

    if args.expire_youtube_data:
        if args.input is not None or not args.apply or args.revoke_authorization:
            parser.error("--expire-youtube-data requires --apply and no other action.")
        if not _has_postgresql_url():
            print("DATABASE_URL must target the local PostgreSQL database.", file=sys.stderr)
            return 2
        factory = get_session_factory()
        try:
            with factory.begin() as session:
                deleted_count = expire_stale_youtube_metadata(session)
        finally:
            dispose_session_factory(factory)
        print(f"Deleted {deleted_count} expired YouTube metadata records.")
        return 0

    if args.revoke_authorization:
        if args.input is not None or not args.apply or not args.reason:
            parser.error(
                "Authorization revocation requires --apply, --reason, and no input file."
            )
        if not _has_postgresql_url():
            print("DATABASE_URL must target the local PostgreSQL database.", file=sys.stderr)
            return 2
        factory = get_session_factory()
        try:
            with factory.begin() as session:
                revoke_authorization(
                    session,
                    args.revoke_authorization,
                    args.reason,
                )
        except CatalogImportError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        finally:
            dispose_session_factory(factory)
        print("Authorization revoked; public catalog listings will exclude the creator.")
        return 0

    if args.input is None:
        parser.error("Provide an input JSON path or --revoke-authorization.")
    try:
        payload = CatalogImportPayload.model_validate_json(
            args.input.read_text(encoding="utf-8")
        )
    except OSError:
        print("Could not read the catalog import file.", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(
            f"Catalog JSON is invalid at line {exc.lineno}, column {exc.colno}.",
            file=sys.stderr,
        )
        return 2
    except ValidationError as exc:
        for error in exc.errors(include_input=False):
            location = ".".join(str(part) for part in error["loc"])
            print(f"{location}: {error['msg']}", file=sys.stderr)
        return 2

    if args.apply:
        if not _has_postgresql_url():
            print("DATABASE_URL must target the local PostgreSQL database.", file=sys.stderr)
            return 2
        factory = get_session_factory()
        try:
            with factory.begin() as session:
                counts = import_catalog_payload(session, payload)
        except CatalogImportError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        finally:
            dispose_session_factory(factory)
    else:
        if _has_postgresql_url():
            factory = get_session_factory()
            try:
                with factory() as session:
                    validate_catalog_import(session, payload)
            except CatalogImportError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            finally:
                dispose_session_factory(factory)
        counts = {
            "creators": len(payload.creators),
            "tutorials": len(payload.tutorials),
            "products": len(payload.products),
            "product_feature_profiles": sum(
                product.feature_profile is not None for product in payload.products
            ),
            "synthetic_products": sum(
                product.data_source == "synthetic" for product in payload.products
            ),
            "shopping_links": sum(len(item.shopping_links) for item in payload.products),
            "tutorial_product_links": len(payload.tutorial_products),
            "reference_prices": sum(
                len(item.reference_prices) for item in payload.products
            ),
            "product_alternatives": len(payload.product_alternatives),
        }

    action = "Imported" if args.apply else "Validated"
    print(
        f"{action}: {counts['creators']} creators, {counts['tutorials']} tutorials, "
        f"{counts['products']} products ({counts['product_feature_profiles']} with "
        f"feature profiles; {counts['synthetic_products']} synthetic), "
        f"{counts['shopping_links']} shopping links, "
        f"{counts['tutorial_product_links']} tutorial-product links, "
        f"{counts['reference_prices']} reference prices, "
        f"{counts['product_alternatives']} alternatives."
    )
    if not args.apply:
        print("No database records were changed. Use --apply to persist after review.")
    return 0


def _has_postgresql_url() -> bool:
    try:
        database_url = make_url(os.getenv("DATABASE_URL", ""))
    except ArgumentError:
        return False
    return (
        database_url.drivername == "postgresql+psycopg"
        and database_url.host in {"localhost", "127.0.0.1", "::1"}
        and database_url.port in {None, 5432}
        and database_url.database == "beautymatch_dev"
        and database_url.username == "beautymatch_app"
    )


if __name__ == "__main__":
    raise SystemExit(main())
