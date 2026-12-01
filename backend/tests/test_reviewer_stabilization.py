"""Exposed source/negative controls. No learned inference or live storage."""
from copy import deepcopy
import pytest
from tests.test_reviewer_consolidated import retained,ROWS,reader,conditions,groups
from tests.test_outfit_review_request_feedback import no_execution,active,env,source,interpreted
from tests.test_reviewer_comprehensive_feedback import setup,fixture
from tests.test_outfit_review_request_understanding import parsed
pytestmark=pytest.mark.usefixtures('no_execution')


@pytest.mark.parametrize('case',['A001','A003','A006','A008','A037','A041','A042','B006','B024','B091','B098','C003','C004','C061','C065'])
def test_current_outfit_speech_and_neutral_nli_do_not_force_clarification(case):
    value,_=retained(case);assert value['fully_interpreted']
    assert value['intents'] and not value['clauses']


@pytest.mark.parametrize('case,context,role',[('B014','academic.presentation','attendee'),('B016','professional.job_interview','interviewer'),('C010','review.academic_activity','attendee')])
def test_role_predicates_and_academic_modifier_are_source_bound(case,context,role):
    value,_=retained(case);assert value['fully_interpreted']
    assert value['occasions'][0]['interpretation']['context']==context
    assert value['occasions'][0]['interpretation']['role']==role
    assert not value['occasions'][0]['interpretation']['requirements']


@pytest.mark.parametrize('case',['B063','B066','C044'])
def test_preference_hedges_are_optional_and_preserve_exact_source(case):
    value,_=retained(case);assert value['fully_interpreted'] and not groups(value)
    assert all(c['document']['optional'] is not None for c in value['clauses'])


@pytest.mark.parametrize('case',['B071','B072'])
def test_should_is_not_silently_promoted_to_must(case):
    value,_=retained(case);assert not value['fully_interpreted']
    assert any('strength' in r['reason'] for r in value['unresolved'])
    if case=='B072':assert any(p['values']==['black'] for g in groups(value) for p in g['conditions'])


def test_supported_cardinality_and_unrepresentable_counts():
    for text,amount in [('At least one garment must be red.','one'),('At least two garments must be red.','two')]:
        rows=[('ADV','at','advmod',1),('ADV','least','advmod',2),('NUM',amount,'nummod',3),('NOUN','garment','nsubj',5),('AUX','must','aux',5),('AUX','be','ROOT',5),('ADJ','red','acomp',5),('PUNCT','.','punct',5)]
        document,reason=conditions.compile(text,parsed(text,rows,5))
        if amount=='one':assert document and document['hard_intent']['conditions']['groups'][0]['quantifier']=='exists'
        else:assert document is None and 'quantity' in reason


@pytest.mark.parametrize('text,rows,root',[
    ('Does this engine look alright?',[('AUX','do','aux',3),('DET','this','det',2),('NOUN','engine','nsubj',3),('VERB','look','ROOT',3),('ADJ','alright','acomp',3),('PUNCT','?','punct',3)],3),
    ('Will this fit my waist?',[('AUX','will','aux',2),('PRON','this','nsubj',2),('VERB','fit','ROOT',2),('PRON','my','poss',4),('NOUN','waist','dobj',2),('PUNCT','?','punct',2)],2),
    ('Will it rain tomorrow?',[('AUX','will','aux',2),('PRON','it','nsubj',2),('VERB','rain','ROOT',2),('NOUN','tomorrow','npadvmod',2),('PUNCT','?','punct',2)],2),
])
def test_session_deixis_does_not_authorize_unrelated_or_physical_questions(text,rows,root):
    doc=parsed(text,rows,root)
    assert reader.src.appearance_witness(doc) is False
    value=reader.interpret(text,'','',parser=lambda _:doc,classifier=lambda _:dict(source=text,source_sha256=reader.digest(text),hypotheses_sha256=reader.digest(reader.semantics.HYPOTHESES),entailed=['general_appearance']))
    assert not value['fully_interpreted'] and not value['clauses']


def test_feasibility_hedge_cannot_hide_an_actual_exception():
    text='I prefer a white top unless it rains.'
    rows=[('PRON','I','nsubj',1),('VERB','prefer','ROOT',1),('DET','a','det',4),('ADJ','white','amod',4),('NOUN','top','dobj',1),('SCONJ','unless','mark',7),('PRON','it','nsubj',7),('VERB','rain','advcl',1),('PUNCT','.','punct',1)]
    doc=parsed(text,rows,1);assert not reader.src.optional_condition(doc)
    value=reader.interpret(text,'','',parser=lambda _:doc)
    assert not value['fully_interpreted'] and not value['clauses']


