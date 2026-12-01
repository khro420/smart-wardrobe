"""Retained syntax controls and authenticated disposable version dispatch."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import pytest
from app.application.outfit_review import review_dispatch as dispatch,review_request_candidate as language
from app.application.outfit_review import review_feedback,request_assessment_candidate as candidate
from tests.test_outfit_review_request_understanding import Token
from tests.test_outfit_review_request_feedback import active,env,source,no_execution,interpreted,body,evaluate

CASES=json.loads((Path(__file__).parent/'fixtures/reviewer_validation_development.json').read_text())['cases']
ORIGINAL_READ=language.old.interpret


def retained(row):
    traces=row['trace']
    def parser(raw):
        trace=next(t for t in traces if t['kind']=='syntax' and t['source']==raw)
        saved=trace['tokens'];tokens=[Token(s['text'],n,s['start'],s['pos'],s['lemma'],s['dep']) for n,s in enumerate(saved)]
        for t,s in zip(tokens,saved):t.head=tokens[s['head']];t.nodes=tokens;t.tag_=s['tag']
        class Sentence(list):pass
        class Doc(list):pass
        doc=Doc(tokens);doc.sents=[]
        for s in trace['sentences']:
            sentence=Sentence(tokens[s['start']:s['end']]);sentence.root=tokens[s['root']];doc.sents.append(sentence)
        return doc
    def compiler(raw):
        trace=next(t for t in traces if t['kind'] in ('compiled_clause','compiled_clause_refusal') and t['source']==raw)
        if trace['kind'].endswith('refusal'):raise ValueError(trace['reason'])
        return deepcopy(trace['document'])
    def event(raw):
        trace=next(t for t in traces if t['kind'] in ('activity','activity_refusal') and t['source']==raw)
        if trace['kind'].endswith('refusal'):raise ValueError(trace['reason'])
        return deepcopy(trace['value'])
    def proposal(raw):return deepcopy(next(t['value'] for t in traces if t['kind']=='context_proposal' and t['source']==raw))
    return language.interpret(**row['input'],parser=parser,compiler=compiler,occasion_reader=event,proposal_reader=proposal)


@pytest.mark.parametrize('row',CASES,ids=lambda row:row['id'])
def test_retained_fresh_failures_are_fixed_without_another_model_run(row):
    value=retained(row);expected=row['expected']
    assert value['fully_interpreted']==expected['fully_interpreted']
    kinds={r['kind'] for r in value['intents'] if r['covered']}
    assert set(expected['required_intents'])<=kinds
    if expected.get('no_colour_intent'):assert 'colour_coordination' not in kinds
    for key in ('context','role'):
        if key in expected:assert any(e['interpretation'][key]==expected[key] for e in value['occasions'])
    if 'target' in expected:
        assert value['appearance_targets'][0]['style']==expected['target']
        assert value['appearance_targets'][0]['direction']==expected['direction']
    if row['id']=='V33':
        doc=value['clauses'][0]['document']
        assert doc['optional']['resolution']['state']=='ContradictedByHard'
        assert doc['hard_intent']['conditions']['groups'][0]['conditions'][1]['values']==['black']
        assert doc['optional']['predicates'][0]['values']==['blue']
        assert 'contradicts' in value['unresolved'][0]['reason']
    language.validate(value,row['input'])


def test_dispatch_and_reversible_profile(monkeypatch):
    monkeypatch.delenv(dispatch.OVERRIDE,raising=False)
    capability=dispatch.capabilities()
    assert capability['request_interpretation_version']==dispatch.OCCASION
    assert capability['request_feedback_version']=='active-review-request-feedback-1.4.8'
    assert capability['request_version_source']=='current_default'
    assert not capability['historical_request_override']
    assert dispatch.resolve(dispatch.LEGACY)[1]=='active-review-request-feedback-1.2.0'
    monkeypatch.setenv(dispatch.OVERRIDE,dispatch.LEGACY)
    assert dispatch.capabilities()['request_feedback_version']=='active-review-request-feedback-1.2.0'
    with pytest.raises(ValueError,match='unavailable'):dispatch.resolve(dispatch.CURRENT)
    monkeypatch.setenv(dispatch.OVERRIDE,'unknown')
    with pytest.raises(ValueError,match='Unsupported'):dispatch.selected()


def test_authenticated_current_request_and_immutable_legacy_history(active,interpreted,monkeypatch):
    client,store,shared,photo,clock,state=active
    legacy=evaluate(active,body());assert legacy['occasion_feedback']['version']==review_feedback.VERSION
    value=body();value.update(review_request_version=language.VERSION,goal='Are these styles coordinated?',occasion='')
    value['occasion_review'].update(goal_text=value['goal'],occasion_text='')
    semantics=dict(version=language.VERSION,sources={k:value[k] for k in ('goal','occasion','requirements')},
        intents=[dict(kind='style_relationship',covered=True,source=dict(field='goal',start=0,end=len(value['goal']),text=value['goal']))],clauses=[],occasions=[],unresolved=[],appearance_targets=[],fully_interpreted=True)
    semantics['identity_sha256']=language.digest(semantics)
    monkeypatch.setattr(language,'interpret',lambda *args:deepcopy(semantics))
    result=evaluate(active,value)
    assert result['occasion_feedback']['version']==candidate.VERSION
    assert result['occasion_feedback']['review_assessment']['request']['sources']['goal']==value['goal']
    assert 'outfit_recommendation' not in result['occasion_feedback']['presentation']['explanation']
    assert evaluate(active,value)==result and evaluate(active,body())==legacy
    history=client.get('/api/v1/outfit-reviews/clothes/history').json()
    assert candidate.VERSION in str(history) and review_feedback.VERSION in str(history)
    # Shared Formal E4 DTO and route cannot accept a candidate request version.
    from app.api.outfit_review_pilot_routes import Evaluate
    with pytest.raises(ValueError):Evaluate.model_validate(value)
    assert state['calls']==0


def test_stale_confirmation_refuses_before_writes(active,interpreted):
    value=body();value['review_request_version']=language.VERSION;value['goal']='Changed goal'
    client,store,_,photo,_,_=active
    before=list(store.root.rglob('result.json'))
    response=client.post('/api/v1/outfit-reviews/clothes/photos/'+photo+'/evaluate',json=value)
    assert response.status_code==422 and 'Confirm' in response.text
    assert list(store.root.rglob('result.json'))==before


def test_candidate_requires_authentication(active):
    client,*_=active
    assert client.get('/api/v1/outfit-reviews/clothes/capabilities',headers={'Authorization':'Bearer invalid'}).status_code==401


def test_real_compiled_proof_survives_full_handoff_without_legacy_string_limit(active,interpreted,monkeypatch):
    from tests.test_outfit_review_request_corrections import formal_body
    from unittest.mock import patch
    row=next(r for r in CASES if r['id']=='V33')
    with patch.object(language.old,'interpret',ORIGINAL_READ):semantics=retained(row)
    document=deepcopy(semantics['clauses'][0]['document'])
    monkeypatch.setattr(language,'interpret',lambda *args:deepcopy(semantics))
    value=formal_body();value.update(review_request_version=language.VERSION,**row['input'])
    value['occasion_review'].update(goal_text=value['goal'],occasion_text='',requirements_text='')
    result=evaluate(active,value)['occasion_feedback']
    assert result['review_assessment']['request']['clauses'][0]['document']==document
    requirements=result['review_assessment']['requirements']
    # A confirmed palette is not qualified primary-colour evidence. Preserve
    # the primary-colour condition as unresolved rather than silently relaxing
    # it to palette membership to get a passing assessment.
    assert any(not r['optional'] and r['truth'] is None for r in requirements)
    assert any(r['optional'] and r['truth'] is None for r in requirements)
    assert result['review_assessment']['appearance_evaluation']['clarifications']
    assert 'contradicts' in result['presentation']['improvement']


def test_legacy_transport_limits_stay_strict_and_new_internal_envelope_is_bounded():
    from app.application.outfit_review.occasion import Occasion
    args=dict(original_text='Source',context='review_request',role='unspecified',dress_code=None,formality=None,grammar='test',interpretation_sha256='a'*64)
    with pytest.raises(ValueError):Occasion(**args,requirements=('x'*1601,))
    assert len(candidate.CompiledReviewClause(**args,requirements=('x'*1601,)).requirements[0])==1601
    with pytest.raises(ValueError):candidate.CompiledReviewClause(**args,requirements=('x'*98305,))
