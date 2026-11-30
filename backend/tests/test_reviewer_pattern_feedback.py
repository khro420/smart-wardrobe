"""Retained pattern evidence and explicitly labelled CPU controls only."""
from copy import deepcopy
from pathlib import Path
import json,os
import pytest
from tests.test_outfit_review_request_feedback import no_execution,active,env,source
from tests.test_reviewer_colour_feedback import body
from tests.reviewer_colour_controls import controls
from app.application.outfit_review import review_dispatch,review_request_v123

pytestmark=pytest.mark.usefixtures('no_execution')

from tests.reviewer_pattern_controls import controls as pattern_controls,development_controls
from tests.test_reviewer_comprehensive_feedback import setup,fixture
from app.application.outfit_review import review_request_v124 as reader,review_feedback_v144 as feedback,review_reference,review_pattern
CASES=pattern_controls()+development_controls()


def test_active_review_does_not_inherit_formal_lifetime_quota(active,monkeypatch):
    client,store,_,photo,_,_=active;monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.COLOUR)
    row=controls()[0];monkeypatch.setattr(review_request_v123,'interpret',lambda *a:deepcopy(row['request']))
    for n in range(60):store.path('UNIT_ACCOUNT','requests',f'{n:032x}',f'{n:064x}').mkdir(parents=True)
    response=client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=body(row))
    assert response.status_code==200 and len(list(store.path('UNIT_ACCOUNT','requests').glob('*/*')))==61


def test_active_current_photo_quota_remains_bounded_and_precedes_nlp(active,monkeypatch):
    client,store,_,photo,_,_=active;monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.COLOUR)
    for n in range(60):store.path('UNIT_ACCOUNT','requests',photo,f'{n:064x}').mkdir(parents=True)
    def forbidden(*a):raise AssertionError('No language execution after admission refusal')
    monkeypatch.setattr(review_request_v123,'interpret',forbidden)
    response=client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=body(controls()[0]))
    assert response.status_code==429 and '60-question' in response.json()['detail']


def test_formal_pilot_lifetime_quota_is_unchanged(active):
    from app.development.outfit_review_pilot.store import PilotFailure
    shared=active[2]
    for n in range(60):shared.path('UNIT_ACCOUNT','requests',f'{n:032x}',f'{n:064x}').mkdir(parents=True)
    with pytest.raises(PilotFailure,match='Local evaluation quota reached'):shared.check_request_capacity('UNIT_ACCOUNT','unused')


@pytest.mark.parametrize('row',CASES,ids=lambda r:r['id'])
def test_real_authenticated_pattern_assessments_and_labelled_controls(active,monkeypatch,row):
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.PATTERN);monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    value=body(row);value['review_request_version']=reader.VERSION
    client,store,_,photo,_,_=active;response=client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=value);assert response.status_code==200,response.text
    result=response.json();f=result['occasion_feedback'];p=f['presentation'];a=f['review_assessment'];e=a['appearance_evaluation'];text=' '.join(p.get(k,'') for k in ('summary','explanation','improvement'))
    assert f['version']==feedback.VERSION and e['version']==feedback.POLICY_VERSION and e['scores'] is None
    assert a['request']==row['request'] and not row['request']['unresolved']
    if row['id'] in ('P01','P02','REPORTED03','REPORTED04','REPORTED05','DEV_COMBINED'):
        assert 'striped shirt' in text and 'checked trousers' in text and 'busier' in text
        assert 'size' in text and 'not been checked' in text and 'Which garment' not in text
        assert 'plain trousers' in text and 'not a garment I know you own' in text
        pattern=next(d for d in e['dimensions'] if d['dimension']=='pattern');assert pattern['state']=='mixed' and pattern['scale'] is None
    if row['id']=='REPORTED05':assert 'Keep your shirt' in text and all(row['garments'][0]['id'] not in adv['garment_ids'] for adv in e['advice'])
    if row['id']=='DEV_OPTIONAL':assert 'checked' in text and 'optional' in text and a['requirements'][0]['optional'] and a['requirements'][0]['truth'] is False
    if row['id']=='DEV_REQUIRED':assert 'striped' in text and 'plain shirt' in text and a['requirements'][0]['truth'] is False
    if row['id']=='DEV_COMBINED':assert {'colour','pattern'}<={d['dimension'] for d in e['dimensions']}
    if row['id']=='DEV_PRESENTER':assert a['request']['occasions'][0]['interpretation']['role']=='presenter' and 'presentation' in text and not any('pattern' in req['predicates'] for req in a['requirements'])
    assert client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=value).json()==result
    target=os.getenv('SMART_WARDROBE_PATTERN_RESULTS')
    if target:Path(target,row['id']+'.json').write_text(json.dumps(result,indent=2),encoding='utf8')