def test_coffee_and_academic_broad_context_assessments_do_not_fabricate_requirements():
    from app.application.outfit_review import review_feedback_v14
    for case in ['A075','C010']:
        value,_=retained(case);args=setup(fixture('formal_shirt_sporty_shorts'));args[0]['request']=value
        result=review_feedback_v14.evaluate(*args)
        assert result['scores'] is None and not args[0]['requirements']
        assert 'dress code' not in result['overall'].lower()


def test_academic_activity_retains_useful_outfit_findings_without_presentation_requirement():
    from app.application.outfit_review import review_feedback_v14
    value,_=retained('C010');args=setup(fixture('formal_shirt_sporty_shorts'));args[0]['request']=value
    result=review_feedback_v14.evaluate(*args)
    assert {'colour','style','pattern','occasion'}<={d['dimension'] for d in result['dimensions']}
    occasion=next(d for d in result['dimensions'] if d['dimension']=='occasion')
    assert occasion['state']=='context_dependent' and occasion['venue_compliance'] is False
    assert 'no presentation-specific style' in occasion['text']
    assert 'not enough confirmed' not in result['overall']
    assert result['scores'] is None and not args[0]['requirements']


def test_explicit_candidate_dispatch_and_rollback_keep_historical_versions_readable(monkeypatch):
    from app.application.outfit_review import review_dispatch as dispatch
    monkeypatch.delenv(dispatch.OVERRIDE,raising=False)
    assert dispatch.selected()==dispatch.OCCASION
    assert dispatch.resolve(reader.VERSION)[1]=='active-review-request-feedback-1.4.0'
    monkeypatch.setenv(dispatch.OVERRIDE,reader.VERSION)
    assert dispatch.capabilities()['request_feedback_version']=='active-review-request-feedback-1.4.0'
    assert dispatch.resolve(dispatch.CURRENT)[1]=='active-review-request-feedback-1.3.0'
    assert dispatch.resolve(dispatch.LEGACY)[1]=='active-review-request-feedback-1.2.0'
    monkeypatch.setenv(dispatch.OVERRIDE,dispatch.CURRENT)
    assert dispatch.capabilities()['request_feedback_version']=='active-review-request-feedback-1.3.0'
    with pytest.raises(ValueError):dispatch.resolve(reader.VERSION)


@pytest.mark.parametrize('case',['A003','A025','A049','A057','A059','A064','A075','B014','B016','B066','B071','C010'])
def test_authenticated_disposable_candidate_route_and_immutable_recovery(active,interpreted,monkeypatch,case):
    from app.application.outfit_review import review_dispatch
    from tests.test_outfit_review_request_corrections import formal_body
    from tests.test_outfit_review_request_feedback import evaluate
    value=formal_body();request,_=retained(case)
    value.update(ROWS[case]['sources'],review_request_version=reader.VERSION)
    value['occasion_review'].update(goal_text=value['goal'],occasion_text=value['occasion'],requirements_text=value['requirements'],requirements_state='unresolved' if value['requirements'] else 'none_known',dress_code=None)
    # The historical form requires a question even for requirements-only input.
    # These controls exercise source-preserving requests with a separate empty
    # goal directly only where the route contract permits it.
    if not value['goal']:
        from app.api.outfit_review_active_routes import ActiveEvaluate
        from pydantic import ValidationError
        with pytest.raises(ValidationError):ActiveEvaluate.model_validate(value)
        return
    monkeypatch.setenv(review_dispatch.OVERRIDE,reader.VERSION)
    monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(request))
    result=evaluate(active,value)
    assert result['occasion_feedback']['version']=='active-review-request-feedback-1.4.0'
    assert result['occasion_feedback']['review_assessment']['request']==request
    assert evaluate(active,value)==result
    client,store,*_=active
    assert client.get('/api/v1/outfit-reviews/clothes/capabilities').json()['request_interpretation_version']==reader.VERSION
    assert client.get('/api/v1/outfit-reviews/clothes/capabilities',headers={'Authorization':'Bearer invalid'}).status_code==401
    before=list(store.root.rglob('result.json'));changed=deepcopy(value);changed['goal']='Changed without confirming'
    assert client.post('/api/v1/outfit-reviews/clothes/photos/'+active[3]+'/evaluate',json=changed).status_code==422
    assert before==list(store.root.rglob('result.json'))
    from app.api.outfit_review_pilot_routes import Evaluate
    with pytest.raises(ValueError):Evaluate.model_validate(value)

