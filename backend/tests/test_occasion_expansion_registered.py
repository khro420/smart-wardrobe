"""Consumer expansion: retained genuine NLP, disposable owned SQL, no model loads."""
import json,copy,os
from pathlib import Path
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from app.application.recommendation import registered_recommendations as dispatch
from app.development.mixed_wardrobe import semantic_model as models
from tests.test_minilm_correction_registered import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post,confirmed_control)
BANK=json.loads((Path(__file__).with_name('fixtures')/'occasion_expansion_replay.json').read_text())

def install(monkeypatch,profile='occasion_expansion_v1'):
    from tests.test_minilm_correction_registered import BANK as previous
    vocab=English().vocab;docs={}
    for text,tokens in {**previous['syntax'],**BANK['syntax']}.items():
        docs[text]=Doc(vocab,words=[t['text'] for t in tokens],spaces=[t['space'] for t in tokens],heads=[t['head'] for t in tokens],deps=[t['dep'] for t in tokens],pos=[t['pos'] for t in tokens],tags=[t['tag'] for t in tokens],lemmas=[t['lemma'] for t in tokens],sent_starts=[t['sent_start'] for t in tokens])
    def parsed(text):
        assert text in docs,'No new model execution; missing retained syntax: '+text
        return docs[text]
    monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,profile)
    monkeypatch.setattr(models,'ready',lambda:True);monkeypatch.setattr(models,'load',lambda:(parsed,None,None))
    module=dispatch.active()
    def score(text):
        scores=BANK['scores'] if profile=='occasion_expansion_v1' else BANK['baseline_scores']
        assert text in scores,'No new inference; missing retained scores: '+text
        value=copy.deepcopy(scores[text])
        if profile!='occasion_expansion_v1':value['rows']=[r for r in value['rows'] if r['context'] in models.CONTEXTS]
        return value
    monkeypatch.setattr(module.language,'score',score)
    monkeypatch.setattr(module,'_guarded_cpu',lambda fn,*args:fn(*args))
    return module

def sports_control(client,ids):
    from tests.test_automatic_admission_integration import legacy
    from tests.test_attribute_persistence import qualify
    from tests.test_owner_style_confirmation import edit
    confirmed_control(client,ids)
    for name,category in [('Control sporty top','short_sleeve_top'),('Control sporty shorts','shorts')]:
        gid=legacy(client,'sporty',category);ids[name]=gid
        qualify(client,gid,primary_colour='black',pattern='plain',style=['sporty']);assert edit(client,gid,'sporty').status_code==200

def test_catalogue_is_additive_and_pinned():
    from app.application.recommendation.occasion_catalogue import registry,policy,data
    from app.application.recommendation.context_policy_registry import ContextPolicyRegistry
    old=ContextPolicyRegistry.load(bundle_id='context_18_v1');new=registry()
    assert len(new.bindings)==len(new.situations)==22
    assert new.bindings[:18]==old.bindings
    assert len(policy().entries)==19  # 15 existing relative targets + four additions; role-specific contexts retain their own policy.
    assert set(data()['model_hypotheses'])=={s.identifier for s in new.situations}
    from app.development.mixed_wardrobe import semantic_corrected,semantic_occasions
    assert semantic_occasions.policy()['thresholds']==semantic_corrected.policy()['thresholds']
    assert len(json.loads(semantic_corrected.HYPOTHESES.read_text())['contexts'])==18

@pytest.mark.parametrize('case',[c for c in BANK['cases'] if c['id'].startswith('C')],ids=lambda c:c['id'])
def test_retained_real_source_predictions_and_negatives(monkeypatch,case):
    module=install(monkeypatch)
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    if case['status']=='refused':
        with pytest.raises(AttributeRequestError) as error:module.language.propose(case['raw'])
        assert error.value.reason==case['observed_reason']
    else:
        proposal=module.language.propose(case['raw']);doc=module.language.document(case['raw'],proposal)
        assert proposal['slots']['context']==case['expected_context']==case['observed_context']
        assert doc['request']['context']['bundle_id']=='context_22_v1'
        if case['id']=='C07':
            assert doc['hard_intent'];assert 'black' in json.dumps(doc['hard_intent']) and 'shorts' in json.dumps(doc['hard_intent'])
        tampered=copy.deepcopy(proposal);tampered['slots']['context']='social.date'
        with pytest.raises(AttributeRequestError):module.language.document(case['raw'],tampered)