def args():return setup(fixture('formal_shirt_trousers'),'pattern_relationship')


@pytest.mark.parametrize('patterns,relation',[
 (['plain','plain'],'simple'),(['striped','plain'],'plain_counterpart'),(['plain','checked'],'plain_counterpart'),
 (['striped','checked'],'potentially_busy'),(['striped','striped'],'repeated'),(['graphic','patterned'],'potentially_busy')])
def test_named_pattern_relationships_are_not_missing_information(patterns,relation):
    a=args()
    for n,(g,p) in enumerate(zip(a[1],patterns),1):g['pattern']['values']=[p];a[2][f'item{n}.pattern']['value']=[p]
    d=review_pattern.evaluate(a[1],a[2]);assert d['relation']==relation and d['state']!='unresolved' and d['complete']


@pytest.mark.parametrize('attribute,value,field,actual,match',[
 ('pattern','stripe','pattern','striped',True),('pattern','check','pattern','checked',True),('pattern','plain','pattern','striped',False),
 ('pattern','patterned','pattern','floral',True),('style','smart casual','style','smart_casual',True),
 ('sleeve_length','wrist-length','sleeve_length','long',True),('sleeve_length','wrist-length','sleeve_length','short',False)])
def test_shared_attribute_specific_reference_normalization(attribute,value,field,actual,match):
    a=args();g=a[1][0];g[field]=dict(state='observed',values=[actual]);a[2]['item1.'+field]=dict(state='confirmed',garment_ids=[g['id']],value=[actual])
    selector=dict(category=g['category'],role=g['role'],reference_attributes=[dict(attribute=attribute,value=value)])
    found,error=review_reference.bind([selector],a[1],a[2]);assert bool(found)==match
    if not match:assert field.replace('_',' ') in error


def test_multiple_descriptors_bind_same_member_and_ambiguity_is_preserved():
    a=args();g=a[1][0];g['pattern']['values']=['striped'];a[2]['item1.pattern']['value']=['striped']
    selector=dict(category='shirt',role='upper',reference_attributes=[dict(attribute='primary_colour',value=g['colours']['values'][0]),dict(attribute='pattern',value='stripe')])
    assert len(review_reference.bind([selector,selector],a[1],a[2])[0])==1
    selector['reference_attributes'][1]['value']='check';assert review_reference.bind([selector],a[1],a[2])[1]
    selector['reference_attributes'][1]['value']='stripe';duplicate=deepcopy(g);duplicate['id']='duplicate';a[1].append(duplicate)
    for k,v in list(a[2].items()):
        if k.startswith('item1.'):a[2]['item3.'+k.split('.')[1]]=dict(v,garment_ids=[duplicate['id']])
    assert review_reference.bind([selector],a[1],a[2])[1]


