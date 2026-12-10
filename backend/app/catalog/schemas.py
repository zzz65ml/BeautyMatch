from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Literal
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

from pydantic import AnyUrl, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.analysis.schemas import FacialFeatureProfile
from app.catalog.cosmetic_features import (
    CosmeticCategory,
    CosmeticProductFeatureProfile,
)
from app.catalog.urls import validate_public_https_url


MakeupStyleKey = Literal["natural", "neutral", "party", "cute"]
CreatorScope = Literal[
    "directory_listing",
    "tutorial_listing",
    "product_mentions",
    "feature_profile",
]
CatalogStatus = Literal["draft", "published", "hidden"]
CatalogDataSource = Literal["creator_submitted", "editorial", "youtube_data_api"]
ProductCategory = CosmeticCategory
ProductDataSource = Literal["creator_submitted", "editorial", "synthetic"]
SupportedCurrency = Literal[
    "AUD", "CAD", "CNY", "EUR", "GBP", "HKD", "JPY", "KRW", "SGD", "USD"
]


class CatalogModel(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class CreatorResponse(CatalogModel):
    id: UUID
    display_name: str
    bio: str | None
    locale: str
    public_url: str | None
    data_source: CatalogDataSource


class TutorialResponse(CatalogModel):
    id: UUID
    creator_id: UUID
    creator_display_name: str
    provider: Literal["youtube", "manual"]
    provider_video_id: str | None
    title: str
    description: str | None
    locale: str
    canonical_url: str
    makeup_style_tags: list[MakeupStyleKey]
    data_source: CatalogDataSource
    verified_at: datetime | None
    provider_metadata_fetched_at: datetime | None


class ReferencePriceResponse(CatalogModel):
    amount: Decimal
    currency: SupportedCurrency
    source_name: str
    source_url: str
    observed_at: datetime


class ProductAlternativeResponse(CatalogModel):
    id: UUID
    brand: str
    name: str
    rationale: str
    source_url: str


class ShoppingLinkResponse(CatalogModel):
    merchant: str
    url: str
    region: str
    last_checked_at: datetime | None


class ProductResponse(CatalogModel):
    id: UUID
    brand: str
    name: str
    category: ProductCategory
    shade: str | None
    locale: str
    tags: list[str]
    data_source: ProductDataSource
    source_url: str | None
    feature_profile: CosmeticProductFeatureProfile | None = None
    shopping_links: list[ShoppingLinkResponse]
    reference_prices: list[ReferencePriceResponse]
    alternatives: list[ProductAlternativeResponse]


class CatalogPage(CatalogModel):
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)
    items: list[CreatorResponse | TutorialResponse | ProductResponse]


class CreatorCatalogResponse(CatalogModel):
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)
    items: list[CreatorResponse]


class TutorialCatalogResponse(CatalogModel):
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)
    items: list[TutorialResponse]


class ProductCatalogResponse(CatalogModel):
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)
    items: list[ProductResponse]


class AuthorizationGrant(CatalogModel):
    evidence_reference: str = Field(min_length=1, max_length=255)
    scopes: list[CreatorScope] = Field(min_length=1)
    granted_at: datetime
    expires_at: datetime | None = None

    @model_validator(mode="after")
    def validate_expiration(self) -> AuthorizationGrant:
        if self.granted_at.tzinfo is None or self.granted_at.utcoffset() is None:
            raise ValueError("Authorization grant time must include a timezone.")
        if (
            self.expires_at is not None
            and (self.expires_at.tzinfo is None or self.expires_at.utcoffset() is None)
        ):
            raise ValueError("Authorization expiry must include a timezone.")
        if self.expires_at is not None and self.expires_at <= self.granted_at:
            raise ValueError("Authorization expiry must be later than its grant time.")
        now = datetime.now(self.granted_at.tzinfo)
        if self.granted_at > now:
            raise ValueError("Authorization grant time cannot be in the future.")
        if self.expires_at is not None and self.expires_at <= now:
            raise ValueError("Expired authorization cannot be imported as active.")
        if len(set(self.scopes)) != len(self.scopes):
            raise ValueError("Authorization scopes must be unique.")
        return self


