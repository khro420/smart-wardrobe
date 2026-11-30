"""Exposed retained NLP, evidence limits and authentic disposable integration."""
import copy,json,os,uuid
from dataclasses import replace
from fractions import Fraction as F
import pytest
from tests.recommender_quality_replay import BANK,install,discrepancies
from tests.recommender_language_replay import BANK as OLD,discrepancies as old_discrepancies
from app.development.mixed_wardrobe import semantic_dialogue as reader,semantic_conversation as original,core,context_selection
from app.domain.value_objects.attribute_conditions import AttributeRequestError
from app.application.recommendation import selection_assessment as assessment
from app.application.recommendation.quality_policy import QualityFashion
from tests.test_fashion_compatibility_v2 import frozen,scope
from tests.test_semantic_appearance import (mixed,bank,composition_boundary,category_api,
    language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,
    automatic_api,everyday_api,release,lifecycle,post)

@pytest.fixture(autouse=True)
def retained(monkeypatch):install(monkeypatch)

def document(raw):return reader.document(raw,reader.propose(raw))


def test_archived_registered_reader_and_current_dispatch(mixed,monkeypatch):
    from app.application.recommendation import registered_recommendations as live
    from app.application.recommendation import registered_recommendations_v1 as old
    from app.application.recommendation import registered_recommendations_v2 as new
    from app.api.assistant_models import AssistantRecommendationCreate
    client,store,pid,ids,_,_=mixed;owner=store.catalog['owner_id']
    monkeypatch.setenv(live.ENV,live.PROFILE)
    monkeypatch.setattr(live,'guarded_propose',new.language.propose)
    monkeypatch.setattr(live,'guarded_document',new.language.document)
    monkeypatch.setattr(old,'guarded_propose',old.language.propose)
    monkeypatch.setattr(old,'guarded_document',old.language.document)
    raw='I need black trousers.';key=uuid.uuid4().hex
    body=AssistantRecommendationCreate(request_text=raw,submission_key=key,wearer_profile_id=pid)
    first,status=old.submit(owner,body,pid);assert status==201
    assert first['provenance'][live.KEY]['version']==old.VERSION
    assert post(client,pid,raw,key).json()['id']==first['id']
    history=client.get('/api/v1/chats/'+first['chat_id'],headers={'X-Wardrobe-Profile-Id':pid})
    assert history.status_code==200,history.text
    assert history.json()['recommendation']['registered_wardrobe_display']==first['registered_wardrobe_display']
    action=first['registered_continuation']['next_action'];assert action
    child=post(client,pid,raw,action['submission_key'],refinement=action['refinement'])
    assert child.status_code==201,child.text
    assert child.json()['provenance'][live.KEY]['version']==old.VERSION
    fresh=post(client,pid,raw);assert fresh.status_code==201,fresh.text
    fresh=fresh.json();assert fresh['provenance'][live.KEY]['version']==new.VERSION
    assert fresh['registered_wardrobe_display']['decision']['evidence_assessment']['kind']=='request_facts_satisfied'
    caps=client.get('/api/v1/recommendations/capabilities').json()['registered_wardrobe']
    assert caps['grammar_version']=='hybrid-semantic-intent-1.4.3' and caps['selection_version']==new.VERSION
    assert all(i['garment_id'] in ids.values() for i in fresh['items'])
    assert post(client,pid,'I need jeans.',key).status_code==409
    assert live._reader(old.VERSION) is old and live._reader(new.VERSION) is new
    with pytest.raises(live.FixtureError):live._reader('unknown')
    handed_off=[]
    for case in BANK['cases']:
        if case['passed']:continue
        answer=post(client,pid,case['raw'])
        assert answer.status_code in (200,201),(case['id'],answer.text)
        result=answer.json()
        assert result['outcome'] in ('Selected','NoMatchingCandidates','InsufficientEvidence'),(case['id'],result)
        if result['outcome']=='Selected':
            proof=result['provenance'][live.KEY]
            assert proof['version']==new.VERSION
            assert all(i['garment_id'] in ids.values() for i in result['items'])
        handed_off.append(dict(id=case['id'],raw=case['raw'],result=result))
    if os.getenv('SMART_WARDROBE_FOLLOWUP_EVIDENCE'):
        from pathlib import Path
        (Path(os.environ['SMART_WARDROBE_FOLLOWUP_EVIDENCE'])/'RETAINED_AUTHENTICATED_HANDOFF.json').write_text(json.dumps(handed_off,indent=2))

@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_exposed_forty_replay(case):
    value=None
    try:value=document(case['raw'])
    except AttributeRequestError:pass
    assert not discrepancies(value,case['expected'])
    if value:
        for span in value['original_hard_spans']:assert case['raw'][span['start']:span['end']]==span['text']

@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_original_fresh_outcomes_are_preserved(case):
    value=None
    try:value=original.document(case['raw'],original.propose(case['raw']))
    except AttributeRequestError:pass
    assert (not discrepancies(value,case['expected']))==case['passed']