def test_pattern_reference_failure_never_asks_for_colours():
    a=args();s=a[0]['request']['intents'][0]['source'];a[0]['request']['comparison_scopes']=[dict(source=s,kind='selected_members',kinds=['pattern_relationship'],selectors=[dict(category='shirt',role='upper',reference_attributes=[dict(attribute='pattern',value='stripe')])])]
    value=feedback.evaluate(*a);assert 'pattern' in value['improvement'] and 'colour' not in value['improvement'] and not value['advice']


def test_unknown_and_one_piece_patterns_do_not_fabricate_a_clash():
    a=args();a[1][0]['pattern']=dict(state='unknown',values=[]);a[2]['item1.pattern'].update(state='unknown',value=[])
    d=review_pattern.evaluate(a[1],a[2]);assert d['state']=='unresolved' and 'shirt' in d['text']
    d=review_pattern.evaluate(a[1][1:],{'item1.'+k.split('.')[1]:v for k,v in a[2].items() if k.startswith('item2.')});assert d['relation']=='single_piece'


def test_exact_pattern_requirements_keep_existing_three_valued_comparator():
    from app.application.outfit_review import review_requirement_v122
    c=dict(inventory=[dict(alias='item1',id='shirt',label='shirt')],facts={'item1.category':['shirt'],'item1.role':['upper'],'item1.pattern':['striped']},references={'item1.category':dict(state='confirmed',value=['shirt'],garment_ids=['shirt'])})
    for expected_pattern,truth in [('stripe',True),('plain',False)]:
        row=dict(scope_uncertain=False,applicable_items=['item1'],quantifier='exists',predicates=[dict(attribute='category',operator='in',values=['shirt']),dict(attribute='pattern',operator='contains_any',values=[expected_pattern])]);assert review_requirement_v122.comparison(row,c)[0] is truth