class CreatorImport(CatalogModel):
    id: UUID
    display_name: str = Field(min_length=1, max_length=160)
    bio: str | None = Field(default=None, max_length=4000)
    locale: str = Field(min_length=2, max_length=12)
    public_url: AnyUrl | None = None
    status: CatalogStatus = "draft"
    data_source: Literal["creator_submitted", "editorial"]
    authorization: AuthorizationGrant
    feature_profile: FacialFeatureProfile | None = None

    @model_validator(mode="after")
    def validate_feature_profile_authorization(self) -> CreatorImport:
        if self.feature_profile is None:
            return self
        if self.data_source != "creator_submitted":
            raise ValueError("Facial feature profiles must be creator-submitted.")
        if self.feature_profile.schema_version != "2.0":
            raise ValueError("Creator facial profiles must use schema version 2.0.")
        if "feature_profile" not in self.authorization.scopes:
            raise ValueError(
                "Creator facial profiles require feature_profile authorization."
            )
        return self

    @field_validator("public_url")
    @classmethod
    def require_https_public_url(cls, value: AnyUrl | None) -> AnyUrl | None:
        if value is not None:
            validate_public_https_url(str(value), "Creator profile URL")
        return value


class TutorialImport(CatalogModel):
    id: UUID
    creator_id: UUID
    provider: Literal["youtube", "manual"]
    provider_video_id: str | None = Field(default=None, max_length=128)
    title: str = Field(min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=5000)
    locale: str = Field(min_length=2, max_length=12)
    canonical_url: AnyUrl
    makeup_style_tags: list[MakeupStyleKey] = Field(min_length=1)
    status: CatalogStatus = "draft"
    data_source: CatalogDataSource
    verified_at: datetime | None = None
    provider_metadata_fetched_at: datetime | None = None

    @field_validator("canonical_url")
    @classmethod
    def require_https_tutorial_url(cls, value: AnyUrl) -> AnyUrl:
        validate_public_https_url(str(value), "Tutorial URL")
        return value

    @model_validator(mode="after")
    def validate_provider_id(self) -> TutorialImport:
        if self.provider == "youtube" and not self.provider_video_id:
            raise ValueError("YouTube tutorials require a provider video ID.")
        if self.provider == "manual" and self.provider_video_id is not None:
            raise ValueError("Manual tutorials cannot include a provider video ID.")
        if self.provider == "youtube":
            parsed_url = urlsplit(str(self.canonical_url))
            query_video_id = parse_qs(parsed_url.query).get("v", [None])[0]
            if (
                parsed_url.hostname not in {"youtube.com", "www.youtube.com"}
                or query_video_id != self.provider_video_id
            ):
                raise ValueError(
                    "YouTube tutorial URL and provider video ID must refer to the same video."
                )
        if self.data_source == "youtube_data_api":
            fetched_at = self.provider_metadata_fetched_at
            if self.provider != "youtube" or fetched_at is None:
                raise ValueError(
                    "YouTube API metadata requires a YouTube video and fetch timestamp."
                )
            if fetched_at.tzinfo is None or fetched_at.utcoffset() is None:
                raise ValueError("YouTube metadata timestamp must include a timezone.")
            if fetched_at > datetime.now(fetched_at.tzinfo):
                raise ValueError("YouTube metadata timestamp cannot be in the future.")
            if fetched_at < datetime.now(fetched_at.tzinfo) - timedelta(days=30):
                raise ValueError(
                    "YouTube API metadata must be refreshed within the last 30 days."
                )
        elif self.provider_metadata_fetched_at is not None:
            raise ValueError(
                "Only YouTube API metadata records may include a provider fetch timestamp."
            )
        if self.verified_at is not None and (
            self.verified_at.tzinfo is None or self.verified_at.utcoffset() is None
        ):
            raise ValueError("Tutorial verification timestamp must include a timezone.")
        if self.status == "published" and self.verified_at is None:
            raise ValueError(
                "Published tutorials require an editorial verification timestamp."
            )
        if len(set(self.makeup_style_tags)) != len(self.makeup_style_tags):
            raise ValueError("Tutorial style tags must be unique.")
        return self


