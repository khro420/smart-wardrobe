"""Conversational boundary and assessment CPU controls, not NLP accuracy."""
from copy import deepcopy
import json,os
from pathlib import Path
import pytest
from tests.test_outfit_review_request_feedback import no_execution,active,env,source
from tests.test_reviewer_completion import temporary
from tests.test_reviewer_colour_feedback import body
from tests.test_reviewer_comprehensive_feedback import setup,fixture,FIXTURES
from tests.reviewer_conversation_controls import interpret,controls,CONTROLS
from app.application.outfit_review import review_request_v127 as reader,review_feedback_v147 as feedback,review_dispatch,review_reference
pytestmark=pytest.mark.usefixtures('no_execution')


@pytest.mark.parametrize('name',list(CONTROLS))
def test_single_parse_meanings_keep_source_and_do_not_create_spurious_requirements(name):
    q=interpret(name);assert reader.validate(q,q['sources'])==q
    if name=='partial_role':assert q['occasions'][0]['interpretation']['context']=='academic.presentation' and q['unresolved']
    else:assert not q['unresolved'],q['unresolved']
    if name not in ('existential','sleeves_permission','preference_acceptance'):assert q['clauses']==[]
    if name=='attendee':assert q['occasions'][0]['interpretation']['role']=='attendee' and q['occasions'][0]['interpretation']['excluded_roles']==['presenter']
    if name=='interviewer':assert q['occasions'][0]['interpretation']['context']=='review.interview' and q['occasions'][0]['interpretation']['role']=='interviewer'


@pytest.mark.parametrize('name',list(CONTROLS))
def test_complete_authenticated_request_handoff_preserves_confirmed_inventory(temporary,monkeypatch,name):
    row=next(r for r in controls() if r['id']=='CPU_'+name);client,store,photo,_=temporary
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CONVERSATION);monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    v=body(row);v['review_request_version']=reader.VERSION;response=client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=v);assert response.status_code==200,response.text
    result=response.json();f=result['occasion_feedback'];a=f['review_assessment'];e=a['appearance_evaluation'];text=' '.join(f['presentation'].get(k,'') for k in ('summary','explanation','improvement'))
    assert f['version']==feedback.VERSION and e['scores'] is None and f['assessment']['inventory'][0]['category']=='shirt'
    if name in ('opinion','complement','decision'):assert not e['clarifications'] and not a['requirements']
    if name=='decision':assert not e['restriction_bindings'] and 'optional' in e['overall'].lower()
    if name=='colour_link':assert {d['dimension'] for d in e['dimensions']}=={'colour'}
    if name=='existential':assert a['requirements'][0]['quantifier']=='exists' and a['requirements'][0]['truth'] is False and 'At least one garment' in text
    if name=='sleeves_permission':assert a['requirements'][0]['truth'] is True and {d['dimension'] for d in e['dimensions']}=={'requirements'}
    if name=='alternative':assert 'plain counterpart' in text and not e['clarifications'] and not a['requirements']
    if name=='keep_both':assert not e['advice'] and len(e['restriction_bindings'][0]['garment_ids'])==2
    if name=='keep_colours':assert e['advice'][0]['preserved_attributes']==['colours'] and 'same blue and grey' in text
    if name=='appreciation_goal':assert row['request']['appearance_targets'][0]['style']=='smart_casual' and e['advice'] and 'smarter' in text
    if name=='partial_role':assert 'more professional' in text and e['advice'] and e['advice'][0]['garment_ids']==[row['garments'][1]['id']] and e['clarifications']
    if name=='preference_acceptance':assert a['requirements'][0]['optional'] and 'explicitly said' in text and not e['advice']
    if name=='interviewer':assert 'conducting an interview' in text and 'being interviewed' not in text and 'job interview' not in text
    target=os.getenv('SMART_WARDROBE_CONVERSATION_RESULTS')
    if target:Path(target,name+'.json').write_text(json.dumps(result,indent=2),encoding='utf8')


@pytest.mark.parametrize('case',FIXTURES,ids=lambda x:x['id'])
def test_existing_fact_bindings_and_inventory_are_not_mutated(case):
    a=setup(case);before=deepcopy(a);f=feedback.evaluate(*a);assert a==before and f['scores'] is None
    ids={g['id'] for g in a[1]}
    for d in f['dimensions']:assert set(d['garment_ids'])<=ids


def test_both_is_cardinality_bound_not_an_alias_for_any_number_of_garments():
    a=setup(fixture('formal_shirt_trousers'));selector=dict(role='all_selected',category=None,explicit_group=True,required_count=2,reference_attributes=[])
    assert len(review_reference.bind([selector],a[1],a[2])[0])==2
    assert review_reference.bind([selector],a[1][:1],a[2])[1]


@pytest.mark.parametrize('raw,rows,root',[
 ('Should I change my engine?', [('AUX','should','aux',2),('PRON','I','nsubj',2),('VERB','change','ROOT',2),('PRON','my','poss',4),('NOUN','engine','dobj',2),('PUNCT','?','punct',2)],2),
 ('I want a smarter phone.', [('PRON','I','nsubj',1),('VERB','want','ROOT',1),('DET','a','det',4),('ADJ','smart','amod',4),('NOUN','phone','dobj',1),('PUNCT','.','punct',1)],1)])