@pytest.mark.parametrize('p',['plain','striped','checked','floral','graphic','patterned'])
def test_complete_ui_pattern_vocabulary_confirmation_reference_and_requirement_boundary(p):
    from tests.test_outfit_review_request_understanding import parsed
    a=args();g=a[1][0];g['pattern']['values']=[p];a[2]['item1.pattern']['value']=[p]
    selector=dict(category='shirt',role='upper',reference_attributes=[dict(attribute='pattern',value=p)])
    assert review_reference.bind([selector],a[1],a[2])[0]
    assert review_pattern.evaluate(a[1],a[2])['state']!='unresolved'
    for optional in (False,True):
        raw=f'I {"would prefer" if optional else "must wear"} a {p} shirt.'
        annotations=[('PRON','I','nsubj',2),('AUX','would' if optional else 'must','aux',2),('VERB','prefer' if optional else 'wear','ROOT',2),('DET','a','det',5),('ADJ',p,'amod',5),('NOUN','shirt','dobj',2),('PUNCT','.','punct',2)]
        def unavailable(*a):raise ValueError('No model calls in explicit dependency control')
        q=reader.interpret(raw,'','',parser=lambda _:parsed(raw,annotations,2),compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
        if p in ('graphic','patterned'):assert not q['clauses'] and q['unresolved'][0]['kind']=='unsupported_pattern_condition'
        else:assert q['clauses'][0]['optional']==optional and not q['unresolved']


def test_frontend_pattern_options_match_confirmation_and_evaluation():
    import re
    from app.application.outfit_review.contract import PATTERNS
    raw=(Path(__file__).parents[2]/'frontend/lib/outfit-review.ts').read_text(encoding='utf8');values=json.loads('['+re.search(r'pattern:\[([^\]]+)\]',raw)[1]+']')
    assert set(values)==set(PATTERNS)==set(review_pattern.PATTERNS)


@pytest.mark.parametrize('raw',[
 'Do these patterns match?','Do stripes and checks work together?','Does this outfit look too busy?',
 'Are there too many patterns?','Do these prints clash?','How can I make this outfit less busy?',
 'How can I simplify the pattern combination?','HOW CAN I IMPROVE THE PATTERN MIX WITHOUT CHANGING MY SHIRT?'])
def test_pattern_source_frame_variations_are_explicit_nonmandatory_speech_acts(raw):
    assert reader.frame(dict(field='goal',start=0,end=len(raw),text=raw))


@pytest.mark.parametrize('raw',[
 'If I wear a striped shirt, must my trousers be plain?','Do these patterns match if I buy new trousers?',
 'How can I make this outfit less busy without changing my cotton shirt?',
 'How can I improve the pattern combination and order me shoes?',
 'How can I improve the pattern combination without changing my shirt or trousers?'])
def test_conditional_and_unsupported_content_cannot_disappear_in_pattern_frames(raw):
    assert reader.frame(dict(field='goal',start=0,end=len(raw),text=raw)) is None


def test_combined_reference_contradiction_and_generic_role():
    a=args();g=a[1][0];g.update(colours=dict(state='observed',values=['black']),pattern=dict(state='observed',values=['checked']),style=dict(state='observed',values=['casual']))
    for f in ('colours','pattern','style'):a[2]['item1.'+f]['value']=g[f]['values']
    s=dict(category=None,role='upper',reference_attributes=[dict(attribute='primary_colour',value='black'),dict(attribute='pattern',value='patterned'),dict(attribute='style',value='casual')])
    assert review_reference.bind([s],a[1],a[2])[0]
    s['reference_attributes'].append(dict(attribute='pattern',value='plain'));assert review_reference.bind([s],a[1],a[2])[1]


def test_sleeve_reference_can_use_only_authenticated_bound_handoff_values():
    a=args();g=a[1][0];s=dict(category='shirt',role='upper',reference_attributes=[dict(attribute='sleeve_length',value='wrist-length')])
    a[2]['item1.sleeve_length']=dict(state='confirmed',value=['long'],garment_ids=[g['id']],origin='authenticated_user_inventory_confirmation')
    assert review_reference.bind([s],a[1],a[2])[0]
    a[2]['item1.sleeve_length']['state']='uncertain';assert review_reference.bind([s],a[1],a[2])[1]
    a[2]['item1.sleeve_length'].update(state='confirmed',garment_ids=['different']);assert review_reference.bind([s],a[1],a[2])[1]


def test_repeated_colour_links_remain_bound_to_garments_not_print_components():
    a=args()
    for n,g in enumerate(a[1],1):
        g['pattern']['values']=['striped' if n==1 else 'checked'];a[2][f'item{n}.pattern']['value']=g['pattern']['values'];g['colours']['values']=['blue'];a[2][f'item{n}.colours']['value']=['blue']
    d=review_pattern.evaluate(a[1],a[2]);assert d['colour_links'][0]['shared_names']==['blue'] and d['colour_links'][0]['pattern_component_colours'] is None
    assert d['scale'] is None and 'placement within the prints is not recorded' in d['text']


def test_one_piece_pattern_and_multiple_patterned_members_are_bounded():
    a=args();g=a[1][0];g['pattern']['values']=['floral'];a[2]['item1.pattern']['value']=['floral'];g['category']='dress';a[2]['item1.category']['value']=['dress']
    d=review_pattern.evaluate(a[1][:1],{k:v for k,v in a[2].items() if k.startswith('item1.')});assert d['relation']=='single_piece' and 'dress' in d['text']
    for n,g in enumerate(a[1],1):g['pattern']['values']=['striped' if n==1 else 'checked'];a[2][f'item{n}.pattern']['value']=g['pattern']['values']
    third=deepcopy(a[1][0]);third['id']='third';third['pattern']['values']=['graphic'];a[1].append(third)
    for k,v in list(a[2].items()):
        if k.startswith('item1.'):a[2]['item3.'+k.split('.')[1]]=dict(v,garment_ids=['third'],value=['graphic'] if k.endswith('.pattern') else deepcopy(v['value']))
    assert review_pattern.evaluate(a[1],a[2])['state']=='mixed'


def test_cached_current_result_still_reads_at_photo_capacity_and_expiry_is_not_extended(active,monkeypatch):
    client,store,_,photo,clock,_=active;monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.PATTERN);row=pattern_controls()[0];monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    value=body(row);value['review_request_version']=reader.VERSION;url=f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate';original=client.post(url,json=value);assert original.status_code==200
    for n in range(59):store.path('UNIT_ACCOUNT','requests',photo,f'{n:064x}').mkdir(parents=True)
    assert client.post(url,json=value).json()==original.json()
    clock[0]+=901;assert client.post(url,json=value).status_code==410