class ShoppingLinkImport(CatalogModel):
    id: UUID
    merchant: str = Field(min_length=1, max_length=160)
    url: AnyUrl
    region: str = Field(min_length=2, max_length=12)
    last_checked_at: datetime | None = None

    @field_validator("url")
    @classmethod
    def require_https_shopping_url(cls, value: AnyUrl) -> AnyUrl:
        validate_public_https_url(str(value), "Shopping URL")
        return value

    @field_validator("last_checked_at")
    @classmethod
    def validate_last_checked_at(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Shopping link verification time must include a timezone.")
        if value > datetime.now(value.tzinfo):
            raise ValueError("Shopping link verification time cannot be in the future.")
        return value


class ReferencePriceImport(CatalogModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: SupportedCurrency
    source_name: str = Field(min_length=1, max_length=160)
    source_url: AnyUrl
    observed_at: datetime

    @field_validator("source_url")
    @classmethod
    def require_https_price_source(cls, value: AnyUrl) -> AnyUrl:
        validate_public_https_url(str(value), "Price source URL")
        return value

    @field_validator("observed_at")
    @classmethod
    def require_observation_time(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Price observation time must include a timezone.")
        if value > datetime.now(value.tzinfo):
            raise ValueError("Price observation time cannot be in the future.")
        return value


class ProductImport(CatalogModel):
    id: UUID
    brand: str = Field(min_length=1, max_length=160)
    name: str = Field(min_length=1, max_length=240)
    category: ProductCategory
    shade: str | None = Field(default=None, max_length=120)
    locale: str = Field(min_length=2, max_length=12)
    tags: list[str] = Field(default_factory=list, max_length=30)
    status: CatalogStatus = "draft"
    data_source: ProductDataSource
    source_url: AnyUrl | None = None
    feature_profile: CosmeticProductFeatureProfile | None = None
    shopping_links: list[ShoppingLinkImport] = Field(default_factory=list, max_length=20)
    reference_prices: list[ReferencePriceImport] = Field(default_factory=list, max_length=20)

    @field_validator("source_url")
    @classmethod
    def require_https_product_source(cls, value: AnyUrl | None) -> AnyUrl | None:
        if value is not None:
            validate_public_https_url(str(value), "Product source URL")
        return value

    @model_validator(mode="after")
    def validate_product_provenance(self) -> ProductImport:
        if self.status == "published" and self.source_url is None:
            raise ValueError("Published products require a traceable HTTPS source URL.")
        if self.data_source == "synthetic":
            if self.status == "published":
                raise ValueError("Synthetic products cannot be published.")
            if self.source_url is not None or self.shopping_links or self.reference_prices:
                raise ValueError(
                    "Synthetic products cannot claim real source URLs, shopping links, or prices."
                )
            if self.feature_profile is not None:
                profile = self.feature_profile
                availability = profile.feature_availability.values()
                if (
                    profile.verification_status != "unverified"
                    or profile.last_verified_at is not None
                    or profile.representative_color.source not in {"unknown", "synthetic"}
                    or profile.representative_color.source_url is not None
                    or bool(profile.compatibility_attributes.documented_facial_feature_claims)
                    or any(
                        item.source not in {
                            "unknown",
                            "synthetic",
                            "proposed_rule",
                            "not_applicable",
                        }
                        or item.source_url is not None
                        or item.verified_at is not None
                        for item in availability
                    )
                ):
                    raise ValueError(
                        "Synthetic product features must remain explicitly unverified."
                    )
        elif self.feature_profile is not None:
            if any(
                item.source == "synthetic"
                for item in self.feature_profile.feature_availability.values()
            ) or self.feature_profile.representative_color.source == "synthetic":
                raise ValueError(
                    "Synthetic feature values cannot enter real product records."
                )
            if self.status == "published" and (
                self.feature_profile.verification_status == "unverified"
                or self.feature_profile.last_verified_at is None
            ):
                raise ValueError(
                    "Published product features require a verified source and timestamp."
                )
        if self.feature_profile is not None and self.shade is not None:
            shade_availability = self.feature_profile.feature_availability["shade_name"]
            if shade_availability.status != "available":
                raise ValueError(
                    "A supplied shade name requires an available feature source."
                )
        return self


class ProductAlternativeImport(CatalogModel):
    product_id: UUID
    alternative_product_id: UUID
    rationale: str = Field(min_length=1, max_length=500)
    source_url: AnyUrl

    @field_validator("source_url")
    @classmethod
    def require_https_alternative_source(cls, value: AnyUrl) -> AnyUrl:
        validate_public_https_url(str(value), "Product alternative source URL")
        return value

    @model_validator(mode="after")
    def validate_distinct_products(self) -> ProductAlternativeImport:
        if self.product_id == self.alternative_product_id:
            raise ValueError("A product cannot be its own alternative.")
        return self


class TutorialProductImport(CatalogModel):
    tutorial_id: UUID
    product_id: UUID
    relation: Literal["creator_confirmed", "editorial"]
    evidence_url: AnyUrl

    @field_validator("evidence_url")
    @classmethod
    def require_https_evidence_url(cls, value: AnyUrl) -> AnyUrl:
        validate_public_https_url(str(value), "Product evidence URL")
        return value


class CatalogImportPayload(CatalogModel):
    creators: list[CreatorImport] = Field(default_factory=list, max_length=500)
    tutorials: list[TutorialImport] = Field(default_factory=list, max_length=2000)
    products: list[ProductImport] = Field(default_factory=list, max_length=2000)
    tutorial_products: list[TutorialProductImport] = Field(
        default_factory=list,
        max_length=4000,
    )
    product_alternatives: list[ProductAlternativeImport] = Field(
        default_factory=list,
        max_length=4000,
    )

    @model_validator(mode="after")
    def validate_unique_ids(self) -> CatalogImportPayload:
        ids = (
            [item.id for item in self.creators]
            + [item.id for item in self.tutorials]
            + [item.id for item in self.products]
            + [
                link.id
                for product in self.products
                for link in product.shopping_links
            ]
        )
        if len(ids) != len(set(ids)):
            raise ValueError("Catalog IDs must be unique across imported records.")
        product_identities = [
            (
                product.brand.strip().lower(),
                product.name.strip().lower(),
                product.category,
                (product.shade or "").strip().lower(),
            )
            for product in self.products
        ]
        if len(product_identities) != len(set(product_identities)):
            raise ValueError(
                "Catalog import contains duplicate brand, name, category, and shade records."
            )
        tutorials = {item.id: item for item in self.tutorials}
        products = {item.id for item in self.products}
        product_ids = set(products)
        creators = {item.id: item for item in self.creators}
        for association in self.tutorial_products:
            tutorial = tutorials.get(association.tutorial_id)
            if tutorial is None or association.product_id not in products:
                raise ValueError(
                    "Tutorial-product links must reference records in this import."
                )
            creator = creators.get(tutorial.creator_id)
            if creator is None:
                raise ValueError(
                    "Product mentions require the related creator in this import."
                )
            if (
                association.relation == "creator_confirmed"
                and "product_mentions" not in creator.authorization.scopes
            ):
                raise ValueError(
                    "Creator-confirmed product mentions require matching authorization."
                )
        alternative_pairs: set[tuple[UUID, UUID]] = set()
        for alternative in self.product_alternatives:
            pair = (alternative.product_id, alternative.alternative_product_id)
            reverse_pair = (alternative.alternative_product_id, alternative.product_id)
            if (
                alternative.product_id not in product_ids
                or alternative.alternative_product_id not in product_ids
            ):
                raise ValueError(
                    "Product alternatives must reference products in this import."
                )
            if pair in alternative_pairs or reverse_pair in alternative_pairs:
                raise ValueError("Product alternative pairs must be unique.")
            alternative_pairs.add(pair)
        return self
