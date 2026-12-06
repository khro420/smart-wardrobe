"""Four synthetic wardrobe controls, using retained actual dependency evidence."""
from dataclasses import replace
from fractions import Fraction
import json
import pytest
from tests.test_recommender_quality import frozen,scope,personal
from tests.test_shared_occasion_policy import install
from app.development.mixed_wardrobe import core,context_selection,semantic_category_consolidated as language
from app.application.recommendation.quality_policy import QualityFashion,QualityRanking
from app.application.recommendation.decision_score_codec import score_from_json


@pytest.mark.parametrize('upper,lower,eligible',[
    ('sporty','sporty',True),('sporty','casual',False),
    ('casual','sporty',False),('casual','casual',False)])
def test_sports_both_base_garments_must_have_supported_sporty_evidence(monkeypatch,upper,lower,eligible):
    install(monkeypatch);original=(frozen()[0],frozen()[2])
    rows=tuple(replace(r,snapshot=replace(r.snapshot,style_tags=(style,)),declaration={**r.declaration,'style':[style]}) for r,style in zip(original,(upper,lower)))
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:rows)
    raw="I'm going to play volleyball."
    proposal=language.propose(raw)
    result=context_selection.select(scope(),raw,'wearer',_fashion=QualityFashion,_quality=QualityRanking(personal()),
        _interpret=lambda text:language.document(text,proposal))
    assert (result['status']=='Selected') is eligible
    if eligible:
        score=score_from_json(json.dumps(result['selected']['score']))
        assert score.request_match.contribution==Fraction(1)
