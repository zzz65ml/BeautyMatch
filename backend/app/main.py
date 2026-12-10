from __future__ import annotations

from decimal import Decimal
import os
import secrets
from uuid import UUID
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
import cv2
import numpy as np

from app.analysis.errors import AnalysisError
from app.analysis.features import migrate_profile_data, refresh_profile_derived_data
from app.analysis.landmarks import MediaPipeLandmarker
from app.analysis.image import MAX_UPLOAD_BYTES
from app.analysis.schemas import (
    AnalysisDocument,
    AnalysisResult,
    FacialFeatureProfile,
    ImageValidationResult,
    UserCorrections,
)
from app.analysis.service import FacialAnalysisService, LandmarkDetector
from app.catalog.candidate_adapter import creator_submitted_tutorial_candidates
from app.catalog.schemas import (
    CreatorCatalogResponse,
    MakeupStyleKey,
    ProductCatalogResponse,
    ProductCategory,
    SupportedCurrency,
    TutorialCatalogResponse,
)
from app.catalog.service import list_creators, list_products, list_tutorials
from app.recommendations.api_schemas import (
    DemoCandidatesResponse,
    DemoTutorial,
    MakeupStylesResponse,
    RecommendationMatchRequest,
    RecommendationMatchResponse,
    RecommendationResponse,
)
from app.recommendations.config import load_matching_config
from app.recommendations.engine import rank_recommendations
from app.recommendations.profile_adapter import ProfileAdapterError, adapt_profile
from app.recommendations.synthetic_dataset import (
    get_default_synthetic_dataset,
    recommendation_candidates,
)
from app.storage import (
    FacialAnalysisRecord,
    dispose_session_factory,
    get_session_factory,
)
from app.upload_limits import UploadSizeLimitMiddleware


UPLOAD_MULTIPART_OVERHEAD = 256 * 1024


def _session_secret() -> str:
    secret = os.getenv("SESSION_SECRET")
    if secret:
        return secret
    if os.getenv("APP_ENV", "development").lower() == "production":
        raise RuntimeError("SESSION_SECRET must be configured in production.")
    return secrets.token_urlsafe(32)


