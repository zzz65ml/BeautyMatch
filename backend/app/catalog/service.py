from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session, aliased
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.sql.selectable import Select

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
)
from app.catalog.schemas import (
    CreatorCatalogResponse,
    CreatorResponse,
    ProductCatalogResponse,
    ProductAlternativeResponse,
    ProductResponse,
    ReferencePriceResponse,
    ShoppingLinkResponse,
    TutorialCatalogResponse,
    TutorialResponse,
)
from app.catalog.cosmetic_features import CosmeticProductFeatureProfile


def list_creators(
    session: Session,
    limit: int,
    offset: int,
    locale: str | None,
) -> CreatorCatalogResponse:
    now = datetime.now(timezone.utc)
    statement = select(Creator).where(
        Creator.status == "published",
        _has_authorization_scope("directory_listing", now),
    )
    if locale:
        statement = statement.where(Creator.locale == locale)

    total = _count_rows(session, statement)
    creators = session.scalars(
        statement.order_by(Creator.display_name, Creator.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return CreatorCatalogResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[
            CreatorResponse.model_validate(creator, from_attributes=True)
            for creator in creators
        ],
    )


def list_tutorials(
    session: Session,
    limit: int,
    offset: int,
    locale: str | None,
    makeup_style: str | None,
) -> TutorialCatalogResponse:
    now = datetime.now(timezone.utc)
    statement = (
        select(Tutorial, Creator)
        .join(Creator, Tutorial.creator_id == Creator.id)
        .where(
            Tutorial.status == "published",
            Creator.status == "published",
            _has_authorization_scope("directory_listing", now),
            _has_authorization_scope("tutorial_listing", now),
            or_(
                Tutorial.data_source != "youtube_data_api",
                Tutorial.provider_metadata_fetched_at >= now - timedelta(days=30),
            ),
        )
    )
    if locale:
        statement = statement.where(Tutorial.locale == locale)
    if makeup_style:
        statement = statement.where(
            exists(
                select(1).where(
                    TutorialMakeupStyle.tutorial_id == Tutorial.id,
                    TutorialMakeupStyle.style_key == makeup_style,
                )
            )
        )

    total = _count_rows(session, statement)
    rows = session.execute(
        statement.order_by(Tutorial.title, Tutorial.id)
        .limit(limit)
        .offset(offset)
    ).all()
    tutorial_ids = [tutorial.id for tutorial, _ in rows]
    styles_by_tutorial: dict[str, list[str]] = {item: [] for item in tutorial_ids}
    if tutorial_ids:
        style_rows = session.execute(
            select(TutorialMakeupStyle.tutorial_id, TutorialMakeupStyle.style_key)
            .where(TutorialMakeupStyle.tutorial_id.in_(tutorial_ids))
            .order_by(TutorialMakeupStyle.style_key)
        )
        for tutorial_id, style_key in style_rows:
            styles_by_tutorial[tutorial_id].append(style_key)

    return TutorialCatalogResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[
            TutorialResponse(
                id=tutorial.id,
                creator_id=creator.id,
                creator_display_name=creator.display_name,
                provider=tutorial.provider,
                provider_video_id=tutorial.provider_video_id,
                title=tutorial.title,
                description=tutorial.description,
                locale=tutorial.locale,
                canonical_url=tutorial.canonical_url,
                makeup_style_tags=styles_by_tutorial[tutorial.id],
                data_source=tutorial.data_source,
                verified_at=tutorial.verified_at,
                provider_metadata_fetched_at=tutorial.provider_metadata_fetched_at,
            )
            for tutorial, creator in rows
        ],
    )


