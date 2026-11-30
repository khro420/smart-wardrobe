"""CPU-only ranking/eligibility controls, not human fashion validation."""
import copy
from dataclasses import replace
from types import SimpleNamespace
import pytest
from tests.recommender_comprehensive_controls import CASES, wardrobe, diverse_wardrobe, select
from app.development.mixed_wardrobe import core
from app.application.recommendation.compact_exhaustive_scorer import CompactExhaustiveScorer
from app.application.recommendation.garment_retrieval_service import GarmentRetrievalService, WardrobeCapacityExceeded


@pytest.mark.parametrize('name,raw,contextual', CASES)
def test_full_scores_and_decisions_agree_without_obsolete_prepass(monkeypatch,name,raw,contextual):
    monkeypatch.setattr(core, 'rows_from_catalog', lambda *_: wardrobe())
    reference = select(raw, contextual)
    def obsolete(*args, **kwargs):
        raise AssertionError('Fashion v2 must not rank the obsolete C1 universe')
    monkeypatch.setattr(CompactExhaustiveScorer, 'rank', obsolete)
    assert select(raw, contextual, 'compact_exhaustive') == reference
    assert select(raw, contextual, independent=True) == reference


def test_owner_availability_unknown_structure_and_duplicate_integrity():
    rows = [r.snapshot for r in wardrobe()]
    def retrieve(values):
        return GarmentRetrievalService(SimpleNamespace(get_confirmed_available_garments=lambda _: values)).retrieve('owner')
    foreign = replace(rows[0], garment_id='foreign',user_id='someone-else')
    archived = replace(rows[1], garment_id='archived',status='archived')
    unmapped = replace(rows[2], garment_id='unmapped', category='invented')
    result = retrieve([*rows, foreign, archived, unmapped, rows[0]])
    assert tuple(r.garment_id for r in result.garments) == tuple(sorted(r.garment_id for r in rows))
    assert {r.reason for r in result.exclusions} == {'ownership_or_availability_mismatch','unsupported_category'}
    with pytest.raises(ValueError,match='Conflicting snapshots'):
        retrieve([*rows,replace(rows[0], primary_colour='purple')])
    # Optional missing facts do not destroy an otherwise valid outfit structure.
    assert retrieve([replace(r,primary_colour=None,style_tags=None) for r in rows]).garments


def test_capacity_refuses_without_silently_truncating():
    query=SimpleNamespace(get_confirmed_available_garments=lambda _:tuple(r.snapshot for r in wardrobe(200)))
    with pytest.raises(WardrobeCapacityExceeded):GarmentRetrievalService(query).retrieve('owner')


def test_unknown_material_is_not_guessed_from_names(monkeypatch):
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:wardrobe())
    result=select('I need a cotton shirt.')
    assert result['status']=='InsufficientEvidence' and result['mandatory']['unknown']>0


def test_exact_continuation_excludes_base_without_relaxing_requirement(monkeypatch):
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:wardrobe(16))
    first=select('I need black trousers.')
    base=tuple(tuple(x) for x in first['selected']['key'] if x[0]!='outerwear')
    next_result=select('I need black trousers.',seen=(base,))
    assert next_result['status']=='Selected'
    assert tuple(tuple(x) for x in next_result['selected']['key'] if x[0]!='outerwear')!=base
    assert all(i['attributes']['primary_colour']=='black' for i in next_result['items'] if i['role']=='lower')


def test_invalid_engine_is_never_an_implicit_fallback(monkeypatch):
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:wardrobe())
    with pytest.raises(ValueError,match='Unsupported'):select('Recommend an outfit.',engine='unknown')


@pytest.mark.parametrize('raw,names',[
    ('I need a sporty shirt and sporty shorts.',{'Green sporty shirt','Black sporty shorts'}),
    ('I need a classic shirt and sporty trousers.',{'White classic shirt','Red sporty trousers'}),
    ('I need a casual shirt and casual trousers.',{'Blue casual shirt','Blue casual trousers'}),
])
def test_explicit_scoped_styles_outrank_general_compatibility_conventions(monkeypatch,raw,names):
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:diverse_wardrobe())
    first=select(raw)
    assert first['status']=='Selected' and {i['name'] for i in first['items']}==names
    assert first==select(raw,engine='compact_exhaustive')==select(raw,independent=True)


def test_colour_on_another_garment_is_not_evidence_for_requested_shirt(monkeypatch):
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:diverse_wardrobe())
    assert select('I need a red shirt.')['status']=='NoMatchingCandidates'


def test_incomplete_wardrobe_cannot_be_filled_with_invented_garments(monkeypatch):
    rows=tuple(r for r in wardrobe() if r.snapshot.structural_role=='top')
    assert rows
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:rows)
    result=select('Recommend an outfit.')
    assert result['status']=='NoMatchingCandidates' and result['mandatory']['examined']==0