def test_conversation_does_not_borrow_the_current_outfit_to_accept_an_unrelated_subject(raw,rows,root):
    from tests.test_outfit_review_request_understanding import parsed
    from tests.reviewer_conversation_controls import unavailable
    doc=parsed(raw,rows,root)
    for t in doc:
        if t.lower_=='smarter':t.tag_='JJR'
    q=reader.interpret(raw,'','',parser=lambda _:doc,compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert q['unresolved'] and not q['appearance_targets']


def test_proposed_counterpart_is_never_added_to_the_confirmed_inventory():
    row=next(r for r in controls() if r['id']=='CPU_alternative');q=row['request']
    assert len(q['clauses'])==0 and any(c.get('meaning',{}).get('proposals') for c in q['components'])
    assert all(g['pattern']['values']!=['plain'] for g in row['garments'])


def test_historical_dispatch_stays_available_with_conversation_inactive(monkeypatch):
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.SCENARIO)
    assert review_dispatch.capabilities()['request_feedback_version']=='active-review-request-feedback-1.4.6'
    with pytest.raises(ValueError):review_dispatch.resolve(review_dispatch.CONVERSATION)


@pytest.mark.parametrize('raw,rows,root',[
 ('Would this outfit look smarter if I wore a shirt?', [('AUX','would','aux',3),('DET','this','det',2),('NOUN','outfit','nsubj',3),('VERB','look','ROOT',3),('ADJ','smart','acomp',3),('SCONJ','if','mark',7),('PRON','I','nsubj',7),('VERB','wear','advcl',3),('DET','a','det',9),('NOUN','shirt','dobj',7),('PUNCT','?','punct',3)],3),
 ('My shirt must stay home.', [('PRON','my','poss',1),('NOUN','shirt','nsubj',3),('AUX','must','aux',3),('VERB','stay','ROOT',3),('ADV','home','advmod',3),('PUNCT','.','punct',3)],3)])