def list_products(
    session: Session,
    limit: int,
    offset: int,
    locale: str | None,
    category: str | None,
    max_price: Decimal | None = None,
    currency: str | None = None,
) -> ProductCatalogResponse:
    statement = select(Product).where(Product.status == "published")
    if locale:
        statement = statement.where(Product.locale == locale)
    if category:
        statement = statement.where(Product.category == category)
    if max_price is not None and currency is not None:
        latest_price_id = (
            select(ProductPriceObservation.id)
            .where(
                ProductPriceObservation.product_id == Product.id,
                ProductPriceObservation.currency == currency,
            )
            .order_by(
                ProductPriceObservation.observed_at.desc(),
                ProductPriceObservation.amount.desc(),
                ProductPriceObservation.id.desc(),
            )
            .limit(1)
            .correlate(Product)
            .scalar_subquery()
        )
        statement = statement.where(
            exists(
                select(1).where(
                    ProductPriceObservation.id == latest_price_id,
                    ProductPriceObservation.amount <= max_price,
                )
            )
        )

    total = _count_rows(session, statement)
    products = session.scalars(
        statement.order_by(Product.brand, Product.name, Product.id)
        .limit(limit)
        .offset(offset)
    ).all()
    product_ids = [product.id for product in products]
    links_by_product: dict[str, list[ShoppingLinkResponse]] = {
        product_id: [] for product_id in product_ids
    }
    prices_by_product: dict[str, list[ReferencePriceResponse]] = {
        product_id: [] for product_id in product_ids
    }
    alternatives_by_product: dict[str, list[ProductAlternativeResponse]] = {
        product_id: [] for product_id in product_ids
    }
    if product_ids:
        links = session.scalars(
            select(ShoppingLink)
            .where(ShoppingLink.product_id.in_(product_ids))
            .order_by(ShoppingLink.merchant, ShoppingLink.id)
        ).all()
        for link in links:
            links_by_product[link.product_id].append(
                ShoppingLinkResponse.model_validate(link, from_attributes=True)
            )
        price_rank = func.row_number().over(
            partition_by=(
                ProductPriceObservation.product_id,
                ProductPriceObservation.currency,
            ),
            order_by=(
                ProductPriceObservation.observed_at.desc(),
                ProductPriceObservation.amount.desc(),
                ProductPriceObservation.id.desc(),
            ),
        ).label("price_rank")
        latest_prices = (
            select(ProductPriceObservation, price_rank)
            .where(ProductPriceObservation.product_id.in_(product_ids))
            .subquery()
        )
        latest_price_rows = session.execute(
            select(ProductPriceObservation)
            .join(
                latest_prices,
                ProductPriceObservation.id == latest_prices.c.id,
            )
            .where(latest_prices.c.price_rank == 1)
            .order_by(
                ProductPriceObservation.product_id,
                ProductPriceObservation.currency,
            )
        ).scalars()
        for price in latest_price_rows:
            prices_by_product[price.product_id].append(
                ReferencePriceResponse.model_validate(price, from_attributes=True)
            )

        alternative_product = aliased(Product)
        alternatives = session.execute(
            select(ProductAlternative, alternative_product)
            .join(
                alternative_product,
                ProductAlternative.alternative_product_id == alternative_product.id,
            )
            .where(
                ProductAlternative.product_id.in_(product_ids),
                alternative_product.status == "published",
            )
            .order_by(ProductAlternative.product_id, alternative_product.name)
        ).all()
        for alternative, target in alternatives:
            alternatives_by_product[alternative.product_id].append(
                ProductAlternativeResponse(
                    id=target.id,
                    brand=target.brand,
                    name=target.name,
                    rationale=alternative.rationale,
                    source_url=alternative.source_url,
                )
            )

    return ProductCatalogResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[
            ProductResponse(
                id=product.id,
                brand=product.brand,
                name=product.name,
                category=product.category,
                shade=product.shade,
                locale=product.locale,
                tags=product.tags,
                data_source=product.data_source,
                source_url=product.source_url,
                feature_profile=(
                    CosmeticProductFeatureProfile.model_validate(
                        product.feature_profile_json
                    )
                    if product.feature_profile_json is not None
                    else None
                ),
                shopping_links=links_by_product[product.id],
                reference_prices=prices_by_product[product.id],
                alternatives=alternatives_by_product[product.id],
            )
            for product in products
        ],
    )


def _has_authorization_scope(scope: str, now: datetime) -> ColumnElement[bool]:
    return exists(
        select(1)
        .select_from(CreatorAuthorization)
        .join(
            CreatorAuthorizationScope,
            CreatorAuthorizationScope.authorization_id == CreatorAuthorization.id,
        )
        .where(
            CreatorAuthorization.creator_id == Creator.id,
            CreatorAuthorization.status == "active",
            CreatorAuthorization.revoked_at.is_(None),
            CreatorAuthorization.granted_at <= now,
            or_(
                CreatorAuthorization.expires_at.is_(None),
                CreatorAuthorization.expires_at > now,
            ),
            CreatorAuthorizationScope.scope == scope,
        )
    )


def _count_rows(session: Session, statement: Select[Any]) -> int:
    count_statement = select(func.count()).select_from(
        statement.order_by(None).subquery()
    )
    return int(session.scalar(count_statement) or 0)