@pytest.mark.parametrize('case',OLD['cases'],ids=lambda c:c['id'])
def test_previous_retained_language(case):
    value=None
    try:value=document(case['raw'])
    except AttributeRequestError:pass
    assert not old_discrepancies(value,case['expected'])

def select(monkeypatch,rows,raw='Going shopping.',personal=None):
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:rows)
    ranking=assessment.AssessmentRanking(personal or dict(feedback=[],recent=[]))
    decision=(context_selection.select if 'shopping' in raw else core.select)(scope(),raw,'wearer',_fashion=QualityFashion,_quality=ranking)
    return decision,assessment.assess(decision,ranking)

def styles(values):return tuple(replace(r,snapshot=replace(r.snapshot,style_tags=values),declaration={**r.declaration,'style':list(values) if values else None}) for r in frozen())

def test_high_compatibility_does_not_turn_wrong_target_into_suitability(monkeypatch):
    decision,summary=select(monkeypatch,styles(('classic',)))
    assert decision['status']=='Selected'
    assert summary['kind']=='available_style_compromise'
    assert summary['pool']['maximum_alignment']=='0' and summary['pool']['exact_target_outfits']==0
    assert summary['actual_occasion_suitability']=='not_independently_established'
    assert 'prototype default' in summary['limits'][0]

def test_recorded_match_is_not_universal_suitability(monkeypatch):
    _,summary=select(monkeypatch,styles(('casual',)))
    assert summary['kind']=='recorded_target_match'
    assert summary['pool']['selected_alignment']=='1'
    assert 'not a verified judgment' in summary['explanation']

def test_unknown_information_is_not_called_a_proven_wardrobe_shortage(monkeypatch):
    decision,summary=select(monkeypatch,styles(None))
    assert decision['status']=='InsufficientEvidence'
    assert summary['kind']=='required_evidence_missing'
    assert summary['garment_ids']==[]

def test_mandatory_conditions_are_not_relaxed_to_find_a_compromise(monkeypatch):
    decision,summary=select(monkeypatch,styles(('classic',)),'I need a sporty outfit.')
    assert decision['status']=='NoMatchingCandidates'
    assert summary['kind']=='no_required_match' and summary['garment_ids']==[]

def test_neutral_request_does_not_invent_an_occasion(monkeypatch):
    _,summary=select(monkeypatch,frozen(),'Recommend an outfit.')
    assert summary['kind']=='ranked_combination' and summary['target'] is None


def test_preference_tradeoff_does_not_claim_a_wardrobe_shortage(monkeypatch):
    source=frozen();rows=[]
    for original,gid,labels,colour in [(source[0],'A',('casual',),'black'),(source[1],'B',('smart casual',),'black'),(source[2],'L',('casual',),'white')]:
        rows.append(replace(original,snapshot=replace(original.snapshot,garment_id=gid,style_tags=labels,primary_colour=colour),declaration={**original.declaration,'style':list(labels),'primary_colour':colour}))
    p=dict(recent=[],feedback=[dict(outfit=[['upper','B'],['lower','L']],verdict='like')])
    decision,summary=select(monkeypatch,rows,personal=p)
    assert decision['selected']['key']==[['upper','B'],['lower','L']]
    assert summary['kind']=='ranking_tradeoff'
    assert summary['pool']['maximum_alignment']=='1' and summary['pool']['selected_alignment']=='7/8'
    assert summary['comparison']['garment_ids']==['A','L']
    assert summary['explicit_outfit_rating_at_selection']=='like'


def test_optional_variety_keeps_score_vector_and_wish_state(monkeypatch):
    originals=frozen();rows=[]
    for original,gid in [(originals[0],'A'),(originals[0],'B'),(originals[2],'L'),(originals[2],'M')]:
        rows.append(replace(original,snapshot=replace(original.snapshot,garment_id=gid)))
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:rows)
    by_id={r.snapshot.garment_id:r for r in rows}
    def run(recent,independent=False):
        rank=assessment.AssessmentRanking(dict(recent=recent,feedback=[]),lambda k,o:core.optional_value(k,o,by_id,core.digest(scope()),independent))
        return core.select(scope(),'I need trousers, preferably black.','wearer',_fashion=QualityFashion,_quality=rank,independent=independent)
    first=run([]);second=run([dict(outfit=first['selected']['key'])])
    assert second['selected']['key']!=first['selected']['key']
    assert second['selected']['score']==first['selected']['score']
    assert second['optional']['state']==first['optional']['state']=='Satisfied'
    assert second['personalization']['optional_state_unchanged']
    assert second==run([dict(outfit=first['selected']['key'])],True)