def test_conversation_does_not_swallow_a_conditional_clothing_choice_or_an_unaccounted_destination(raw,rows,root):
    from tests.test_outfit_review_request_understanding import parsed
    from tests.reviewer_conversation_controls import unavailable
    doc=parsed(raw,rows,root)
    for t in doc:
        if t.lower_=='smarter':t.tag_='JJR'
    q=reader.interpret(raw,'','',parser=lambda _:doc,compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert q['unresolved'] and not q['restrictions'] and not q['clauses']


def test_conversational_goal_cannot_replace_a_mandatory_conflict_or_unknown_verdict():
    row=next(r for r in controls() if r['id']=='CPU_appreciation_goal')
    a=list(setup(fixture('formal_shirt_trousers')));a[0]['request']=row['request']
    for truth in (False,None):
        a[0]['requirements']=[dict(text='Independent mandatory condition',optional=False,truth=truth,role='lower',quantifier='exists',predicates=[dict(attribute='palette_colour' if truth is False else 'material',operator='contains_any',values=['beige'] if truth is False else ['cotton'])],applicable_items=['item2'],evidence_refs=['item2.colours'],identity_sha256='a'*64,source=dict(field='requirements',start=0,end=1,text='x'))]
        v=feedback.evaluate(*a);assert 'mandatory clothing requirement' in v['overall'] and not v['advice']


EXPOSED=json.loads(Path(__file__).with_name('fixtures').joinpath('reviewer_conversation_exposed.json').read_text(encoding='utf8'))['cases']


@pytest.mark.parametrize('row',EXPOSED,ids=lambda r:r['id'])
def test_real_single_batch_retained_syntax_and_semantics_match_original_expectations_after_corrections(row):
    from tests.reviewer_conversation_validation import replay,discrepancies
    q=replay(row);assert reader.validate(q,q['sources'])==q
    assert not discrepancies(q,row['expected'])


@pytest.mark.parametrize('row',EXPOSED,ids=lambda r:r['id'])
def test_real_batch_request_to_assessment_through_authenticated_disposable_routes(temporary,monkeypatch,row):
    from tests.reviewer_conversation_validation import replay
    from tests.reviewer_conditional_controls import controls as previous_controls
    q=replay(row);g=deepcopy(previous_controls()[0]['garments']);client,store,photo,_=temporary
    case=dict(request=q,sources=q['sources'],garments=g,layers=[])
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CONVERSATION);monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(q))
    v=body(case);v['review_request_version']=reader.VERSION;response=client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=v);assert response.status_code==200,response.text
    result=response.json();f=result['occasion_feedback'];a=f['review_assessment'];e=a['appearance_evaluation'];p=f['presentation'];text=' '.join(p.get(k,'') for k in ('summary','explanation','improvement'))
    assert f['version']==feedback.VERSION and e['scores'] is None and result['occasion_feedback']['assessment']['inventory'][0]['category']=='shirt'
    if row['id']=='C01':assert not e['clarifications'] and not q['clauses']
    if row['id']=='C04':assert 'not the only factor' in text
    if row['id']=='C05':assert 'plain counterpart' in text and not e['clarifications']
    if row['id']=='C06':assert p['summary'].startswith('Yes, the related blue tones') and {d['dimension'] for d in e['dimensions']}=={'colour'}
    if row['id'] in ('C07','C18','T08'):assert 'smarter' in p['summary'] and 'more smart casual' not in text
    if row['id'] in ('C07','C18','T08'):assert any(x['dimension']=='appearance_target' for x in e['advice']) and 'smarter' in p['improvement']
    if row['id']=='C08':assert not e['advice'] and 'Keeping both' in p['summary']
    if row['id']=='C09':assert e['advice'][0]['preserved_attributes']==['colours']
    if row['id']=='C10':assert q['occasions'][0]['interpretation']['role']=='attendee' and not e['clarifications']
    if row['id']=='C11':assert 'conducting an interview' in p['summary'] and 'job interview' not in text
    if row['id']=='C12':assert 'too formal' in p['summary'] and not e['advice']
    if row['id']=='C13':assert 'explicitly said' in text and not e['advice']
    if row['id'] in ('C14','T06'):assert a['requirements'][0]['quantifier']=='exists' and a['requirements'][0]['truth'] is False and 'At least one garment' in text
    if row['id']=='C15':assert 'short sleeves' in text and 'includes short' not in text
    if row['id']=='C15':assert len(a['requirements'])==1 and a['requirements'][0]['truth'] is True and {d['dimension'] for d in e['dimensions']}=={'requirements'}
    if row['id']=='C16':assert a['requirements'][0]['truth'] is True and len(a['requirements'][0]['predicates'][-1]['values'])==2
    if row['id']=='C17':assert any(d['rule']=='relative_visual_prominence_unassessable' for d in e['dimensions']) and 'which contributes more' in text
    if row['id']=='C19':assert q['occasions'][0]['interpretation']['context']=='social.date' and e['advice'] and all(g[1]['id'] in x['garment_ids'] for x in e['advice'])
    if row['id']=='C20':assert e['advice'] and g[0]['id'] not in e['advice'][0]['garment_ids'] and len(e['clarifications'])==1 and 'presentation' in e['clarifications'][0]['text']
    if row['id'] in ('T10','T11'):assert q['unresolved'] and not e['advice']
    if row['id']=='T12':assert not e['advice'] and len(e['restriction_bindings'][0]['garment_ids'])==2 and 'pattern mix simpler' not in p['improvement']
    if row['id']=='T05':assert 'remains optional' in text and 'required, and which' not in text
    if row['id'] not in ('C20','T05','T10','T11'):assert not e['clarifications'],e['clarifications']
    assert client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=v).json()==result
    output=os.getenv('SMART_WARDROBE_CONVERSATION_RESULTS')
    if output:Path(output,row['id']+'.json').write_text(json.dumps(result,indent=2),encoding='utf8')


def test_passive_interview_role_cannot_be_promoted_to_interviewer():
    from tests.test_outfit_review_request_understanding import parsed
    from app.application.outfit_review import review_conversation
    from tests.reviewer_conversation_controls import unavailable
    raw='I am being interviewed.'
    doc=parsed(raw,[('PRON','I','nsubjpass',3),('AUX','be','aux',3),('AUX','be','auxpass',3),('VERB','interview','ROOT',3),('PUNCT','.','punct',3)],3)
    value=review_conversation.events(raw,doc,unavailable)
    assert value['context']=='review.interview' and value['role']=='candidate'


def test_opposite_role_assertion_is_not_erased_by_negated_role_evidence():
    from tests.test_outfit_review_request_understanding import parsed
    from app.application.outfit_review import review_conversation
    from tests.reviewer_conversation_controls import unavailable
    raw='I am giving a presentation, not the presenter.'
    doc=parsed(raw,[('PRON','I','nsubj',2),('AUX','be','aux',2),('VERB','give','ROOT',2),('DET','a','det',4),('NOUN','presentation','dobj',2),('PUNCT',',','punct',4),('PART','not','neg',4),('DET','the','det',8),('NOUN','presenter','appos',4),('PUNCT','.','punct',2)],2)
    with pytest.raises(ValueError,match='also excluded'):review_conversation.events(raw,doc,unavailable)


def test_palette_preservation_does_not_turn_every_appearance_goal_into_fewer_patterns():
    row=next(r for r in controls() if r['id']=='CPU_keep_colours');q=deepcopy(row['request'])
    q['appearance_targets']=[dict(style='formal',value='formal',kind='style',direction='more',mandatory=False,source=q['intents'][0]['source'],scope=dict(kind='whole_outfit',selectors=[]))]
    a=list(setup(fixture('formal_shirt_sporty_shorts')));a[0]['request']=q
    v=feedback.evaluate(*a)
    assert 'If by cleaner' not in v['improvement'] and not v['advice']
    assert 'preserves' in v['improvement']
