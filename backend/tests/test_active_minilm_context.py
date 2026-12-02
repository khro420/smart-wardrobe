"""Consumer semantic fallback: source/role authority, provenance and rollback.

Controlled dependency documents and mocked score matrices are software checks,
not fresh pretrained-model accuracy evidence. Genuine runs are separate.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace as N
import json
import pytest
from spacy.lang.en import English
from spacy.tokens import Doc
from app.development.mixed_wardrobe import semantic_active as active,semantic_general as stable,semantic_model as models
from app.application.recommendation import registered_recommendations as dispatch
from app.domain.value_objects.attribute_conditions import AttributeRequestError
from tests.recommender_language_replay import install,BANK
from tests.test_semantic_structured import projection


def matrix(context='ceremony.wedding',*,e=5,c=-4,n=-1):
    return {'labels':{'contradiction':0,'entailment':1,'neutral':2},'rows':[
        dict(context=k,entailment=e if k==context else -4,contradiction=c if k==context else 5,neutral=n if k==context else 0,
            entailment_minus_neutral=e-n if k==context else -4,
            entailment_minus_contradiction=e-c if k==context else -9) for k in models.CONTEXTS]}


@pytest.fixture
def controlled(monkeypatch):
    text='I am attending a marriage ceremony.'
    words=['i','am','attending','a','marriage','ceremony','.']
    doc=Doc(English().vocab,words=words,spaces=[True,True,True,True,True,False,False],
        heads=[2,2,2,5,5,2,2],deps=['nsubj','aux','ROOT','det','compound','dobj','punct'],
        pos=['PRON','AUX','VERB','DET','NOUN','NOUN','PUNCT'],
        tags=['PRP','VBP','VBG','DT','NN','NN','.'],lemmas=['i','be','attend','a','marriage','ceremony','.'])
    def parse(raw):return doc if raw==text.lower() else English().make_doc(raw)
    monkeypatch.setattr(models,'ready',lambda:True)
    monkeypatch.setattr(models,'load',lambda:(parse,None,None))
    calls=[]
    monkeypatch.setattr(active,'score',lambda premise:(calls.append(premise) or matrix()))
    return text,doc,calls


def test_strong_model_context_becomes_executable_without_an_original_keyword(controlled):
    text,_,calls=controlled
    with pytest.raises(AttributeRequestError):stable.source.analyze(text)
    p=active.propose(text);document=active.document(text,p)
    assert p['analysis']['context']=='ceremony.wedding'
    assert document['request']['context']['situation']['values']==['ceremony.wedding']
    assert document['semantic_metadata']['context_provenance']=='semantic_fallback'
    assert document['hard_intent'] is None and document['optional'] is None
    assert document['request']['context']['role']['state']=='Unspecified'
    assert len(calls)==1  # Independent source validation reuses authenticated scores.
    for ref in document['original_context_spans']:assert text[ref['start']:ref['end']]==ref['text']


@pytest.mark.parametrize('field',['context','scores','signature','source','policy'])
def test_changed_model_proposals_fail_source_validation(controlled,field):
    text,_,_=controlled;p=active.propose(text)
    if field=='context':p['analysis']['context']='social.date';p['slots']['context']='social.date'
    elif field=='scores':p['analysis']['context_resolution']['evidence']['scores']['rows'][0]['entailment']=100
    elif field=='signature':p['analysis']['context_resolution']['evidence']['signature']='0'*64
    elif field=='source':p['source_text']='another request'
    else:p['analysis']['context_resolution']['evidence']['policy_sha256']='0'*64
    with pytest.raises(AttributeRequestError):active.document(text,p)


def test_wrong_source_cannot_reuse_an_authenticated_semantic_proposal(controlled):
    text,_,_=controlled;p=active.propose(text)
    with pytest.raises(AttributeRequestError):active.document(text+' Please.',p)


def test_contradicted_competitor_does_not_win_from_negative_neutral_logit():
    scores=matrix('ceremony.wedding');bad=next(x for x in scores['rows'] if x['context']=='social.date')
    bad.update(entailment=0,neutral=-20,contradiction=10,entailment_minus_neutral=20,entailment_minus_contradiction=-10)
    assert active.decide(scores,active.policy()['thresholds'])['context']=='ceremony.wedding'


@pytest.mark.parametrize('kind',['weak','contradicted','tie'])
def test_low_or_competing_evidence_does_not_guess_a_context(kind):
    scores=matrix()
    first=scores['rows'][0]
    if kind=='weak':first.update(entailment_minus_neutral=0,entailment_minus_contradiction=0)
    elif kind=='contradicted':first.update(entailment_minus_neutral=10,entailment_minus_contradiction=-1)
    else:
        peer=scores['rows'][1];peer.update(entailment_minus_neutral=first['entailment_minus_neutral'],entailment_minus_contradiction=first['entailment_minus_contradiction'])
    result=active.decide(scores,active.policy()['thresholds'])
    assert not result['accepted'] and result['context']=='none'


def test_uncalibrated_policy_cannot_admit_fallback(controlled,monkeypatch):
    text,_,calls=controlled
    monkeypatch.setattr(active,'policy',lambda:{'status':'uncalibrated'})
    with pytest.raises(AttributeRequestError,match='semantic_context_policy_unavailable'):active.propose(text)
    assert calls==[]


def test_known_casual_cue_cannot_cover_an_unsupported_athletic_activity(monkeypatch):
    raw='I am going to practise tennis with my friends.'
    words=['i','am','going','to','practise','tennis','with','my','friends','.']
    doc=Doc(English().vocab,words=words,spaces=[True]*8+[False,False],
        heads=[2,2,2,4,2,4,4,8,6,2],
        deps=['nsubj','aux','ROOT','aux','xcomp','dobj','prep','poss','pobj','punct'],
        pos=['PRON','AUX','VERB','PART','VERB','NOUN','ADP','PRON','NOUN','PUNCT'],
        tags=['PRP','VBP','VBG','TO','VB','NN','IN','PRP$','NNS','.'],
        lemmas=['i','be','go','to','practise','tennis','with','my','friend','.'])
    monkeypatch.setattr(models,'ready',lambda:True)
    monkeypatch.setattr(models,'load',lambda:(lambda t:doc if t==raw.lower() else English().make_doc(t),None,None))
    monkeypatch.setattr(active,'score',lambda *_:pytest.fail('Known context must not invoke NLI'))
    for module in (stable,active):
        with pytest.raises(AttributeRequestError):module.source.analyze(raw,**({'resolver':active.resolver()} if module is active else {}))


@pytest.mark.parametrize('case',BANK['cases'],ids=lambda r:r['id'])
def test_existing_retained_meanings_are_preserved_without_fresh_model_inference(monkeypatch,case):
    install(monkeypatch)
    monkeypatch.setattr(active,'score',lambda *_:pytest.fail('Existing deterministic cases must not execute NLI'))
    raw=case['raw']
    def run(module):
        try:return projection(module.document(raw,module.propose(raw)))
        except AttributeRequestError as e:return {'refusal':e.status}
    assert run(active)==run(stable)


@pytest.mark.parametrize('profile,expected',[('stable_source_v1','registered-wardrobe-quality-1.2.1'),('active_minilm_v1','registered-wardrobe-quality-1.3.0')])
def test_consumer_activation_and_configuration_only_rollback(monkeypatch,profile,expected):
    monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,profile)
    assert dispatch.active().VERSION==expected
    assert dispatch._reader('registered-wardrobe-quality-1.2.1').language is stable
    assert dispatch._reader('registered-wardrobe-quality-1.3.0').language is active


def test_invalid_profile_fails_closed_and_default_stays_stable(monkeypatch):
    monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.delenv(dispatch.SEMANTIC_ENV,raising=False)
    assert dispatch.active().language is stable
    monkeypatch.setenv(dispatch.SEMANTIC_ENV,'unknown')
    with pytest.raises(ValueError):dispatch.active()


def test_checkpoint_resource_authority_is_exact_and_does_not_allow_arbitrary_changes():
    from app.application.recommendation.registered_archive_resources import accepts_resources
    p=Path(__file__).parents[1]/'app/application/recommendation/config/registered_pre_minilm_resources.v1.json'
    original=json.loads(p.read_text())['resources']['registered-wardrobe-quality-1.2.1']
    assert accepts_resources(original,{},'registered-wardrobe-quality-1.2.1')
    wrong=deepcopy(original);wrong['grammar_sha256']='0'*64
    assert not accepts_resources(wrong,{},'registered-wardrobe-quality-1.2.1')


def test_rollback_command_and_frozen_consumer_identity_are_documented():
    root=Path(__file__).parents[2]
    command='ROLLBACK SMART WARDROBE NLP TO PRE-ACTIVE-MINILM V1'
    assert command in (root/'AGENTS.md').read_text()
    assert command in (root/'docs/NLP_SEMANTIC_FALLBACK_ROLLBACK.md').read_text()
    assert stable.GRAMMAR=='hybrid-semantic-intent-1.4.5'


@pytest.mark.parametrize('loaded,available,permitted',[(False,7,False),(False,8,True),(True,1.9,False),(True,2,True)])
@pytest.mark.parametrize('version',[5,6,7])
def test_new_execution_retains_preload_and_runtime_memory_admission(monkeypatch,loaded,available,permitted,version):
    import importlib
    runner=importlib.import_module('app.application.recommendation.registered_recommendations_v'+str(version))
    import psutil
    events=[]
    class Model:
        def parameters(self):return iter([N(device=N(type='cpu'))])
        def register_forward_pre_hook(self,hook):
            events.append('hook');return N(remove=lambda:events.append('removed'))
    def load():return None,None,Model()
    load.cache_info=lambda:N(currsize=int(loaded))
    monkeypatch.setattr(models,'load',load)
    monkeypatch.setattr(models,'ready',lambda:events.append('ready'))
    monkeypatch.setattr(psutil,'virtual_memory',lambda:N(available=available*2**30))
    if permitted:
        assert runner._guarded_cpu(lambda:42)==42
        assert events==['ready','hook','removed']
    else:
        with pytest.raises(runner.FixtureError,match='SemanticResourceUnavailable'):runner._guarded_cpu(lambda:42)
        assert events==[]


@pytest.mark.parametrize('version',[5,6,7])
def test_runtime_hook_is_removed_after_interpretation_failure(monkeypatch,version):
    import importlib
    runner=importlib.import_module('app.application.recommendation.registered_recommendations_v'+str(version))
    import psutil
    events=[]
    class Model:
        def parameters(self):return iter([N(device=N(type='cpu'))])
        def register_forward_pre_hook(self,hook):return N(remove=lambda:events.append('removed'))
    monkeypatch.setattr(models,'load',lambda:(None,None,Model()))
    monkeypatch.setattr(models,'ready',lambda:None)
    monkeypatch.setattr(psutil,'virtual_memory',lambda:N(available=9*2**30))
    with pytest.raises(ValueError,match='controlled failure'):
        runner._guarded_cpu(lambda:(_ for _ in ()).throw(ValueError('controlled failure')))
    assert events==['removed']