def synthetic(case_id,replacements,monkeypatch):
    """Authored annotation mutations, not new model/generalization evidence."""
    from spacy.tokens import Doc
    from spacy.lang.en import English
    from tests.recommender_quality_replay import annotations
    from app.application.nlp.compositional_input_v1 import normalize
    from app.development.mixed_wardrobe import semantic_model,semantic_structured
    raw=next(c['raw'] for c in BANK['cases'] if c['id']==case_id)
    old=annotations()[normalize(raw)['normalized_text']]
    words=[replacements.get(t.text,t.text) for t in old]
    doc=Doc(English().vocab,words=words,spaces=[bool(t.whitespace_) for t in old],heads=[t.head.i for t in old],deps=[t.dep_ for t in old],pos=[t.pos_ for t in old],tags=[t.tag_ for t in old],lemmas=[replacements.get(t.text,t.lemma_) for t in old],sent_starts=[t.is_sent_start for t in old])
    parsed=semantic_model.load()[0]
    monkeypatch.setattr(semantic_model,'load',lambda:((lambda text:doc if text==doc.text else parsed(text)),None,None))
    monkeypatch.setattr(semantic_structured,'select',lambda a:dict(prediction=a['context'],grounded_candidates=[a['context']] if a['context']!='none' else [],unrestricted_prediction=a['context'] if a['context']!='none' else None))
    return doc.text


@pytest.mark.parametrize('case,change',[
    ('Q24',{'or':'and'}),('Q19',{'plain':'waterproof'}),('Q31',{'it':'he'}),
    ('Q05',{'i':'she'}),('Q22',{'they':'you'}),('Q29',{'only':'definitely'}),
    ('Q26',{'look':'appear'}),('Q24',{'i':'you'}),
])
def test_synthetic_ambiguity_unknowns_and_other_actors_refuse(monkeypatch,case,change):
    raw=synthetic(case,change,monkeypatch)
    with pytest.raises(AttributeRequestError):document(raw)


@pytest.mark.parametrize('case,change,expected',[
    ('Q24',{'grey':'red'},{'decision':'accept','context':'none','predicates':[{'attribute':'primary_colour','role':'upper','values':['white','red']}]}),
    ('Q19',{'black':'navy','plain':'stripe'},{'decision':'accept','context':'none','predicates':[{'attribute':'primary_colour','role':'upper','values':['navy']},{'attribute':'pattern','role':'upper','values':['stripe']}]}),
    ('Q25',{'sporty':'classic'},{'decision':'accept','context':'none','predicates':[{'attribute':'style','role':'all_selected','values':['classic']}]}),
    ('Q27',{'without':'with'},{'decision':'accept','context':'none','predicates':[{'attribute':'pattern','role':'upper','values':['stripe']},{'attribute':'sleeve_length','role':'upper','values':['wrist-length']}]}),
    ('Q40',{'prefer':'need'},{'decision':'accept','context':'academic.presentation','role':'presenter','predicates':[{'attribute':'primary_colour','role':'upper','values':['white']}]}),
    ('Q24',{'shirt':'jeans'},{'decision':'accept','context':'none','predicates':[{'attribute':'material','role':'lower','values':['denim']},{'attribute':'primary_colour','role':'lower','values':['white','grey']}]}),
])
def test_synthetic_binding_controls_preserve_values_and_polarity(monkeypatch,case,change,expected):
    raw=synthetic(case,change,monkeypatch);value=document(raw)
    assert not discrepancies(value,expected)
    if case=='Q40':assert value['optional'] is None


@pytest.mark.parametrize('case', ['Q22','Q29'])
def test_optional_relaxation_never_swallows_a_new_conditional_requirement(monkeypatch,case):
    from spacy.tokens import Doc
    from spacy.lang.en import English
    from tests.recommender_quality_replay import annotations
    from app.application.nlp.compositional_input_v1 import normalize
    from app.development.mixed_wardrobe import semantic_model,semantic_structured
    raw=next(c['raw'] for c in BANK['cases'] if c['id']==case)
    old=annotations()[normalize(raw)['normalized_text']];tokens=list(old)[:-1];n=len(tokens)
    main=next(t.i for t in reversed(tokens) if t.lemma_=='be')
    spaces=[bool(t.whitespace_) for t in tokens];spaces[-1]=True
    doc=Doc(English().vocab,words=[t.text for t in tokens]+['if','they','are','waterproof','.'],spaces=spaces+[True,True,True,False,False],
        heads=[t.head.i for t in tokens]+[n+2,n+2,main,n+2,main],deps=[t.dep_ for t in tokens]+['mark','nsubj','advcl','acomp','punct'],
        pos=[t.pos_ for t in tokens]+['SCONJ','PRON','AUX','ADJ','PUNCT'],tags=[t.tag_ for t in tokens]+['IN','PRP','VBP','JJ','.'],
        lemmas=[t.lemma_ for t in tokens]+['if','they','be','waterproof','.'],sent_starts=[t.is_sent_start for t in tokens]+[False]*5)
    parsed=semantic_model.load()[0]
    monkeypatch.setattr(semantic_model,'load',lambda:((lambda text:doc if text==doc.text else parsed(text)),None,None))
    monkeypatch.setattr(semantic_structured,'select',lambda a:dict(prediction=a['context'],grounded_candidates=[],unrestricted_prediction=None))
    with pytest.raises(AttributeRequestError):document(doc.text)

