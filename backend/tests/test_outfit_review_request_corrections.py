"""Explicit dependency controls and disposable assessment tests, not NLP accuracy."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
import json
from pathlib import Path
import pytest
from app.application.outfit_review import review_request_candidate as language
from app.application.outfit_review import request_assessment_candidate as assessment
from app.application.outfit_review import review_feedback,review_request
from tests.test_outfit_review_request_understanding import parsed,forbidden,event
from tests.test_outfit_review_request_feedback import active,env,source,no_execution,interpreted,body,evaluate


COLOUR='Do the colours of my outfit match?'
COLOUR_ROWS=[('AUX','do','aux',6),('DET','the','det',2),('NOUN','colour','nsubj',6),('ADP','of','prep',2),('PRON','my','poss',5),('NOUN','outfit','pobj',3),('VERB','match','ROOT',6),('PUNCT','?','punct',6)]
TRANSFORM='How can I make this outfit look more casual?'
TRANSFORM_ROWS=[('ADV','how','advmod',3),('AUX','can','aux',3),('PRON','I','nsubj',3),('VERB','make','ROOT',3),('DET','this','det',5),('NOUN','outfit','dobj',3),('VERB','look','xcomp',3),('ADV','more','advmod',8),('ADJ','casual','acomp',6),('PUNCT','?','punct',3)]
EXCLUDE='I need an outfit without trousers.'
EXCLUDE_ROWS=[('PRON','I','nsubj',1),('VERB','need','ROOT',1),('DET','an','det',3),('NOUN','outfit','dobj',1),('ADP','without','prep',3),('NOUN','trouser','pobj',4),('PUNCT','.','punct',1)]
ORIGINAL_INTERPRET=review_request.interpret


def cannot_compile(raw):raise ValueError('Compiler refusal retained')


def understanding(text,rows,root,**kwargs):
    with patch.object(review_request,'interpret',ORIGINAL_INTERPRET):
        return language.interpret(text,'','',parser=lambda raw:parsed(raw,rows,root),compiler=cannot_compile,**kwargs)


@pytest.mark.parametrize('noun_predicate',[False,True])
@pytest.mark.parametrize('upper',[False,True])
def test_colour_relational_predicate_survives_nominal_or_verbal_parser_shape(noun_predicate,upper):
    text=COLOUR.upper() if upper else COLOUR
    rows=deepcopy(COLOUR_ROWS);root=6
    if noun_predicate:
        rows[0]=('AUX','do','ROOT',0);rows[2]=('NOUN','colour','nsubj',0);rows[6]=('NOUN','match','dobj',0);root=0
    value=understanding(text,rows,root)
    assert value['fully_interpreted']
    assert {i['kind'] for i in value['intents']}=={'colour_coordination'}
    assert value['clauses']==value['occasions']==[]
    assert language.validate(value,value['sources'])==value


@pytest.mark.parametrize('text,rows,root',[
 ('Are my colours coordinated?',[('AUX','be','cop',3),('PRON','my','poss',2),('NOUN','colour','nsubj',3),('ADJ','coordinated','ROOT',3),('PUNCT','?','punct',3)],3),
 ('Do these colours match?',[('AUX','do','aux',3),('DET','these','det',2),('NOUN','colour','nsubj',3),('VERB','match','ROOT',3),('PUNCT','?','punct',3)],3),
])
def test_colour_paraphrases(text,rows,root):
    result=understanding(text,rows,root)
    assert result['fully_interpreted'] and result['intents'][0]['kind']=='colour_coordination'


@pytest.mark.parametrize('text,rows,root,direction,style',[
 (TRANSFORM,TRANSFORM_ROWS,3,'more','casual'),
 ('I want to dress less formally.',[('PRON','I','nsubj',1),('VERB','want','ROOT',1),('PART','to','aux',3),('VERB','dress','xcomp',1),('ADV','less','advmod',5),('ADV','formally','advmod',3),('PUNCT','.','punct',1)],1,'less','formal')
])
def test_relative_style_goal_is_not_promoted_to_mandatory_requirement(text,rows,root,direction,style):
    result=understanding(text,rows,root)
    assert result['fully_interpreted'] and result['clauses']==[]
    assert {i['kind'] for i in result['intents']}=={'style_transformation','improvement'}
    target=result['appearance_targets'][0]
    assert target['style']==style and target['direction']==direction and target['mandatory'] is False
    s=target['source'];assert text[s['start']:s['end']]==s['text']


EXCLUSIONS=[(EXCLUDE,EXCLUDE_ROWS,1),
 ('No trousers, please.',[('DET','no','det',1),('NOUN','trouser','ROOT',1),('PUNCT',',','punct',1),('INTJ','please','intj',1),('PUNCT','.','punct',1)],1),
 ('Avoid trousers.',[('VERB','avoid','ROOT',0),('NOUN','trouser','dobj',0),('PUNCT','.','punct',0)],0),
 ('I do not want to wear trousers.',[('PRON','I','nsubj',3),('AUX','do','aux',3),('PART','not','neg',3),('VERB','want','ROOT',3),('PART','to','aux',5),('VERB','wear','xcomp',3),('NOUN','trouser','dobj',5),('PUNCT','.','punct',3)],3)]


@pytest.mark.parametrize('text,rows,root',EXCLUSIONS)
def test_source_bound_category_exclusions(text,rows,root):
    result=understanding(text,rows,root)
    assert result['fully_interpreted'] and len(result['clauses'])==1
    group=result['clauses'][0]['document']['hard_intent']['conditions']['groups'][0]
    assert group==dict(role='lower',quantifier='none',conditions=[dict(attribute='category',operator='in',values=['trousers'])])


def test_optional_exclusion_retains_strength():
    text=EXCLUDE.replace('need','prefer');rows=deepcopy(EXCLUDE_ROWS);rows[1]=('VERB','prefer','ROOT',1)
    value=understanding(text,rows,1)
    assert value['clauses'][0]['optional'] is True
    assert value['clauses'][0]['document']['hard_intent'] is None


@pytest.mark.parametrize('extra,pos,lemma,dep,head',[('red','ADJ','red','amod',6),('cotton','NOUN','cotton','compound',6),('waterproof','ADJ','waterproof','amod',6)])
def test_exclusion_fallback_cannot_drop_same_member_modifiers(extra,pos,lemma,dep,head):
    text=EXCLUDE.replace('trousers',extra+' trousers');rows=deepcopy(EXCLUDE_ROWS)
    rows.insert(5,(pos,lemma,dep,6))
    assert not understanding(text,rows,1)['fully_interpreted']


def test_conditional_exclusion_is_not_an_instruction():
    text='If I need an outfit without trousers.'
    rows=[('SCONJ','if','mark',2),('PRON','I','nsubj',2),('VERB','need','ROOT',2),('DET','an','det',4),('NOUN','outfit','dobj',2),('ADP','without','prep',4),('NOUN','trouser','pobj',5),('PUNCT','.','punct',2)]
    assert not understanding(text,rows,2)['fully_interpreted']


def test_quoted_rule_is_not_owner_requirement():
    text='"Avoid trousers."'
    rows=[('PUNCT','"','punct',1),('VERB','avoid','ROOT',1),('NOUN','trouser','dobj',1),('PUNCT','.','punct',1),('PUNCT','"','punct',1)]
    assert not understanding(text,rows,1)['fully_interpreted']


PRESENTATION='does this outfit look suitable for my academic presentation?'
PRESENTATION_ROWS=[('AUX','do','aux',3),('DET','this','det',2),('NOUN','outfit','nsubj',3),('VERB','look','ROOT',3),('ADJ','suitable','acomp',3),('ADP','for','prep',4),('PRON','my','poss',8),('ADJ','academic','amod',8),('NOUN','presentation','pobj',5),('PUNCT','?','punct',3)]


def test_possessive_event_recovers_context_but_does_not_invent_presenter_role():
    def unknown(text):raise ValueError('Role missing')
    value=understanding(PRESENTATION,PRESENTATION_ROWS,3,occasion_reader=unknown,proposal_reader=lambda raw:dict(slots=dict(context='academic.presentation')))
    assert value['occasions'][0]['interpretation']['context']=='academic.presentation'
    assert value['occasions'][0]['interpretation']['role']=='unspecified'
    assert len(value['unresolved'])==1 and 'giving' in value['unresolved'][0]['reason']
    assert value['occasions'][0]['interpretation']['dress_code'] is None


def test_relative_clause_establishes_presenter_with_exact_event_span():
    text='Is this appropriate for a presentation I am giving?'
    rows=[('AUX','be','ROOT',0),('PRON','this','nsubj',0),('ADJ','appropriate','acomp',0),('ADP','for','prep',2),('DET','a','det',5),('NOUN','presentation','pobj',3),('PRON','I','nsubj',8),('AUX','be','aux',8),('VERB','give','relcl',5),('PUNCT','?','punct',0)]
    # Also exercise the copular review frame rather than treating be as a
    # clothing command. The candidate must cover the complete review wrapper.
    def unknown(text):raise ValueError('Legacy role needs wrapper')
    value=understanding(text,rows,0,occasion_reader=unknown,proposal_reader=lambda raw:dict(slots=dict(context='academic.presentation')))
    assert value['occasions'] and value['occasions'][0]['interpretation']['role']=='presenter'
    assert value['fully_interpreted']


def formal_body():
    value=body();value['occasion']='';value['requirements']=''
    for n,g in enumerate(value['garments']):
        g.update(category='top' if n==0 else 'trousers',style=dict(state='observed',values=['formal']),pattern=dict(state='observed',values=['plain']),colours=dict(state='observed',values=['white' if n==0 else 'black']))
    value['garments'][0].update(sleeve_length=dict(state='observed',values=['long']),sleeve_state=dict(state='observed',values=['not_rolled']))
    return value


def candidate_result(active,monkeypatch,interpreted,value,semantic):
    # Existing authenticated route/store/confirmation, on disposable storage.
    # Request interpretation alone is a fixed dependency control.
    original=review_feedback.build
    reader=SimpleNamespace(interpret=lambda *args:deepcopy(semantic),validate=language.validate)
    def candidate(*args):
        return original(*args,request_reader=reader,assessment_version=assessment.VERSION,appearance_reader=assessment.evaluate)
    monkeypatch.setattr(review_feedback,'build',candidate)
    submitted=deepcopy(value)
    submitted['occasion_review'].update(goal_text=value['goal'],occasion_text=value['occasion'],requirements_text=value['requirements'])
    if value['requirements']:submitted['occasion_review']['requirements_state']='unresolved'
    return evaluate(active,submitted)['occasion_feedback']


@pytest.mark.parametrize('kind',['colour','transform','exclusion'])
def test_complete_request_to_assessment_handoff(active,interpreted,monkeypatch,kind):
    text,rows,root={'colour':(COLOUR,COLOUR_ROWS,6),'transform':(TRANSFORM,TRANSFORM_ROWS,3),'exclusion':(EXCLUDE,EXCLUDE_ROWS,1)}[kind]
    value=formal_body();value['goal']=text
    semantic=understanding(text,rows,root)
    before=deepcopy(value)
    result=candidate_result(active,monkeypatch,interpreted,value,semantic)
    assert value==before and result['version']==assessment.VERSION
    evaluation=result['review_assessment']['appearance_evaluation'];p=result['presentation']
    assert not evaluation['clarifications'] and not result['review_assessment']['request']['unresolved']
    if kind=='colour':
        assert [d['dimension'] for d in evaluation['dimensions']]==['colour']
        assert 'black and white' in p['summary'] and 'partial' not in p['summary']
    elif kind=='transform':
        assert 'more casual' in p['summary'] and 'rolling' in p['improvement'] and 'trousers' in p['improvement']
        assert 'item1.sleeve_length' in str(evaluation['advice'])
        assert all(d['dimension'] in ('style','appearance_target') for d in evaluation['dimensions'])
    else:
        assert result['review_assessment']['requirements'][0]['truth'] is False
        assert 'conflicts' in p['summary'] and 'trousers' in p['explanation']


def test_presentation_clarification_is_specific_and_explicit(active,interpreted,monkeypatch):
    value=formal_body();value['goal']=PRESENTATION
    def unknown(text):raise ValueError('Role missing')
    semantic=understanding(PRESENTATION,PRESENTATION_ROWS,3,occasion_reader=unknown,proposal_reader=lambda raw:dict(slots=dict(context='academic.presentation')))
    result=candidate_result(active,monkeypatch,interpreted,value,semantic)
    assert 'giving this presentation or attending' in result['presentation']['improvement']
    assert result['review_assessment']['appearance_evaluation']['clarifications']


def test_original_versions_remain_default_and_candidate_is_offline():
    assert review_request.VERSION=='outfit-review-request-1.0.0'
    assert review_feedback.VERSION=='active-review-request-feedback-1.2.0'
    import inspect
    from app.api import outfit_review_active_routes
    assert 'request_assessment_candidate' not in inspect.getsource(outfit_review_active_routes)


def test_question_is_not_promoted_to_category_prohibition():
    text='No trousers?';rows=[('DET','no','det',1),('NOUN','trouser','ROOT',1),('PUNCT','?','punct',1)]
    assert not understanding(text,rows,1)['fully_interpreted']


def test_colour_scope_keeps_simultaneous_mandatory_conditions(active,interpreted,monkeypatch):
    value=formal_body();value.update(goal=COLOUR,requirements='No trousers, please.')
    semantic=understanding(COLOUR,COLOUR_ROWS,6)
    condition=understanding(*EXCLUSIONS[1])['clauses'][0]
    condition['source']['field']='requirements'
    semantic['sources']['requirements']=value['requirements'];semantic['clauses'].append(condition)
    semantic['intents'].append(dict(kind='clothing_requirement',source=condition['source'],covered=True))
    semantic['identity_sha256']=language.digest({k:v for k,v in semantic.items() if k!='identity_sha256'})
    result=candidate_result(active,monkeypatch,interpreted,value,semantic)
    ev=result['review_assessment']['appearance_evaluation']
    assert [d['dimension'] for d in ev['dimensions']]==['requirements','colour']
    assert 'conflicts' in result['presentation']['summary']


@pytest.mark.parametrize('optional',[False,True])
def test_unknown_material_remains_unresolved_not_dropped(active,interpreted,monkeypatch,optional):
    value=formal_body();value.update(goal=COLOUR,requirements='Cotton required')
    semantic=understanding(COLOUR,COLOUR_ROWS,6);semantic['sources']['requirements']=value['requirements']
    predicate=dict(attribute='material',operator='contains_any',values=['cotton'])
    slot=dict(role='upper',quantifier='exists')
    document=dict(request={},hard_intent=None,optional={**slot,'predicates':[predicate]} if optional else None)
    if not optional:document['hard_intent']=dict(conditions=dict(groups=[{**slot,'conditions':[predicate]}]))
    semantic['clauses'].append(dict(source=dict(field='requirements',start=0,end=15,text='Cotton required'),document=document,optional=optional))
    semantic['clauses'][0]['source']['end']=len(value['requirements'])
    semantic['identity_sha256']=language.digest({k:v for k,v in semantic.items() if k!='identity_sha256'})
    result=candidate_result(active,monkeypatch,interpreted,value,semantic)
    assert result['review_assessment']['requirements'][0]['truth'] is None
    ev=result['review_assessment']['appearance_evaluation']
    assert bool(ev['clarifications']) is not optional
    if not optional:assert 'garment label' in result['presentation']['improvement']


def test_existing_compiled_or_same_member_algebra_is_retained_exactly():
    raw='I need a black shirt or a striped shirt.'
    # The established compiler owns this clause; the new frame must not
    # flatten the two attributes or turn the alternative into two garments.
    document=dict(request={},hard_intent=dict(conditions=dict(groups=[dict(role='upper',quantifier='exists',conditions=[dict(attribute='primary_colour',operator='in',values=['black','white']),dict(attribute='pattern',operator='in',values=['striped'])])])),optional=None)
    def compiler(text):assert text==raw;return deepcopy(document)
    rows=[('VERB','need','ROOT',0)]
    # Single-token test document covers the whole source as in the historical
    # delegation controls; it is not an assertion about the actual NLP parse.
    from tests.test_outfit_review_request_understanding import Token
    token=Token(raw,0,0,'VERB','need','ROOT')
    class Sentence(list):pass
    sent=Sentence([token]);sent.root=token
    doc=SimpleNamespace(sents=[sent])
    result=language.interpret(raw,'','',parser=lambda text:doc,compiler=compiler)
    assert result['fully_interpreted'] and result['clauses'][0]['document']==document


def test_transformation_cannot_suggest_violating_a_satisfied_mandatory_style(active,interpreted,monkeypatch):
    value=formal_body();value.update(goal=TRANSFORM,requirements='Formal required')
    semantic=understanding(TRANSFORM,TRANSFORM_ROWS,3);semantic['sources']['requirements']=value['requirements']
    group=dict(role='all_selected',quantifier='all_present',conditions=[dict(attribute='style',operator='contains_any',values=['formal'])])
    semantic['clauses'].append(dict(source=dict(field='requirements',start=0,end=len(value['requirements']),text=value['requirements']),document=dict(request={},hard_intent=dict(conditions=dict(groups=[group])),optional=None)))
    semantic['identity_sha256']=language.digest({k:v for k,v in semantic.items() if k!='identity_sha256'})
    result=candidate_result(active,monkeypatch,interpreted,value,semantic)
    assert result['review_assessment']['requirements'][0]['truth'] is True
    assert 'Keep the mandatory style requirement' in result['presentation']['improvement']
    assert not result['review_assessment']['appearance_evaluation']['advice']


def test_changed_target_and_request_identities_refuse():
    result=understanding(TRANSFORM,TRANSFORM_ROWS,3)
    changed=deepcopy(result);changed['appearance_targets'][0]['source']['text']='formal'
    with pytest.raises(ValueError,match='identity changed'):language.validate(changed,result['sources'])
    with pytest.raises(ValueError,match='another request'):language.validate(result,{**result['sources'],'goal':'Another question'})


RETAINED=json.loads((Path(__file__).parent/'fixtures/reviewer_request_dependency_development.json').read_text())['cases']


@pytest.mark.parametrize('case',RETAINED,ids=lambda c:c['id'])
def test_demonstrated_real_dependency_boundaries_without_model_reexecution(case):
    raw=case['input']['goal'];tokens=case['tokens']
    rows=[(t['pos'],t['lemma'],t['dep'],t['head']) for t in tokens]
    root=next(i for i,t in enumerate(tokens) if t['dep']=='ROOT')
    doc=parsed(raw,rows,root)
    for token,saved in zip(doc,tokens):
        assert token.text==saved['text'] and token.idx==saved['start']
        token.tag_=saved['tag']
    def activity(raw):raise ValueError('Retained old activity/role refusal')
    def proposal(raw):
        value=next(t for t in case['model_contexts'] if t['source']==raw)
        return dict(slots=dict(context=value['context']))
    # N24's old compiler accepted a mandatory prohibition. Prove the candidate
    # refuses the question even when the old compiler returns that document.
    def compiler(text):
        if case['id']=='N24':
            return dict(request={},hard_intent=dict(conditions=dict(groups=[dict(role='lower',quantifier='none',conditions=[dict(attribute='category',operator='in',values=['trousers'])])])),optional=None)
        raise ValueError('Retained compiler refusal')
    value=language.interpret(raw,'','',parser=lambda text:doc,compiler=compiler,occasion_reader=activity,proposal_reader=proposal)
    expected=case['expected']
    assert value['fully_interpreted']==expected['fully_interpreted']
    assert set(expected['required_intents'])<={r['kind'] for r in value['intents'] if r['covered']}
    for key in ('context','role'):
        if key in expected:assert any(e['interpretation'][key]==expected[key] for e in value['occasions'])
    if expected.get('question_not_prohibition'):assert not value['clauses']
    if 'target' in expected:assert value['appearance_targets'][0]['style']==expected['target']
    if 'category' in expected:assert value['clauses'][0]['document']['hard_intent']['conditions']['groups'][0]['quantifier']=='none'
    if 'optional_style' in expected:assert value['clauses'][0]['optional'] is True