def create_app(
    database_url: str | None = None,
    detector: LandmarkDetector | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        try:
            yield
        finally:
            try:
                application.state.analysis_service.close()
            finally:
                dispose_session_factory(application.state.session_factory)

    application = FastAPI(
        title="BeautyMatch API",
        description=(
            "Consent-based, makeup-relevant facial feature analysis. "
            "No identity recognition, attractiveness scoring, or seasonal color typing."
        ),
        version="0.2.0",
        lifespan=lifespan,
    )
    application.state.session_factory = get_session_factory(database_url)
    application.state.analysis_service = FacialAnalysisService(
        detector or MediaPipeLandmarker()
    )
    application.add_middleware(
        SessionMiddleware,
        secret_key=_session_secret(),
        session_cookie="beautymatch_analysis_session",
        max_age=60 * 60 * 24 * 7,
        same_site="lax",
        https_only=os.getenv("APP_ENV", "development").lower() == "production",
    )
    allowed_origins = [
        origin.strip()
        for origin in os.getenv(
            "FRONTEND_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    ]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    application.add_middleware(
        UploadSizeLimitMiddleware,
        max_body_bytes=MAX_UPLOAD_BYTES + UPLOAD_MULTIPART_OVERHEAD,
        protected_paths={
            "/api/v1/analysis/validate",
            "/api/v1/analysis/face",
        },
    )

    @application.exception_handler(AnalysisError)
    async def analysis_error_handler(
        request: Request,
        exc: AnalysisError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @application.exception_handler(HTTPException)
    async def http_error_handler(
        request: Request,
        exc: HTTPException,
    ) -> JSONResponse:
        code = {
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            422: "validation_error",
        }.get(exc.status_code, "request_error")
        message = exc.detail if isinstance(exc.detail, str) else "Request could not be completed."
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": code, "message": message}},
            headers=exc.headers,
        )

    @application.exception_handler(RequestValidationError)
    async def request_validation_error_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "The request is missing or contains invalid fields.",
                }
            },
        )

    @application.get("/api/v1/health", tags=["health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    @application.post(
        "/api/v1/analysis/validate",
        response_model=ImageValidationResult,
        tags=["analysis"],
        responses={400: {}, 413: {}, 415: {}, 422: {}, 503: {}},
    )
    async def validate_image(
        response: Response,
        file: UploadFile = File(...),
        consent: bool = Form(...),
    ) -> ImageValidationResult:
        if not consent:
            raise HTTPException(
                status_code=400,
                detail="Explicit consent is required before processing this selfie.",
            )
        try:
            payload = await file.read(MAX_UPLOAD_BYTES + 1)
            result = await run_in_threadpool(
                application.state.analysis_service.validate,
                payload,
                file.filename,
                file.content_type,
            )
        finally:
            await file.close()
        response.headers["Cache-Control"] = "no-store"
        return result

    @application.post(
        "/api/v1/analysis/face",
        response_model=AnalysisResult,
        tags=["analysis"],
        responses={400: {}, 413: {}, 415: {}, 422: {}, 503: {}},
    )
    async def analyze_face(
        request: Request,
        response: Response,
        file: UploadFile = File(...),
        consent: bool = Form(...),
    ) -> AnalysisResult:
        if not consent:
            raise HTTPException(
                status_code=400,
                detail="Explicit consent is required before processing this selfie.",
            )
        try:
            payload = await file.read(MAX_UPLOAD_BYTES + 1)
            _, result = await run_in_threadpool(
                application.state.analysis_service.analyze,
                payload,
                file.filename,
                file.content_type,
            )
        finally:
            await file.close()

        owner_id = _get_or_create_owner_id(request, create=True)
        session_factory: sessionmaker[Session] = application.state.session_factory
        with session_factory() as session:
            record = FacialAnalysisRecord(
                id=result.id,
                owner_session_id=owner_id,
                created_at=result.created_at,
                profile_json=result.profile.model_dump(mode="json"),
                corrections_json={},
            )
            session.add(record)
            session.commit()
        response.headers["Cache-Control"] = "no-store"
        return result

    @application.get(
        "/api/v1/analysis/{analysis_id}",
        response_model=AnalysisDocument,
        tags=["analysis"],
        responses={401: {}, 404: {}},
    )
    def get_analysis(
        request: Request,
        response: Response,
        analysis_id: UUID,
    ) -> AnalysisDocument:
        owner_id = _get_or_create_owner_id(request, create=False)
        session_factory: sessionmaker[Session] = application.state.session_factory
        with session_factory() as session:
            record = _get_owned_record(session, str(analysis_id), owner_id)
            profile = migrate_profile_data(record.profile_json)
            profile_data = profile.model_dump(mode="json")
            if record.profile_json != profile_data:
                record.profile_json = profile_data
                session.commit()
            response.headers["Cache-Control"] = "no-store"
            return AnalysisDocument(
                id=record.id,
                created_at=record.created_at,
                profile=profile,
            )

    @application.patch(
        "/api/v1/analysis/{analysis_id}",
        response_model=AnalysisDocument,
        tags=["analysis"],
        responses={401: {}, 404: {}, 422: {}},
    )
    def correct_analysis(
        request: Request,
        response: Response,
        analysis_id: UUID,
        changes: UserCorrections,
    ) -> AnalysisDocument:
        owner_id = _get_or_create_owner_id(request, create=False)
        session_factory: sessionmaker[Session] = application.state.session_factory
        with session_factory() as session:
            record = _get_owned_record(session, str(analysis_id), owner_id)
            merged = {**record.corrections_json, **changes.corrections}
            profile = migrate_profile_data(record.profile_json)
            profile_data = profile.model_dump(mode="json")
            profile_data["user_corrected_features"] = merged
            _apply_profile_corrections(profile_data, changes.corrections)
            profile = FacialFeatureProfile.model_validate(profile_data)
            refresh_profile_derived_data(profile)
            profile_data = profile.model_dump(mode="json")
            record.corrections_json = merged
            record.profile_json = profile_data
            session.commit()
            session.refresh(record)
            response.headers["Cache-Control"] = "no-store"
            return AnalysisDocument(
                id=record.id,
                created_at=record.created_at,
                profile=profile,
            )

    @application.delete(
        "/api/v1/analysis/{analysis_id}",
        status_code=204,
        tags=["analysis"],
        responses={401: {}, 404: {}},
    )
    def delete_analysis(request: Request, analysis_id: UUID) -> Response:
        owner_id = _get_or_create_owner_id(request, create=False)
        session_factory: sessionmaker[Session] = application.state.session_factory
        with session_factory() as session:
            record = _get_owned_record(session, str(analysis_id), owner_id)
            session.delete(record)
            session.commit()
        return Response(status_code=204, headers={"Cache-Control": "no-store"})

    @application.get(
        "/api/v1/recommendations/styles",
        response_model=MakeupStylesResponse,
        tags=["recommendations"],
    )
    def get_recommendation_styles() -> MakeupStylesResponse:
        config = load_matching_config()
        return MakeupStylesResponse(
            config_version=config.config_version,
            styles=list(config.styles.supported),
        )

    @application.get(
        "/api/v1/recommendations/demo-candidates",
        response_model=DemoCandidatesResponse,
        tags=["recommendations"],
    )
    def get_demo_candidates() -> DemoCandidatesResponse:
        dataset = get_default_synthetic_dataset()
        creators = {
            creator.creator_id: creator.display_name
            for creator in dataset.creators
        }
        tutorials = [
            DemoTutorial(
                tutorial_id=tutorial.tutorial_id,
                creator_id=tutorial.creator_id,
                creator_display_name=creators[tutorial.creator_id],
                title=tutorial.title,
                makeup_style_tags=list(tutorial.makeup_style_tags),
                data_source=tutorial.data_source,
                is_synthetic=tutorial.is_synthetic,
            )
            for tutorial in dataset.tutorials
        ]
        return DemoCandidatesResponse(
            dataset_version=dataset.version,
            data_source="synthetic",
            creator_count=len(dataset.creators),
            tutorial_count=len(tutorials),
            tutorials=tutorials,
        )

    @application.post(
        "/api/v1/recommendations/match",
        response_model=RecommendationMatchResponse,
        tags=["recommendations"],
        responses={401: {}, 404: {}, 422: {}},
    )
    def match_recommendations(
        request: Request,
        response: Response,
        match_request: RecommendationMatchRequest,
    ) -> RecommendationMatchResponse:
        owner_id = _get_or_create_owner_id(request, create=False)
        session_factory: sessionmaker[Session] = application.state.session_factory
        with session_factory() as session:
            record = _get_owned_record(
                session,
                str(match_request.analysis_id),
                owner_id,
            )
            profile = migrate_profile_data(record.profile_json)
            try:
                adapted_profile = adapt_profile(profile)
            except ProfileAdapterError as exc:
                raise HTTPException(
                    status_code=422,
                    detail="Stored facial profile cannot be used for matching.",
                ) from exc
            if match_request.candidate_mode == "creator_submitted":
                try:
                    candidates = creator_submitted_tutorial_candidates(session)
                except ProfileAdapterError as exc:
                    raise HTTPException(
                        status_code=500,
                        detail="A stored creator profile failed schema validation.",
                    ) from exc
            else:
                dataset = get_default_synthetic_dataset()
                candidates = recommendation_candidates(dataset)
        batch = rank_recommendations(
            adapted_profile,
            candidates,
            match_request.selected_style,
            candidate_mode=match_request.candidate_mode,
        )
        response.headers["Cache-Control"] = "no-store"
        return RecommendationMatchResponse(
            analysis_id=match_request.analysis_id,
            profile_schema_version=adapted_profile.schema_version,
            selected_style=batch.selected_style,
            candidate_mode=match_request.candidate_mode,
            config_version=batch.config_version,
            eligible_candidate_count=batch.eligible_candidate_count,
            excluded_candidates=batch.excluded_candidates,
            recommendations=[
                RecommendationResponse.model_validate(
                    recommendation,
                    from_attributes=True,
                )
                for recommendation in batch.recommendations
            ],
        )

    @application.get(
        "/api/v1/catalog/creators",
        response_model=CreatorCatalogResponse,
        tags=["catalog"],
    )
    def get_catalog_creators(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        locale: str | None = Query(default=None, min_length=2, max_length=12),
    ) -> CreatorCatalogResponse:
        with application.state.session_factory() as session:
            return list_creators(session, limit, offset, locale)

    @application.get(
        "/api/v1/catalog/tutorials",
        response_model=TutorialCatalogResponse,
        tags=["catalog"],
    )
    def get_catalog_tutorials(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        locale: str | None = Query(default=None, min_length=2, max_length=12),
        makeup_style: MakeupStyleKey | None = None,
    ) -> TutorialCatalogResponse:
        with application.state.session_factory() as session:
            return list_tutorials(session, limit, offset, locale, makeup_style)

    @application.get(
        "/api/v1/catalog/products",
        response_model=ProductCatalogResponse,
        tags=["catalog"],
    )
    def get_catalog_products(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        locale: str | None = Query(default=None, min_length=2, max_length=12),
        category: ProductCategory | None = None,
        max_price: Decimal | None = Query(default=None, gt=0),
        currency: SupportedCurrency | None = None,
    ) -> ProductCatalogResponse:
        if (max_price is None) != (currency is None):
            raise HTTPException(
                status_code=422,
                detail="A maximum price and its ISO currency must be supplied together.",
            )
        with application.state.session_factory() as session:
            return list_products(
                session,
                limit,
                offset,
                locale,
                category,
                max_price,
                currency,
            )

    return application


def _get_or_create_owner_id(request: Request, create: bool) -> str:
    owner_id = request.session.get("analysis_owner_id")
    if owner_id is None and create:
        owner_id = str(UUID(bytes=secrets.token_bytes(16), version=4))
        request.session["analysis_owner_id"] = owner_id
    if owner_id is None:
        raise HTTPException(
            status_code=401,
            detail="Analysis belongs to a different or expired browser session.",
        )
    return str(owner_id)


def _get_owned_record(
    session: Session,
    analysis_id: str,
    owner_id: str,
) -> FacialAnalysisRecord:
    record = session.scalar(
        select(FacialAnalysisRecord).where(
            FacialAnalysisRecord.id == analysis_id,
            FacialAnalysisRecord.owner_session_id == owner_id,
        )
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis was not found.")
    return record


def _apply_profile_corrections(
    profile: dict[str, object],
    corrections: dict[str, str],
) -> None:
    categories = dict(profile["categories"])
    for key in (
        "face_shape",
        "left_eye_opening",
        "right_eye_opening",
        "left_eyelid_type",
        "right_eyelid_type",
    ):
        if key in corrections:
            categories[key] = corrections[key]
    profile["categories"] = categories

    colors = dict(profile["colors"])
    for key, target in (("skin_color_hex", "skin"), ("eye_color_hex", "eyes")):
        if key not in corrections:
            continue
        hex_value = corrections[key].lstrip("#")
        rgb = [int(hex_value[index : index + 2], 16) for index in (0, 2, 4)]
        lab_pixel = cv2.cvtColor(
            np.asarray([[rgb]], dtype=np.float32) / 255,
            cv2.COLOR_RGB2LAB,
        )[0, 0]
        colors[target] = {
            "status": "user_corrected",
            "rgb": rgb,
            "hex": f"#{hex_value.upper()}",
            "lab": [
                round(float(lab_pixel[0]), 2),
                round(float(lab_pixel[1]), 2),
                round(float(lab_pixel[2]), 2),
            ],
            "category": "user_selected",
            "quality": None,
            "source": "manual",
            "reliability": "not_assessed",
            "note": "User-corrected color; no image-derived reliability score is assigned.",
        }
    if "hair_color" in corrections:
        colors["hair"] = {
            "status": "user_corrected",
            "rgb": None,
            "hex": None,
            "lab": None,
            "category": corrections["hair_color"],
            "quality": None,
            "source": "manual",
            "reliability": "not_assessed",
            "note": "Hair color was selected manually by the user.",
        }
    profile["colors"] = colors


app = create_app()
