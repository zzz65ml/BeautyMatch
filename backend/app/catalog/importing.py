from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.catalog.models import (
    Creator,
    CreatorAuthorization,
    CreatorAuthorizationScope,
    Product,
    ProductAlternative,
    ProductPriceObservation,
    ShoppingLink,
    Tutorial,
    TutorialMakeupStyle,
    TutorialProduct,
)
from app.catalog.schemas import CatalogImportPayload


class CatalogImportError(ValueError):
    pass


def import_catalog_payload(session: Session, payload: CatalogImportPayload) -> dict[str, int]:
    validate_catalog_import(session, payload)

    now = datetime.now(timezone.utc)
    for creator_data in payload.creators:
        creator = Creator(
            id=str(creator_data.id),
            display_name=creator_data.display_name,
            bio=creator_data.bio,
            locale=creator_data.locale,
            public_url=str(creator_data.public_url) if creator_data.public_url else None,
            status=creator_data.status,
            data_source=creator_data.data_source,
            feature_profile_json=(
                creator_data.feature_profile.model_dump(mode="json")
                if creator_data.feature_profile is not None
                else None
            ),
            created_at=now,
            updated_at=now,
        )
        authorization = CreatorAuthorization(
            id=str(uuid4()),
            creator_id=creator.id,
            status="active",
            evidence_reference=creator_data.authorization.evidence_reference,
            granted_at=creator_data.authorization.granted_at,
            expires_at=creator_data.authorization.expires_at,
        )
        session.add_all([creator, authorization])
        session.add_all(
            CreatorAuthorizationScope(
                authorization_id=authorization.id,
                scope=scope,
            )
            for scope in creator_data.authorization.scopes
        )

    session.flush()

    for tutorial_data in payload.tutorials:
        tutorial = Tutorial(
            id=str(tutorial_data.id),
            creator_id=str(tutorial_data.creator_id),
            provider=tutorial_data.provider,
            provider_video_id=tutorial_data.provider_video_id,
            title=tutorial_data.title,
            description=tutorial_data.description,
            locale=tutorial_data.locale,
            canonical_url=str(tutorial_data.canonical_url),
            status=tutorial_data.status,
            data_source=tutorial_data.data_source,
            verified_at=tutorial_data.verified_at,
            provider_metadata_fetched_at=tutorial_data.provider_metadata_fetched_at,
            created_at=now,
            updated_at=now,
        )
        session.add(tutorial)
        session.add_all(
            TutorialMakeupStyle(
                tutorial_id=tutorial.id,
                style_key=style,
            )
            for style in tutorial_data.makeup_style_tags
        )

    session.flush()

    for product_data in payload.products:
        product = Product(
            id=str(product_data.id),
            brand=product_data.brand,
            name=product_data.name,
            category=product_data.category,
            shade=product_data.shade,
            locale=product_data.locale,
            tags=product_data.tags,
            status=product_data.status,
            data_source=product_data.data_source,
            source_url=str(product_data.source_url) if product_data.source_url else None,
            feature_profile_json=(
                product_data.feature_profile.model_dump(mode="json")
                if product_data.feature_profile is not None
                else None
            ),
            created_at=now,
            updated_at=now,
        )
        session.add(product)
        session.add_all(
            ShoppingLink(
                id=str(link.id),
                product_id=product.id,
                merchant=link.merchant,
                url=str(link.url),
                region=link.region,
                created_at=now,
                last_checked_at=link.last_checked_at,
            )
            for link in product_data.shopping_links
        )
        session.add_all(
            ProductPriceObservation(
                id=str(uuid4()),
                product_id=product.id,
                amount=price.amount,
                currency=price.currency,
                source_name=price.source_name,
                source_url=str(price.source_url),
                observed_at=price.observed_at,
            )
            for price in product_data.reference_prices
        )

    session.flush()
    session.add_all(
        TutorialProduct(
            tutorial_id=str(link.tutorial_id),
            product_id=str(link.product_id),
            relation=link.relation,
            evidence_url=str(link.evidence_url),
            created_at=now,
        )
        for link in payload.tutorial_products
    )
    session.add_all(
        ProductAlternative(
            product_id=str(item.product_id),
            alternative_product_id=str(item.alternative_product_id),
            rationale=item.rationale,
            source_url=str(item.source_url),
            created_at=now,
        )
        for item in payload.product_alternatives
    )

    return {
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
        "reference_prices": sum(len(item.reference_prices) for item in payload.products),
        "product_alternatives": len(payload.product_alternatives),
    }