def test_new_version_and_historical_dispatch_remain_distinct(monkeypatch):
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.COLOUR)
    with pytest.raises(ValueError):review_dispatch.resolve(reader.VERSION)
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.PATTERN)
    assert review_dispatch.resolve(reader.VERSION)[1]==feedback.VERSION
    assert review_dispatch.resolve(review_dispatch.COLOUR)[1]=='active-review-request-feedback-1.4.3'


@pytest.mark.parametrize('phrase,category,role,expected_fields',[
 ('my striped shirt','shirt','upper',{'pattern'}),('my checked trousers','trousers','lower',{'pattern'}),
 ('my white striped shirt','shirt','upper',{'primary_colour','pattern'}),('my casual patterned top',None,'upper',{'style','pattern'}),
 ('my plain black trousers','trousers','lower',{'primary_colour','pattern'}),('my long-sleeved shirt','shirt','upper',{'sleeve_length'})])
def test_original_source_modifier_recovery_with_explicit_noun_span_controls(phrase,category,role,expected_fields):
    # A hand-labelled noun span is not a fabricated spaCy parse or model result.
    row=deepcopy(pattern_controls()[1]);raw='Does '+phrase+' work?';noun=phrase.split()[-1];start=raw.index(noun);span=dict(field='goal',start=0,end=len(raw),text=raw)
    q=row['request'];selector=dict(category=category,role=role,source=dict(field='goal',start=start,end=start+len(noun),text=noun),reference_attributes=[],plural=False,text=noun)
    q.update(version=reader.parent.VERSION,sources=dict(goal=raw,occasion='',requirements=''),intents=[dict(kind='general_appearance',covered=True,source=span)],clauses=[],occasions=[],comparison_scopes=[dict(source=span,kind='selected_members',kinds=['general_appearance'],selectors=[selector])],appearance_targets=[],restrictions=[],semantic_evidence=[],components=[dict(source=span,speech_act='SYNTHETIC_NOUN_SPAN_CONTROL')],unresolved=[],fully_interpreted=True)
    q['identity_sha256']=reader.digest({k:v for k,v in q.items() if k!='identity_sha256'});q=reader.replay_retained(q)
    actual=q['comparison_scopes'][0]['selectors'][0]['reference_attributes'];assert {a['attribute'] for a in actual}==expected_fields
    assert not q['clauses'] and reader.validate(q,q['sources'])==q


@pytest.mark.parametrize('old_row',controls(),ids=lambda r:r['id'])
def test_current_pattern_version_preserves_previous_genuine_colour_requests(active,monkeypatch,old_row):
    row=deepcopy(old_row);row['request']=reader.replay_retained(row['request']);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.PATTERN);monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    value=body(row);value['review_request_version']=reader.VERSION;response=active[0].post(f'/api/v1/outfit-reviews/clothes/photos/{active[3]}/evaluate',json=value);assert response.status_code==200,response.text
    f=response.json()['occasion_feedback'];text=' '.join(f['presentation'][k] for k in ('summary','explanation','improvement'))
    if row['id'] in ('C06','C08'):assert 'trousers are beige' in text and f['review_assessment']['requirements'][0]['truth'] is False
    else:assert 'earthy' in text and 'at least two' not in text
    if row['id']=='C05':assert 'darker' in text and 'optional' in text
