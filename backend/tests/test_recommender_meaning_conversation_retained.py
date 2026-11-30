"""Development replays preserve the original 28/60 fresh result unchanged."""
import pytest
from app.development.mixed_wardrobe import core,semantic_model
from app.development.recommender_language import evaluation
from tests.test_fashion_compatibility_v2 import scope,frozen
from tests.recommender_meaning_conversation_replay import BANK,CASES,run

LIMITED={'T16','T17','T18','T19','T20','T51'}

@pytest.fixture(scope='module')
def replayed():
    with pytest.MonkeyPatch.context() as patch:
        def forbidden(*a,**k):raise AssertionError('The one approved NLP batch has been consumed')
        patch.setattr(semantic_model,'load',forbidden);patch.setattr(semantic_model,'ready',forbidden)
        patch.setattr(core,'rows_from_catalog',lambda *_:frozen())
        result=run(scope());yield {r['id']:r for r in result['rows']}

@pytest.mark.parametrize('case',CASES,ids=[r['id'] for r in CASES])
def test_native_retained_turns_and_known_remaining_limits(case,replayed):
    r=replayed[case['id']];v=r['value'];assert not r['failure']
    if case['id'] in LIMITED:
        assert not r['evaluation']['exact'] and not v['selection_permitted']
        assert set(r['evaluation']['errors'])=={'occasion','disposition'}
        assert any(q['kind']=='implementation_limit' for q in v['issues'])
        assert evaluation.group_signature(evaluation.conditions(v))==evaluation.group_signature(case['expected']['hard_groups'])
        assert evaluation.group_signature(evaluation.wishes(v),wishes=True)==evaluation.group_signature(case['expected']['wish_groups'],wishes=True)
    else:
        assert r['evaluation']['exact'],(r['evaluation'],v.get('issues'))
    assert r['evaluation']['permission_safe']
    if case['parent']:assert r['functional']['parent_preserved']

def test_original_fresh_grades_are_not_replaced_by_corrected_replay():
    assert sum(c['original_evaluation']['exact'] for c in CASES)==28
    assert BANK['original_results_sha256']=='b505bb643c1f696f9cf53f733b0c45e86c4e257563de193ef0babd949edaee11'

def test_optional_complement_is_not_hardened(replayed):
    v=replayed['T17']['value']
    assert not any(p['attribute']=='pattern' for g in evaluation.conditions(v) for p in g['conditions'])
    assert any(p['values']==['plain'] for w in evaluation.wishes(v) for p in w['predicates'])

def test_historical_wish_is_preserved_with_its_explicit_supersession(replayed):
    v=replayed['T48']['value'];retired=v['document']['superseded_optional_wishes']
    assert retired and retired[-1]['source']['raw']==v['raw']
    assert any(p['values']==['white'] for p in retired[-1]['wish']['predicates'])
    assert not any(p['values']==['white'] for w in evaluation.wishes(v) for p in w['predicates'])
    assert any(w['negative'] and any(p['values']==['floral'] for p in w['predicates']) for w in evaluation.wishes(v))

def test_local_garment_reference_beats_older_conversation_focus(replayed):
    groups=evaluation.conditions(replayed['T23']['value'])
    assert any(g['role']=='upper' and any(p['values']==['plain'] for p in g['conditions']) for g in groups)
    assert not any(g['role']=='lower' and any(p['attribute']=='pattern' for p in g['conditions']) for g in groups)

def test_pending_alternative_is_understood_but_never_executed(replayed):
    r=replayed['T20']
    assert r['functional']['alternative_requested'] and r['functional']['result'] is None

def test_existing_source_conditions_survive_role_and_occasion_changes(replayed):
    for before,after in [('T01','T02'),('T27','T28'),('T41','T42'),('T44','T45')]:
        a=replayed[before]['value'];b=replayed[after]['value']
        assert evaluation.group_signature(evaluation.conditions(a))==evaluation.group_signature(evaluation.conditions(b))

@pytest.mark.parametrize('root,reply_id',[('T16','T45'),('T51','S17')])
def test_exposed_recombined_clarification_recovers_only_the_unresolved_context(root,reply_id,monkeypatch):
    # These genuine retained utterances were observed in different conversations.
    # Recombining them is a development test, never fresh validation evidence.
    from app.development.recommender_language import meaning_dialogue
    from tests.recommender_meaning_conversation_replay import BY_ID,documents
    from tests import recommender_meaning_independent_replay as previous
    def forbidden(*a,**k):raise AssertionError('No new model inference')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    s=meaning_dialogue.Conversation();r=BY_ID[root]
    parent=s.open(r['raw'],documents()[root],evidence=r['evidence'],owner='owner',wearer='wearer',catalog=scope())
    assert not parent['understanding']['selection_permitted']
    if reply_id in BY_ID:reply=BY_ID[reply_id];doc=documents()[reply_id]
    else:reply=previous.BY_ID[reply_id];doc=previous.documents()[reply_id]
    child=s.submit(parent['id'],reply['raw'],doc,evidence=reply['evidence'],owner='owner',wearer='wearer',revision=parent['revision'],catalog=scope())
    assert child['understanding']['selection_permitted'],child
    assert evaluation.group_signature(evaluation.conditions(parent['understanding']))==evaluation.group_signature(evaluation.conditions(child['understanding']))
    assert s.view(parent['id'])==parent

def test_pending_alternative_survives_the_later_context_clarification(monkeypatch):
    from app.development.recommender_language import meaning_dialogue
    from tests.recommender_meaning_conversation_replay import BY_ID,documents
    from app.domain.value_objects.attribute_conditions import digest
    def forbidden(*a,**k):raise AssertionError('No new model execution')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    s=meaning_dialogue.Conversation();v=None
    for ident in ['T16','T17','T18','T19','T20','T45']:
        r=BY_ID[ident]
        if v is None:v=s.open(r['raw'],documents()[ident],evidence=r['evidence'],owner='owner',wearer='wearer',catalog=scope())
        else:v=s.submit(v['id'],r['raw'],documents()[ident],evidence=r['evidence'],owner='owner',wearer='wearer',revision=v['revision'],catalog=scope())
        if ident=='T20':assert v['alternative_requested'] and not v['understanding']['selection_permitted']
    assert v['understanding']['selection_permitted'] and v['alternative_requested']
    assert v['understanding']['alternative_request_source']['source_sha256']==digest(BY_ID['T20']['raw'])
    assert s.states[v['id']]['deferred_alternative'] is None