def validate_catalog_import(session: Session, payload: CatalogImportPayload) -> None:
    creators_by_id = {str(item.id): item for item in payload.creators}
    for tutorial in payload.tutorials:
        creator = creators_by_id.get(str(tutorial.creator_id))
        if creator is None:
            raise CatalogImportError(
                "Every tutorial must reference a creator in the same import."
            )
        if tutorial.status == "published" and not {
            "directory_listing",
            "tutorial_listing",
        }.issubset(set(creator.authorization.scopes)):
            raise CatalogImportError(
                "Published tutorials require directory and tutorial listing authorization."
            )
        if tutorial.status == "published" and tutorial.verified_at is None:
            raise CatalogImportError(
                "Published tutorials require an editorial verification timestamp."
            )

    for creator_data in payload.creators:
        if creator_data.status == "published" and (
            "directory_listing" not in creator_data.authorization.scopes
        ):
            raise CatalogImportError(
                "Published creators require directory listing authorization."
            )
    for product in payload.products:
        if product.status == "published" and product.source_url is None:
            raise CatalogImportError(
                "Published products require a traceable HTTPS source URL."
            )
        if product.status == "published" and any(
            not price.source_url for price in product.reference_prices
        ):
            raise CatalogImportError(
                "Published price observations require traceable source URLs."
            )

    _ensure_ids_are_new(session, payload)


def expire_stale_youtube_metadata(
    session: Session,
    now: datetime | None = None,
) -> int:
    cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=30)
    stale_ids = list(
        session.scalars(
            select(Tutorial.id).where(
                Tutorial.data_source == "youtube_data_api",
                (
                    Tutorial.provider_metadata_fetched_at.is_(None)
                    | (Tutorial.provider_metadata_fetched_at < cutoff)
                ),
            )
        )
    )
    if not stale_ids:
        return 0
    session.execute(
        delete(TutorialProduct).where(TutorialProduct.tutorial_id.in_(stale_ids))
    )
    session.execute(
        delete(TutorialMakeupStyle).where(
            TutorialMakeupStyle.tutorial_id.in_(stale_ids)
        )
    )
    session.execute(delete(Tutorial).where(Tutorial.id.in_(stale_ids)))
    return len(stale_ids)


def revoke_authorization(
    session: Session,
    authorization_id: str,
    reason: str,
) -> None:
    if not reason.strip() or len(reason) > 500:
        raise CatalogImportError("Authorization revocation requires a brief reason.")
    authorization = session.get(CreatorAuthorization, authorization_id)
    if authorization is None:
        raise CatalogImportError("Creator authorization record was not found.")
    if authorization.status == "revoked":
        return
    authorization.status = "revoked"
    authorization.revoked_at = datetime.now(timezone.utc)
    authorization.revoked_reason = reason.strip()


def _ensure_ids_are_new(session: Session, payload: CatalogImportPayload) -> None:
    records = [
        (Creator, [str(item.id) for item in payload.creators]),
        (Tutorial, [str(item.id) for item in payload.tutorials]),
        (Product, [str(item.id) for item in payload.products]),
        (
            ShoppingLink,
            [
                str(link.id)
                for product in payload.products
                for link in product.shopping_links
            ],
        ),
    ]
    for model, identifiers in records:
        for identifier in identifiers:
            if session.get(model, identifier) is not None:
                raise CatalogImportError(
                    "Catalog import contains an identifier that already exists."
                )
    for product in payload.products:
        duplicate = session.scalar(
            select(Product.id).where(
                func.lower(Product.brand) == product.brand.strip().lower(),
                func.lower(Product.name) == product.name.strip().lower(),
                Product.category == product.category,
                func.lower(func.coalesce(Product.shade, ""))
                == (product.shade or "").strip().lower(),
            )
        )
        if duplicate is not None:
            raise CatalogImportError(
                "Catalog import duplicates an existing brand, name, category, and shade."
            )
