"""Shared semantic/source contract, not human fashion validation. Models forbidden."""
from pathlib import Path
import copy,json,os
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from app.development.mixed_wardrobe import semantic_model as models,semantic_shared as shared
from app.application.outfit_review import review_request_v129 as review,review_feedback_v149 as feedback
from app.application.recommendation import registered_recommendations as dispatch
from tests.test_occasion_expansion_registered import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post,sports_control)
BANK=json.loads((Path(__file__).with_name('fixtures')/'shared_occasion_diagnosis.json').read_text())

def install(monkeypatch):
    syntax={};scores={};classifiers={};compilers={};broad_classes={}
    for name in ['recommender_correction_replay.json','occasion_expansion_replay.json']:
        v=json.loads((Path(__file__).with_name('fixtures')/name).read_text());syntax.update(v['syntax'])
        if name.startswith('occasion'):scores.update(v['scores'])
    syntax.update(BANK['syntax']);scores.update(BANK['scores']);docs={};vocab=English().vocab
    for text,ts in syntax.items():docs[text]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    for case in BANK['cases']+BANK['paired_cases']+BANK.get('correction_cases',[])+BANK.get('purpose_validation',[])+BANK.get('independent_validation',[])+BANK.get('actual_api_language',[])+BANK.get('final_correction',[]):
        for outcome in case['outcomes'].values():
            d=outcome.get('document',{})
            for e in d.get('occasions',[]):
                event=e['interpretation']
                if event.get('classification_logits'):broad_classes[event['activity']['text']]=(event['activity_class'],event['classification_logits'])
            for e in d.get('semantic_evidence',[]):
                if e.get('prediction'):classifiers[e['source']['text']]=e['prediction']
            for c in d.get('clauses',[]):compilers[c['source']['text']]=c['document']
    def parsed(text):
        assert text in docs,'No model execution: missing retained syntax '+repr(text)
        return docs[text]
    def score(text,*,purpose=False):
        key=('purpose:' if purpose else '')+text
        assert key in scores,'No model execution: missing retained scores '+repr(text)
        return scores[key]
    monkeypatch.setattr(models,'ready',lambda:True);monkeypatch.setattr(models,'load',lambda:(parsed,None,None));monkeypatch.setattr(shared,'score',score)
    from app.application.nlp import cpu_resource_guard
    monkeypatch.setattr(cpu_resource_guard,'guarded_cpu',lambda f,*a:f(*a))
    from app.application.outfit_review import review_intent_semantics,review_request
    def lookup(bank,text):
        if text not in bank:raise ValueError('Missing retained language evidence; no result invented')
        return copy.deepcopy(bank[text])
    from app.application.outfit_review import activity_occasion
    monkeypatch.setattr(activity_occasion,'_classify',lambda text,*_:(lookup(broad_classes,text)[0],{k:tuple(v) for k,v in lookup(broad_classes,text)[1].items()}))
    monkeypatch.setattr(review_intent_semantics,'classify',lambda s:lookup(classifiers,s));monkeypatch.setattr(review_request,'compile_clause',lambda s:lookup(compilers,s))
    monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,'shared_occasion_v1')
    monkeypatch.setattr(dispatch.active(),'_guarded_cpu',lambda f,*a:f(*a))
    return dispatch.active()


def test_shared_policy_exact_catalogue_role_defaults_and_prior_preservation():
    from app.application.recommendation import shared_occasion_policy as policy
    from app.application.recommendation.occasion_catalogue import registry as original
    assert len(policy.registry().bindings)==22
    for situation in original().situations:
        b=policy.registry().binding_for(situation.identifier)
        if situation.identifier not in ('academic.presentation','professional.job_interview'):assert b==original().binding_for(situation.identifier)
    for role in ('unspecified','candidate','interviewer'):
        a=policy.appearance('professional.job_interview',role);assert a['target']=='smart casual' and a['allowed_styles']==['smart casual']
    assert policy.appearance('academic.presentation')['allowed_styles']==['smart casual']
    assert policy.appearance('academic.presentation','attendee')['allowed_styles']==['casual','smart casual']
    assert policy.appearance('ceremony.wedding')['assumed_role']=='guest'
    assert policy.appearance('ceremony.wedding','bride') is None


