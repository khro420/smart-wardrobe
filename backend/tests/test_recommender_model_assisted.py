"""Authored NLI evidence tests. They establish boundaries, not model accuracy."""
from copy import deepcopy
import pytest
from tests.recommender_comparison_replay import BANK,documents
from app.development.recommender_language import modelled_candidate as reader,semantic_intent as semantics
from app.development.recommender_language.issues import ImplementationLimit
from app.development.mixed_wardrobe import semantic_model
from app.domain.value_objects.attribute_conditions import AttributeRequestError

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    monkeypatch.setattr(semantic_model,'load',lambda:(_ for _ in ()).throw(AssertionError('No model execution')))

def fabricated(plan,context='social.meal',role=None):
    scores={k:[.01,.01,.98] for k in plan['hypotheses']}
    scores[context]=[.01,.98,.01]
    if role:scores[role]=[.01,.98,.01]
    return dict(plan_sha256=plan['plan_sha256'],model_identity=semantic_model.identity(),probabilities=scores,evidence_kind='authored_mock_not_real_inference')

def case(ident):
    r=next(r for r in BANK['cases'] if r['id']==ident);return r['raw'],documents()[ident]

def test_model_label_actually_controls_context_not_a_lexical_diagnostic():
    raw,doc=case('V02');plan=reader.prepare(raw,doc)
    first=reader.interpret(raw,doc,evidence=fabricated(plan,'social.meal'))
    second=reader.interpret(raw,doc,evidence=fabricated(plan,'social.date'))
    assert first['request']['context']['situation']['values']==['social.meal']
    assert second['request']['context']['situation']['values']==['social.date']
    # This deliberately wrong mock demonstrates why genuine model accuracy,
    # independent source audits and held-out controls are essential.

def test_model_cannot_invent_context_for_clothing_only_request():
    raw,doc=case('V21');plan=reader.prepare(raw,doc)
    assert not plan['has_event_source']
    value=reader.interpret(raw,doc,evidence=fabricated(plan))
    assert 'context' not in value['request']

def test_competing_or_unentailed_context_is_a_capability_refusal():
    raw,doc=case('V02');plan=reader.prepare(raw,doc);ev=fabricated(plan)
    ev['probabilities']['social.meal']=[.20,.40,.40]
    with pytest.raises(ImplementationLimit):reader.interpret(raw,doc,evidence=ev)
    ev=fabricated(plan);ev['probabilities']['social.date']=[.01,.96,.03]
    with pytest.raises(ImplementationLimit):reader.interpret(raw,doc,evidence=ev)

def test_role_and_mandatory_condition_are_separate_from_context_model():
    raw,doc=case('V36');plan=reader.prepare(raw,doc)
    d=reader.interpret(raw,doc,evidence=fabricated(plan,'academic.presentation','presenter'))
    assert d['request']['context']['role']['values']==['presenter']
    assert d['soft_wishes'] and d['hard_intent'] is None

def test_source_model_identity_and_complete_distributions_are_required():
    raw,doc=case('V02');plan=reader.prepare(raw,doc)
    for change in ('source','model','distribution','incomplete'):
        ev=fabricated(plan)
        if change=='source':ev['plan_sha256']='0'*64
        elif change=='model':ev['model_identity']={}
        elif change=='distribution':ev['probabilities']['social.meal']=[1,1,1]
        else:ev['probabilities'].pop('social.meal')
        with pytest.raises(ValueError):reader.interpret(raw,doc,evidence=ev)

@pytest.mark.parametrize('ident',['V37','V38','V42','V43','V44','V45','V46','V48'])
def test_model_cannot_erase_prohibited_actions_requirements_or_unsupported_properties(ident):
    raw,doc=case(ident)
    try:plan=reader.prepare(raw,doc)
    except AttributeRequestError:return
    with pytest.raises(AttributeRequestError):reader.interpret(raw,doc,evidence=fabricated(plan))