@pytest.mark.parametrize('profile',['active_minilm_v2','occasion_expansion_v1'])
def test_identical_controlled_wardrobe_before_after(mixed,monkeypatch,profile):
    client,old,wearer,ids,_,_=mixed;module=install(monkeypatch,profile);sports_control(client,ids)
    records=[]
    for case in [c for c in BANK['cases'] if c['id'] in ('C01','C03','C06','C07','C14','C15','C16','C17','C18','C19','C20','C21','P03','P04','P05','P07','P11','P14','P15','P16','P32','P33')]:
        response=post(client,wearer,case['raw']);body=response.json()
        records.append(dict(case=case['id'],raw=case['raw'],http=response.status_code,body=body))
        if profile=='occasion_expansion_v1':
            assert response.status_code==201,(case['id'],response.text[:1300])
            assert body['provenance']['registered_wardrobe_selection']['semantic_proposal']['slots']['context']==case['observed_context']
            assert {i['garment_id'] for i in body['items']}<=set(ids.values())
            assert body['score_metadata']['weights']==[{'numerator':3,'denominator':5},{'numerator':1,'denominator':5},{'numerator':1,'denominator':5}]
            history=client.get('/api/v1/chats/'+body['chat_id'],headers={'X-Wardrobe-Profile-Id':wearer})
            assert history.status_code==200,history.text
            assert history.json()['recommendation']['provenance']==body['provenance']
            if case['id']=='C07':assert ids['Control sporty shorts'] in {i['garment_id'] for i in body['items']}
        elif case['id'].startswith('P') or case['id'] in ('C20','C21'):assert response.status_code==201,response.text
        else:assert response.status_code==422,response.text
    destination=os.getenv('SMART_WARDROBE_EXPANSION_API_EVIDENCE')
    if destination:
        root=Path(destination);root.mkdir(exist_ok=True,parents=True);(root/(profile+'.json')).write_text(json.dumps(records,indent=2))

def test_no_sporty_garments_cannot_become_verified_sportswear(mixed,monkeypatch):
    client,_,wearer,ids,_,_=mixed;install(monkeypatch);confirmed_control(client,ids)
    response=post(client,wearer,"I'm going to play volleyball.")
    assert response.status_code==200,response.text
    assert not response.json().get('items')
    assert response.json()['outcome'] in ('InsufficientEvidence','NoCompatibleOutfit','NoMatchingOutfit'),response.text

def test_capability_reads_are_model_free_and_reviewer_isolated(mixed,monkeypatch):
    client,*_=mixed;install(monkeypatch)
    from app.application.outfit_review import review_dispatch
    before=review_dispatch.capabilities()
    monkeypatch.setattr(models,'load',lambda:pytest.fail('Capability read loaded a model'))
    value=client.get('/api/v1/recommendations/capabilities').json()
    assert value['registered_wardrobe']['grammar_version']=='hybrid-semantic-intent-1.6.0'
    assert len(value['context_support']['situations'])==22
    assert len(value['context_ranking']['objectives'])==19
    assert review_dispatch.capabilities()==before

@pytest.mark.parametrize('case',BANK['heldout'],ids=lambda c:c['id'])
def test_frozen_heldout_expected_semantics_retained_replay(monkeypatch,case):
    module=install(monkeypatch)
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    if case['expected_context'] is None:
        with pytest.raises(AttributeRequestError):module.language.propose(case['raw'])
    else:
        proposal=module.language.propose(case['raw']);doc=module.language.document(case['raw'],proposal)
        assert proposal['slots']['context']==case['expected_context']
        if case['id']=='H24':assert 'black' in json.dumps(doc['hard_intent']) and 'shorts' in json.dumps(doc['hard_intent'])


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_EXPANSION_BROWSER')!='true',reason='Explicit real-browser verification opt-in')
def test_normal_consumer_browser_with_retained_genuine_nlp(mixed,monkeypatch):
    client,_,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_control(client,ids)
    from tests.test_active_minilm_registered import run_registered_browser
    root=Path(os.environ['SMART_WARDROBE_EXPANSION_BROWSER_EVIDENCE']);root.mkdir(parents=True,exist_ok=True)
    run_registered_browser(client,wearer,module,root,'occasion_expansion_v1')
    (root/'METHOD.json').write_text(json.dumps({'browser':'Actual Chrome / Next / authenticated disposable API','language':'Retained genuine dependency and 22-hypothesis MiniLM scores, no repeated model execution','live_wardrobe_modified':False}))


@pytest.mark.parametrize('case',[c for c in BANK['cases'] if c['id'].startswith('P')],ids=lambda c:c['id'])
def test_previous_catalogue_corpus_versioned_expectations(monkeypatch,case):
    module=install(monkeypatch)
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    if case['status']=='refused':
        with pytest.raises(AttributeRequestError) as error:module.language.propose(case['raw'])
        assert error.value.reason==case['observed_reason']
    else:
        proposal=module.language.propose(case['raw']);module.language.document(case['raw'],proposal)
        assert proposal['slots']['context']==case['observed_context']
        if case['id'] in ('P17','P19','P35'):
            assert case['expected_context'] is None  # preserved original 18-context expectation
            assert proposal['slots']['context']=='activity.sports_exercise'  # deliberate expanded-version expectation