@pytest.mark.parametrize('case',[r for r in BANK['paired_cases'] if r['id'].startswith('P')],ids=lambda c:c['id'])
def test_paired_22_contexts_and_new_roles_retained_model_evidence(monkeypatch,case):
    install(monkeypatch)
    p=shared.propose(case['assistant']);doc=shared.document(case['assistant'],p)
    assert p['slots']['context']==case['expected_context']
    d=review.interpret(case['review'],'','')
    assert not d['unresolved'],d['unresolved']
    assert {e['interpretation']['context'] for e in d['occasions']}=={case['expected_context']}
    for event in d['occasions']:
        assert event['interpretation']['appearance_policy']['context']==p['slots']['context']
        assert event['interpretation']['feature_intent']=='assess_confirmed_outfit'
    if case['id'] in ('P04','P05','P23','P24'):
        assert p['analysis']['role']=='unspecified'
        assert doc['request']['context']['role']['state']=='Unspecified'
    if case['id']=='P24':
        assert 'black' in json.dumps(doc['hard_intent']) and 'trousers' in json.dumps(doc['hard_intent'])
        assert d['clauses'] and any('black' in json.dumps(c['document']) for c in d['clauses'])

@pytest.mark.parametrize('case',[r for r in BANK['paired_cases'] if r['id'].startswith('N')],ids=lambda c:c['id'])
def test_negative_controls_and_attribute_only_do_not_acquire_context(monkeypatch,case):
    install(monkeypatch)
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    if case['id'] in ('N13','N14'):
        p=shared.propose(case['assistant']);assert p['slots']['context']=='none'
    else:
        with pytest.raises(AttributeRequestError):shared.propose(case['assistant'])
    d=review.interpret(case['review'],'','')
    if case['id']=='N10':
        assert d['occasions'] and all(e['interpretation']['role']=='spectator' and e['interpretation']['context'].startswith('review.') and not e['interpretation'].get('appearance_policy') for e in d['occasions'])
    else:
        assert not d['occasions']
        if case['id'] not in ('N13','N14'):assert d['unresolved']

@pytest.mark.parametrize('name,context,expected',[('smart_casual','professional.job_interview','positive'),('jersey_sports_shorts','activity.sports_exercise','positive'),('formal_shirt_sporty_shorts','activity.sports_exercise','tension')])
def test_review_appearance_uses_same_policy_without_scores_or_invented_compliance(name,context,expected):
    from tests.test_reviewer_comprehensive_feedback import fixture,setup
    from app.application.recommendation.shared_occasion_policy import appearance
    event=dict(context=context,role='unspecified',original_text='Author-controlled fixture',appearance_policy=appearance(context),dress_code=None,formality=None)
    args=setup(fixture(name),'occasion_appearance',event);before=copy.deepcopy(args)
    value=feedback.evaluate(*args);assert args==before
    assert value['scores'] is None and value['source_policy']['human_validated'] is False
    dimension=next(d for d in value['dimensions'] if d['dimension']=='occasion')
    assert dimension['state']==expected
    assert 'verified' in dimension['text']


