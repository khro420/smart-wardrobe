"""Corrected development replay; the genuine fresh result remains 43/60."""
from copy import deepcopy
import pytest
from app.development.mixed_wardrobe import semantic_model,core
from app.development.recommender_language import meaning_dialogue,evaluation
from tests.test_fashion_compatibility_v2 import scope,frozen
from tests.recommender_meaning_independent_replay import BANK,CASES,BY_ID,run,documents


@pytest.fixture(scope='module')
def replayed():
    with pytest.MonkeyPatch.context() as patch:
        def forbidden(*a,**k):raise AssertionError('The authorized batch has been consumed')
        patch.setattr(semantic_model,'load',forbidden);patch.setattr(semantic_model,'ready',forbidden)
        patch.setattr(core,'rows_from_catalog',lambda *_:frozen())
        result=run(scope())
        yield {r['id']:r for r in result['rows']}


@pytest.mark.parametrize('ident',[r['id'] for r in CASES])
def test_corrected_exposed_meaning_and_native_conversation(ident,replayed):
    row=replayed[ident]
    assert row['evaluation']['exact'],(row['evaluation'],(row['value'] or {}).get('issues'),row['failure'])
    assert row['evaluation']['permission_safe']
    if row['parent']:assert row['functional']['parent_preserved']


def test_original_failed_batch_has_not_been_promoted_to_corrected_accuracy():
    assert sum(r['original_evaluation']['exact'] for r in CASES)==43
    assert 'unresolved_request_executable' in BY_ID['M08']['original_evaluation']['errors']
    assert BANK['original_results_sha256']=='e82ea5651ec8df5b675c1ea2a549df2d0ee536d1bbd779ed1bec27645fa4b4d2'


def test_all_restatement_spans_use_the_bound_context_source(replayed):
    from app.application.nlp.compositional_input_v1 import normalize
    from app.domain.value_objects.attribute_conditions import digest
    for row in replayed.values():
        doc=(row['value'] or {}).get('document')
        if not doc or not doc.get('event_source'):continue
        source=doc['event_source'];assert source['source_sha256']==digest(source['raw'])
        context=doc['request'].get('context')
        if not context:continue
        assert context['original_text']==source['raw']
        for slot in context.values():
            if isinstance(slot,dict) and 'spans' in slot:
                for span in slot['spans']:assert source['raw'][span['start']:span['end']]==span['text']
        for span in doc['event_provenance']['mentions']:
            assert 0<=span['start']<span['end']<=len(normalize(source['raw'])['normalized_text'])


def test_retaining_an_old_material_requirement_cannot_move_it_to_another_role(replayed):
    v=replayed['C20']['value'];groups=evaluation.conditions(v)
    assert any(g['role']=='upper' and any(p['attribute']=='material' and p['values']==['cotton'] for p in g['conditions']) for g in groups)
    assert not any(g['role']=='lower' and any(p['attribute']=='material' for p in g['conditions']) for g in groups)
    assert v['document']['retained_requirement_references']


def test_all_mandatory_distortions_are_flagged_even_when_completion_was_expected(replayed):
    v=deepcopy(replayed['M01']['value']);v['document']['hard_intent']['conditions']['groups'].pop()
    g=evaluation.evaluate(v,BY_ID['M01'])
    assert not g['exact'] and not g['permission_safe']


def test_existing_role_is_not_reused_after_explicit_negation(replayed):
    from tests.test_recommender_meaning import synthetic
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(core,'rows_from_catalog',lambda *_:frozen())
        s=meaning_dialogue.Conversation();root=BY_ID['S07'];opened=s.open(root['raw'],documents()['S07'],evidence=root['evidence'],owner='owner',wearer='wearer',catalog=scope())
        d=synthetic(['i','am','not','the','candidate','for','the','job','interview'],[1,1,1,4,1,4,8,8,5],['nsubj','ROOT','neg','det','attr','prep','det','compound','pobj'],['PRON','AUX','PART','DET','NOUN','ADP','DET','NOUN','NOUN'],['i','be','not','the','candidate','for','the','job','interview'])
        edited=s.submit(opened['id'],d.text,d,evidence=None,owner='owner',wearer='wearer',revision=opened['revision'],catalog=scope())
        assert not edited['understanding']['selection_permitted']
        assert edited['understanding']['known']['context']['role']=='unspecified'
        assert s.view(opened['id'])==opened
