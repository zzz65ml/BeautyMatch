import pytest
from pydantic import ValidationError

from app.recommendations.taxonomy import ACTIVE_STYLES, TagEvidence, tag_compatibility, TutorialAnnotations
from app.recommendations.config import load_matching_config
from app.recommendations.engine import makeup_style_similarity, rank_recommendations
from app.recommendations.api_schemas import RecommendationMatchRequest
from app.recommendations.synthetic_dataset import load_synthetic_dataset, recommendation_candidates
from app.recommendations.profile_adapter import adapt_profile
from dataclasses import replace


def evidence(tag="preference:everyday", supported=True, status="approved"):
    return TagEvidence(tag=tag, supported=supported, evidence_kind="manual_preference", source_reference="Reviewer observation", review_status=status)


def test_six_styles_matrix_and_historical_labels():
    config = load_matching_config()
    assert config.styles.supported == ACTIVE_STYLES
    for left in ACTIVE_STYLES:
        assert makeup_style_similarity(left, [left]) == 1
        for right in ACTIVE_STYLES:
            value = config.styles.compatibility[left][right]
            assert 0 <= value <= 1
            assert value == config.styles.compatibility[right][left]
    assert makeup_style_similarity("natural", ["neutral", "party"]) is None
    assert makeup_style_similarity("natural", ["party", "clean_girl"]) == .9
    assert makeup_style_similarity("natural", ["cute", "clean_girl"]) == .9
    for style in ("neutral", "party", "unsupported"):
        with pytest.raises(ValidationError):
            RecommendationMatchRequest(analysis_id="00000000-0000-0000-0000-000000000001", selected_style=style)


def test_tag_missing_negative_pending_and_no_tags():
    assert tag_compatibility([], []) == (None, 0)
    assert tag_compatibility(["preference:everyday"], []) == (None, 0)
    assert tag_compatibility(["preference:everyday"], [evidence(status="pending")]) == (None, 0)
    assert tag_compatibility(["preference:everyday"], [evidence(supported=False)]) == (0, 1)
    assert tag_compatibility(["preference:everyday", "preference:no_foundation"], [evidence()]) == (1, .5)
    score, coverage = tag_compatibility(["preference:everyday", "preference:no_foundation", "preference:warm_tone"], [evidence()])
    assert score is None and coverage == pytest.approx(1/3)
    with pytest.raises(ValueError):
        tag_compatibility(["unknown"], [])
    with pytest.raises(ValueError):
        tag_compatibility(["preference:everyday"], [evidence(), evidence(supported=False)])


def test_weighting_and_legacy_exclusion():
    dataset = load_synthetic_dataset()
    user = adapt_profile(dataset.creators[0].profile)
    candidate = recommendation_candidates(dataset)[0]
    candidate = replace(candidate, makeup_style_tags=("natural",), optional_tag_evidence=(evidence(supported=False),))
    plain = rank_recommendations(user, [candidate], "natural").recommendations[0]
    tagged = rank_recommendations(user, [candidate], "natural", optional_tags=["preference:everyday"]).recommendations[0]
    assert plain.makeup_style_similarity == 1
    assert tagged.makeup_style_similarity == .8
    assert tagged.overall_matching_score == pytest.approx(.7 * tagged.facial_feature_similarity + .24)
    assert tagged.facial_feature_similarity == plain.facial_feature_similarity
    assert not rank_recommendations(user, [replace(candidate, makeup_style_tags=("neutral",))], "natural").recommendations


def test_review_requires_evidence():
    with pytest.raises(ValidationError):
        TutorialAnnotations(primary_style="cute", review_status="approved")


@pytest.mark.parametrize("mutation", ["asymmetric", "diagonal", "range", "missing"])
def test_invalid_style_matrix_is_rejected(mutation):
    from app.recommendations.config import MatchingConfig
    data = load_matching_config().model_dump()
    if mutation == "asymmetric":
        data["styles"]["compatibility"]["natural"]["cute"] = .2
    elif mutation == "diagonal":
        data["styles"]["compatibility"]["natural"]["natural"] = .9
    elif mutation == "range":
        data["styles"]["compatibility"]["natural"]["cute"] = 1.2
    else:
        del data["styles"]["compatibility"]["natural"]
    with pytest.raises(ValidationError):
        MatchingConfig.model_validate(data)


def test_frontend_and_backend_share_style_and_tag_ids():
    from pathlib import Path
    from typing import get_args
    from app.recommendations.taxonomy import OptionalTag
    source = (Path(__file__).parents[2] / "frontend/src/lib/makeup-taxonomy.ts").read_text(encoding="utf-8")
    for tag in get_args(OptionalTag):
        assert f'"{tag}"' in source
    for style in ACTIVE_STYLES:
        assert f'"{style}"' in source
    with pytest.raises(ValidationError):
        RecommendationMatchRequest(analysis_id="00000000-0000-0000-0000-000000000001", selected_style="cute", optional_tags=["cool_tone"])


def test_product_tags_and_new_categories():
    from app.catalog.cosmetic_features import CosmeticProductFeatureProfile, CosmeticCategory
    from pydantic import TypeAdapter
    for category in ("lip_tint", "lip_liner", "eyeliner"):
        assert TypeAdapter(CosmeticCategory).validate_python(category) == category
    with pytest.raises(ValidationError):
        CosmeticProductFeatureProfile(optional_tag_evidence=[evidence().model_copy(update={"evidence_kind": "observed_technique"})])


@pytest.mark.parametrize("postgres", [False, True])
def test_reviewed_annotations_round_trip_without_reclassifying_history(postgres):
    import os
    from sqlalchemy import select
    from app.main import create_app
    from app.storage import dispose_session_factory
    from app.catalog.models import Tutorial, TutorialMakeupStyle
    from app.catalog.candidate_adapter import creator_submitted_tutorial_candidates
    from app.catalog.importing import import_catalog_payload
    from test_creator_profile_matching import _creator_tutorial_payload, _profile_json
    url = os.getenv("TEST_DATABASE_URL") if postgres else "sqlite:///:memory:"
    if not url:
        pytest.skip("PostgreSQL URL is not configured")
    app = create_app(database_url=url)
    factory = app.state.session_factory
    payload = _creator_tutorial_payload(profile=_profile_json())
    tutorial = payload.tutorials[0]
    tutorial.makeup_style_tags = ["clean_girl", "party"]
    tutorial.annotations = TutorialAnnotations(primary_style="clean_girl", source_reference="Direct review", review_status="approved", tags=[evidence()])
    try:
        # A rolled-back transaction leaves real catalog records untouched.
        with factory() as session:
            import_catalog_payload(session, payload)
            session.flush()
            stored = session.get(Tutorial, str(tutorial.id))
            assert stored.annotations_json["primary_style"] == "clean_girl"
            styles = session.scalars(select(TutorialMakeupStyle.style_key).where(TutorialMakeupStyle.tutorial_id == str(tutorial.id))).all()
            assert set(styles) == {"clean_girl", "party"}
            candidates = [c for c in creator_submitted_tutorial_candidates(session) if c.tutorial_id == str(tutorial.id)]
            assert candidates[0].optional_tag_evidence[0].supported
            stored.annotations_json = {**stored.annotations_json, "review_status": "pending"}
            session.flush()
            assert not [c for c in creator_submitted_tutorial_candidates(session) if c.tutorial_id == str(tutorial.id)]
            session.rollback()
    finally:
        dispose_session_factory(factory)