def test_registered_shared_selection_history_feedback_and_alternative(mixed,monkeypatch):
    client,_,wearer,ids,_,_=mixed;install(monkeypatch);sports_control(client,ids)
    records=[]
    for raw in ["I'm attending a job interview.","I have a presentation tomorrow.","I'm attending an employment screening and I need black trousers.","I'm attending a wedding.","I'm going to play volleyball."]:
        response=post(client,wearer,raw);assert response.status_code==201,response.text
        b=response.json();assert b['score_metadata']['weights']==[{'numerator':3,'denominator':5},{'numerator':1,'denominator':5},{'numerator':1,'denominator':5}]
        h=client.get('/api/v1/chats/'+b['chat_id'],headers={'X-Wardrobe-Profile-Id':wearer});assert h.status_code==200,h.text
        assert h.json()['recommendation']['provenance']==b['provenance'];records.append(b)
    b=records[0]
    r=client.put('/api/v1/recommendations/'+b['id']+'/feedback',json={'wearer_profile_id':wearer,'verdict':'like'},headers={'X-Wardrobe-Profile-Id':wearer});assert r.status_code==200
    action=b['registered_continuation']['next_action'];assert action
    r=post(client,wearer,b['request_text'],action['submission_key'],refinement=action['refinement']);assert r.status_code==201,r.text
    assert r.json()['id']!=b['id']


def test_exact_inventory_question_is_not_dropped_or_mapped_to_coarse_category(monkeypatch):
    install(monkeypatch);d=review.interpret('Does this outfit contain a black shirt suitable for shopping?','','')
    assert not d['unresolved']
    assert d['clauses'][0]['question_kind']=='confirmed_inventory_presence_not_wearer_obligation'
    groups=d['clauses'][0]['document']['hard_intent']['conditions']['groups']
    assert groups==[dict(role='upper',quantifier='exists',conditions=[dict(attribute='category',operator='in',values=['shirt']),dict(attribute='palette_colour',operator='contains_any',values=['black'])])]


def test_generic_party_does_not_swallow_explicit_black_tie(monkeypatch):
    install(monkeypatch)
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    with pytest.raises(AttributeRequestError) as e:shared.propose("I'm attending a black-tie gala.")
    assert e.value.reason=='semantic_unsupported_formalwear'
    d=review.interpret("I'm attending a black-tie gala.",'','');assert not d['occasions'] and d['unresolved']

@pytest.mark.parametrize('id',['E01','E02','E03','E05','E06','E07','E08'])
def test_legitimate_review_only_domains_are_preserved(monkeypatch,id):
    install(monkeypatch);case=next(r for r in BANK['independent_validation'] if r['id']==id)
    d=review.interpret(case['review'],'','');old=case['outcomes']['old_review']['document']
    assert {e['interpretation']['context'] for e in d['occasions']}=={e['interpretation']['context'] for e in old['occasions']}
    assert not d['unresolved']


@pytest.mark.parametrize('case',[c for c in BANK['independent_validation'] if c['id'].startswith('F')],ids=lambda c:c['id'])
def test_independent_corpus_corrected_replay_not_new_model_accuracy(monkeypatch,case):
    install(monkeypatch)
    p=shared.propose(case['assistant']);assert p['slots']['context']==case['expected_context']
    d=review.interpret(case['review'],'','')
    assert not d['unresolved'],d['unresolved']
    assert {e['interpretation']['context'] for e in d['occasions']}=={case['expected_context']}
    assert all(e['interpretation']['role']==case['expected_role'] for e in d['occasions'])


@pytest.mark.parametrize('loaded,available,permitted',[(False,7.99,False),(False,8,True),(True,1.99,False),(True,2,True)])
def test_shared_cpu_memory_admission_and_hook_cleanup(monkeypatch,loaded,available,permitted):
    from types import SimpleNamespace as N
    import psutil
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    events=[]
    class Model:
        def parameters(self):return iter([N(device=N(type='cpu'))])
        def register_forward_pre_hook(self,hook):return N(remove=lambda:events.append('removed'))
    def load():return None,None,Model()
    load.cache_info=lambda:N(currsize=int(loaded))
    monkeypatch.setattr(models,'load',load);monkeypatch.setattr(models,'ready',lambda:events.append('ready'));monkeypatch.setattr(psutil,'virtual_memory',lambda:N(available=available*2**30))
    if permitted:
        assert guarded_cpu(lambda:42)==42;assert events==['ready','removed']
    else:
        with pytest.raises(models.ModelUnavailable,match='SemanticResourceUnavailable'):guarded_cpu(lambda:42)
        assert not events


def test_shared_default_roles_remain_source_unspecified_and_policy_bound(monkeypatch):
    install(monkeypatch)
    from app.shared_contracts.shared_occasion_resources import data
    from app.application.recommendation.shared_occasion_policy import registry
    for context,policy in data()['role_policy'].items():
        b=registry().binding_for(context)
        assert b.roles==('unspecified',*policy['explicit']) and b.assumed_role==policy['assumed']
        assert ('role' in b.required_context)==policy['mandatory']
    p=shared.propose("I'm attending a wedding.");d=shared.document("I'm attending a wedding.",p)
    assert d['request']['context']['role']['state']=='Unspecified' and p['analysis']['role_span'] is None
    r=review.interpret('Is this outfit suitable for a wedding?','','');event=r['occasions'][0]['interpretation']
    assert event['role']=='unspecified' and event['role_assumption']=='guest' and event['role_is_explicit'] is False


PREVIOUS=json.loads((Path(__file__).with_name('fixtures')/'occasion_expansion_replay.json').read_text())
@pytest.mark.parametrize('case',PREVIOUS['cases']+PREVIOUS['heldout'],ids=lambda c:c['id'])
def test_previous_22_context_dataset_against_shared_assistant(monkeypatch,case):
    install(monkeypatch)
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    expected=case.get('observed_context',case.get('expected_context'))
    # Deliberate specification change: an attended presentation no longer
    # requires a university venue or a mandatory presenter/attendee dialogue.
    if case['id']=='H47':expected='academic.presentation'
    if expected is None:
        with pytest.raises(AttributeRequestError):shared.propose(case['raw'])
    else:
        p=shared.propose(case['raw']);shared.document(case['raw'],p)
        assert p['slots']['context']==expected


@pytest.mark.parametrize('failure',['forward_ram_drop','operation_failure','wrong_device'])
def test_cpu_guard_refuses_runtime_failures_and_removes_owned_hook(monkeypatch,failure):
    from types import SimpleNamespace as N
    import psutil
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    events=[];available=[3];hooks=[]
    class Model:
        def parameters(self):return iter([N(device=N(type='cuda' if failure=='wrong_device' else 'cpu'))])
        def register_forward_pre_hook(self,hook):
            hooks.append(hook)
            return N(remove=lambda:events.append('removed'))
    def load():return None,None,Model()
    load.cache_info=lambda:N(currsize=1)
    monkeypatch.setattr(models,'load',load);monkeypatch.setattr(models,'ready',lambda:None)
    monkeypatch.setattr(psutil,'virtual_memory',lambda:N(available=available[0]*2**30))
    def operation():
        events.append('operation')
        if failure=='forward_ram_drop':
            available[0]=1.99
            hooks[0](None,None)
        raise RuntimeError('Controlled operation failure')
    error=RuntimeError if failure=='operation_failure' else models.ModelUnavailable
    with pytest.raises(error):guarded_cpu(operation)
    assert events==([] if failure=='wrong_device' else ['operation','removed'])


def test_shared_review_cannot_be_submitted_while_independently_rolled_back(monkeypatch):
    from app.application.outfit_review import review_dispatch
    from app.api.outfit_review_active_routes import ActiveEvaluate
    from tests.test_outfit_review_request_feedback import body
    from pydantic import ValidationError
    data=body();data['review_request_version']=review_dispatch.SHARED
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.OCCASION)
    with pytest.raises(ValidationError,match='inactive'):ActiveEvaluate.model_validate(data)
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.SHARED)
    assert ActiveEvaluate.model_validate(data).review_request_version==review_dispatch.SHARED
    data['review_request_version']=review_dispatch.OCCASION
    assert ActiveEvaluate.model_validate(data).review_request_version==review_dispatch.OCCASION
