"""Retained genuine results + explicitly synthetic source/attribute controls."""
from copy import deepcopy
from types import SimpleNamespace
import json,os
from pathlib import Path
import pytest
from tests.test_outfit_review_request_feedback import no_execution,active,env,source,evaluate
from tests.test_outfit_review_request_corrections import formal_body
from tests.test_reviewer_comprehensive_feedback import setup,fixture,FIXTURES
from tests.reviewer_diverse_controls import controls
from app.application.outfit_review import review_request_v122 as reader,review_feedback_v142 as feedback,review_dispatch

pytestmark=pytest.mark.usefixtures('no_execution')
CASES=controls()


def full_body(row):
    body=formal_body();body.update(row['sources'],garments=deepcopy(row['garments']),layers=deepcopy(row['layers']),review_request_version=reader.VERSION)
    body['occasion_review'].update(goal_text=body['goal'],occasion_text=body['occasion'],requirements_text=body['requirements'],requirements_state='none_known')
    return body


def build_for(row,monkeypatch):
    from app.development.outfit_review_pilot import occasion_view
    _,_,refs,data=setup(fixture('formal_shirt_sporty_shorts'));inventory=deepcopy(row['garments']);refs={}
    for n,g in enumerate(inventory,1):
        for field,v in g.items():
            if field=='id':continue
            refs[f'item{n}.{field}']=dict(state='confirmed' if not isinstance(v,dict) or v['state']=='observed' else v['state'],value=v['values'] if isinstance(v,dict) else [v],garment_ids=[g['id']])
    data.update(row['sources'],garments=inventory,layers=row['layers'])
    initial=dict(assessment=dict(inventory=inventory,fixture_references=refs,styling_assessment='not_assessable',appearance_comparison=dict(target_style=None,truth=None),e6=dict(relationships=[])),presentation={})
    monkeypatch.setattr(occasion_view,'real_feedback',lambda *a:deepcopy(initial))
    return feedback.build(None,None,None,data,'f'*64,request_reader=SimpleNamespace(interpret=lambda *a:deepcopy(row['request']),validate=reader.validate))


def check_case(row,result):
    p=result['presentation'];a=result['review_assessment'];e=a['appearance_evaluation'];q=a['request'];text=' '.join(p.get(k,'') for k in ('summary','explanation','improvement'))
    assert result['version']==feedback.VERSION and q==row['request'] and e['scores'] is None
    assert not q['unresolved'] if row['id']!='D12' else q['unresolved'][0]['property']=='material'
    for phrase in ('your these clothes','more smart casual','A modifier','Conditional and exception','Other findings remain available','wrist-length T-shirt'):assert phrase not in text
    if row['id'] in ('D01','D02','D05'):assert 'White and navy' in text and 'plain pieces' in text and 'consistent style' in text
    if row['id']=='D05':assert all(d['garment_ids'] for d in e['dimensions']) and 'multiple patterns' not in text
    if row['id']=='D03':assert 'relaxed outing' in text and 'mix of styles' not in text
    if row['id']=='D04':assert 'smart-casual' in text and e['advice']
    if row['id']=='D06':assert 'button-down' in text and 'employer' in text and 'keep this combination' not in text
    if row['id']=='D07':assert q['occasions'][0]['interpretation']['context']=='review.interview' and 'setting is not specified' in text and 'button-down' in text
    if row['id']=='D08':assert 'keep this combination' in text
    if row['id']=='D09':assert e['advice'] and all('student1-2' not in a['garment_ids'] for a in e['advice']) and 'smarter shirt' in text and 'jeans' in text
    if row['id']=='D10':assert 'White and navy' in text and 'date' in text and not q['unresolved']
    if row['id']=='D11':
        assert len(a['requirements'])==1 and a['requirements'][0]['truth'] is False
        assert all(p['attribute']!='category' for p in a['requirements'][0]['predicates'])
        assert 'short-sleeved' in text and 'long sleeves' in text and text.count('short-sleeved')==1
    if row['id']=='D12':assert 'care label' in p['summary'] and not e['dimensions'] and not p['improvement'] and 'keep' not in text
    for advice in e['advice']:
        assert advice['hypothetical'] and not advice['verified_alternative'] and advice['policy_version']==feedback.POLICY_VERSION
        assert all(ref in a['evidence_references'] and a['evidence_references'][ref]['state']=='confirmed' for ref in advice['evidence_refs'])


@pytest.mark.parametrize('row',CASES,ids=lambda r:r['id'])
def test_twelve_retained_manual_cases_through_actual_authenticated_route(active,monkeypatch,row):
    original=deepcopy(row);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.DIVERSE)
    monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    result=evaluate(active,full_body(row));check_case(row,result['occasion_feedback'])
    assert evaluate(active,full_body(row))==result and row==original
    target=os.getenv('SMART_WARDROBE_DIVERSE_RESULTS')
    if target:Path(target,f"{row['id']}.json").write_text(json.dumps(result,indent=2),encoding='utf8')


@pytest.mark.parametrize('actual,reference,accepted',[('navy','blue',True),('blue','navy',False),('white','white',True),('red','blue',False),('grey','grey',True),('brown','red',False),('burgundy','red',False),('olive','green',False)])
def test_reference_families_are_directional_and_only_existing_ontology(actual,reference,accepted):
    args=setup(fixture('formal_shirt_trousers'));g=args[1][1];g['colours']['values']=[actual];args[2]['item2.colours']['value']=[actual]
    selector=dict(category=g['category'],role=g['role'],plural=False,reference_attributes=[dict(attribute='primary_colour',value=reference)])
    selected,error=feedback.bind([selector],args[1],args[2]);assert bool(selected)==accepted and bool(error)!=accepted


def test_family_match_must_be_unique_and_uncertain_competitors_do_not_disappear():
    args=setup(fixture('formal_shirt_trousers'));g=args[1][1];g['colours']['values']=['navy'];args[2]['item2.colours']['value']=['navy']
    duplicate=deepcopy(g);duplicate['id']='second-trousers';args[1].append(duplicate)
    for field in ('role','category','colours','style','pattern'):args[2]['item3.'+field]=dict(args[2]['item2.'+field],garment_ids=[duplicate['id']])
    selector=dict(category=g['category'],role=g['role'],plural=True,reference_attributes=[dict(attribute='primary_colour',value='blue')])
    assert feedback.bind([selector],args[1],args[2])[1]
    duplicate['colours']=dict(state='unknown',values=[]);args[2]['item3.colours'].update(state='unknown',value=[])
    assert feedback.bind([selector],args[1],args[2])[1]


@pytest.mark.parametrize('kind',['general_appearance','colour_coordination','style_relationship','pattern_relationship','improvement'])
@pytest.mark.parametrize('case',FIXTURES,ids=lambda r:r['id'])
def test_diverse_existing_inventory_evidence_and_determinism(case,kind):
    args=setup(case,kind);before=deepcopy(args);a=feedback.evaluate(*args);assert a==feedback.evaluate(*args) and args==before and a['scores'] is None
    ids={g['id'] for g in args[1]}
    for d in a['dimensions']:assert set(d['garment_ids'])<=ids


@pytest.mark.parametrize('raw,kind',[('What would you change about my outfit, if anything?','advice'),('If you were styling this outfit, what would you change?','advice'),('Would this outfit work if I were attending an interview?','event'),('How can I dress smarter while retaining my jeans?','aim'),('How can I look more polished without replacing my jeans?','aim'),('How can I look more formal while keeping my shorts?','aim')])
def test_explicitly_synthetic_full_source_frames(raw,kind):
    s=dict(field='goal',start=0,end=len(raw),text=raw);assert reader._frame(s)['kind']==kind


@pytest.mark.parametrize('raw',['If I wear a jacket, every other garment must be plain.','What would you change about my outfit, if I buy shoes?','If you were styling this outfit for rain, what would you change?','How can I look smarter without changing my blue or red jeans?','How can I look smarter without changing my cotton jeans?','Is my T-shirt made of cotton and must I wear black?','Buy me a date outfit.'])
def test_source_frames_do_not_drop_conditions_or_unknown_modifiers(raw):
    assert reader._frame(dict(field='goal',start=0,end=len(raw),text=raw)) is None


@pytest.mark.parametrize('case',['A049','A050','A051','A052','A053','A055','A056','A057','A058','A059','A063','A064'])
def test_exact_requirement_comparisons_remain_strict(case,monkeypatch):
    from tests.test_reviewer_consolidated import retained,ROWS
    request,_=retained(case);row=deepcopy(CASES[0]);row.update(sources=ROWS[case]['sources'],request=reader.replay_retained(request))
    a=build_for(row,monkeypatch)['review_assessment']
    assert a['requirements']
    if any(not r['optional'] for r in a['requirements']):assert not a['appearance_evaluation']['advice']
    for d in a['appearance_evaluation']['dimensions']:
        if d['dimension']=='requirements':
            r=next(r for r in a['requirements'] if r['identity_sha256']==d['requirement_identity']);assert d['state']==('unresolved' if r['truth'] is None else 'positive' if r['truth'] else 'tension')


@pytest.mark.parametrize('category,role,length,state,expected',[('shirt','upper','long','not_rolled',True),('jacket','outerwear','long','not_rolled',True),('t_shirt','upper','short','unknown',False),('shirt','upper',None,'unknown',None),('shirt','upper','long','rolled',None)])
def test_category_free_sleeves_include_outerwear_without_inventing_a_category(monkeypatch,category,role,length,state,expected):
    row=deepcopy(CASES[10]);g=row['garments'][0];g.update(category=category,role=role,sleeve_length=dict(state='observed' if length else 'unknown',values=[length] if length else []),sleeve_state=dict(state='unknown' if state=='unknown' else 'observed',values=[] if state=='unknown' else [state]))
    a=build_for(row,monkeypatch)['review_assessment'];assert a['requirements'][0]['truth'] is expected


def test_explicit_category_remains_exact_with_long_jacket(monkeypatch):
    row=deepcopy(CASES[10]);q=row['request'];clause=q['clauses'][0];group=clause['document']['hard_intent']['conditions']['groups'][0]
    group['conditions'].insert(0,dict(attribute='category',operator='in',values=['t_shirt']))
    # Synthetic compiler document, distinct identity; original fixture untouched.
    clause['document']['revision']=reader.digest(dict(source=clause['source']['text'],document={k:v for k,v in clause['document'].items() if k!='revision'}));q['identity_sha256']=reader.digest({k:v for k,v in q.items() if k!='identity_sha256'})
    g=row['garments'][0];g.update(category='jacket',role='outerwear',sleeve_length=dict(state='observed',values=['long']))
    assert build_for(row,monkeypatch)['review_assessment']['requirements'][0]['truth'] is False


def test_historical_readers_and_candidate_activation_boundary(monkeypatch):
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.PRACTICAL)
    with pytest.raises(ValueError):review_dispatch.resolve(reader.VERSION)
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.DIVERSE)
    assert review_dispatch.resolve(reader.VERSION)[1]==feedback.VERSION
    assert review_dispatch.resolve(review_dispatch.PRACTICAL)[1]=='active-review-request-feedback-1.4.1'


@pytest.mark.parametrize('raw,annotations,root',[
 ('How can I look smarter without changing my jeans?', [('ADV','how','advmod',3),('AUX','can','aux',3),('PRON','I','nsubj',3),('VERB','look','ROOT',3),('ADJ','smart','acomp',3),('ADP','without','prep',3),('VERB','change','pcomp',5),('PRON','my','poss',8),('NOUN','jeans','dobj',6),('PUNCT','?','punct',3)],3),
 ('What would you change about my outfit, if anything?', [('PRON','what','dobj',3),('AUX','would','aux',3),('PRON','you','nsubj',3),('VERB','change','ROOT',3),('ADP','about','prep',3),('PRON','my','poss',6),('NOUN','outfit','pobj',4),('PUNCT',',','punct',3),('SCONJ','if','mark',9),('PRON','anything','advcl',3),('PUNCT','?','punct',3)],3),
 ('Would this outfit be appropriate if im getting interviewed', [('AUX','would','aux',3),('DET','this','det',2),('NOUN','outfit','nsubj',3),('AUX','be','ROOT',3),('ADJ','appropriate','acomp',3),('SCONJ','if','mark',8),('PRON','im','nsubjpass',8),('AUX','get','auxpass',8),('VERB','interview','advcl',3)],3),
 ('If I wear a jacket, every other garment must be plain.', [('SCONJ','if','mark',2),('PRON','I','nsubj',2),('VERB','wear','advcl',10),('DET','a','det',4),('NOUN','jacket','dobj',2),('PUNCT',',','punct',10),('DET','every','det',8),('ADJ','other','amod',8),('NOUN','garment','nsubj',10),('AUX','must','aux',10),('AUX','be','ROOT',10),('ADJ','plain','acomp',10),('PUNCT','.','punct',10)],10),
])
def test_single_parse_live_entry_with_explicit_dependency_controls(raw,annotations,root):
    from tests.test_outfit_review_request_understanding import parsed
    calls=[]
    def parse(text):calls.append(text);return parsed(text,annotations,root)
    def unavailable(*a):raise ValueError('No retained model evidence; explicit CPU dependency control')
    q=reader.interpret(raw,'','',parser=parse,compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert calls==[raw] and reader.validate(q,q['sources'])==q
    if raw.startswith('If I wear'):assert q['unresolved'][0]['kind']=='conditional' and not q['clauses']
    else:assert q['fully_interpreted'] and not q['clauses']


@pytest.mark.parametrize('raw,prop',[('Is my T-shirt made of polyester?','material'),('Is this shirt silk?','material'),('What are the measurements of my jeans?','measurement'),('Does this outfit fit?','fit'),('Is this shirt thick?','thickness'),('Is this outfit comfortable?','comfort'),('Is this jacket waterproof?','weather'),('Will this outfit improve performance?','performance')])
def test_unsupported_properties_get_specific_limits_not_appearance_praise(raw,prop):
    frame=reader._frame(dict(field='goal',start=0,end=len(raw),text=raw));assert frame['property']==prop


@pytest.mark.parametrize('field,truth',[('palette_colour',False),('primary_colour',None)])
def test_blue_requirement_is_not_satisfied_by_navy_descriptive_reference_family(field,truth):
    from app.application.outfit_review import review_requirement_v122 as comparator
    c=dict(inventory=[dict(alias='item1',id='jeans',label='jeans')],facts={'item1.role':['lower'],'item1.category':['jeans'],'item1.colours':['navy']},references={'item1.category':dict(state='confirmed',value=['jeans'],garment_ids=['jeans'])})
    entry=dict(scope_uncertain=False,applicable_items=['item1'],quantifier='exists',predicates=[dict(attribute='category',operator='in',values=['jeans']),dict(attribute=field,operator='contains_any' if field=='palette_colour' else 'in',values=['blue'])])
    assert comparator.comparison(entry,c)[0] is truth


@pytest.mark.parametrize('context,role',[('professional.office_day','unspecified'),('academic.presentation','presenter'),('academic.presentation','attendee'),('ceremony.wedding','guest'),('social.date','unspecified')])
def test_context_advice_never_invents_dress_codes_or_overrides_role(context,role):
    args=setup(fixture('formal_shirt_sporty_shorts'),'occasion_appearance',dict(context=context,role=role,original_text='Explicitly synthetic occasion control'))
    v=feedback.evaluate(*args);text=v['improvement'];assert v['scores'] is None
    if role=='attendee':assert 'button-down' not in text and 'must' not in text
    if context=='ceremony.wedding':assert 'invitation' in text and 'sports' not in text
    if context=='social.date':assert 'employer' not in text


def test_sleeve_scope_uses_same_garment_and_preserves_unknown_layers(monkeypatch):
    row=deepcopy(CASES[10]);jacket=deepcopy(row['garments'][0]);jacket.update(id='outer-layer',category='jacket',role='outerwear',sleeve_length=dict(state='observed',values=['long']),sleeve_state=dict(state='observed',values=['not_rolled']))
    row['garments'].append(jacket);row['layers']=[dict(over=jacket['id'],under=row['garments'][0]['id'],wearer_confirmed=True)]
    assert build_for(row,monkeypatch)['review_assessment']['requirements'][0]['truth'] is True
    jacket['sleeve_length']=dict(state='unknown',values=[])
    assert build_for(row,monkeypatch)['review_assessment']['requirements'][0]['truth'] is None


def test_compound_category_colour_modifier_is_retained_and_selected_members_are_deduplicated():
    row=CASES[4];selectors=row['request']['comparison_scopes'][0]['selectors'];assert selectors[0]['reference_attributes'][0]['value']=='white'
    _,inventory,refs,_=setup(fixture('formal_shirt_trousers'))
    selector=dict(category='shirt',role='upper',plural=False)
    assert len(feedback.bind([selector,selector],inventory,refs)[0])==1


@pytest.mark.parametrize('row',CASES,ids=lambda r:r['id'])
def test_new_version_replay_is_idempotent_and_old_predictions_are_retained(row):
    original=deepcopy(row['request']);assert reader.replay_retained(original)==original
    assert original['parent_interpretation_sha256'] and original['correction_sha256']


def test_unknown_reference_does_not_claim_patterns_or_offer_keep_outfit():
    args=setup(fixture('formal_shirt_trousers'));s=args[0]['request']['intents'][0]['source']
    args[0]['request']['comparison_scopes']=[dict(source=s,kind='selected_members',kinds=['general_appearance'],selectors=[dict(category='shirt',role='upper',reference_attributes=[dict(attribute='primary_colour',value='red')])])]
    value=feedback.evaluate(*args)
    assert 'identify' in value['overall'] and not value['advice']
    assert all(d.get('display') is False for d in value['dimensions'])
    assert 'more than one pattern' not in str(value) and 'your these clothes' not in str(value)


@pytest.mark.parametrize('colour,qualifier,actual,accepted',[('blue','dark','navy',True),('blue','light','navy',False),('grey','light','grey',False),('red','dark','red',False)])
def test_shade_qualifiers_require_existing_named_shade_evidence(colour,qualifier,actual,accepted):
    args=setup(fixture('formal_shirt_trousers'));g=args[1][1];g['colours']['values']=[actual];args[2]['item2.colours']['value']=[actual]
    selector=dict(category=g['category'],role=g['role'],plural=False,reference_attributes=[dict(attribute='primary_colour',value=colour),dict(attribute='reference_shade',value=qualifier)])
    assert bool(feedback.bind([selector],args[1],args[2])[0])==accepted


def test_family_fallback_preserves_unknown_category_refusal():
    args=setup(fixture('formal_shirt_trousers'));g=args[1][1];g['colours']['values']=['navy'];args[2]['item2.colours']['value']=['navy']
    args[1][0]['category']='unknown';args[2]['item1.category'].update(state='unknown',value=['unknown'])
    selector=dict(category='trousers',role='lower',reference_attributes=[dict(attribute='primary_colour',value='blue')])
    assert feedback.bind([selector],args[1],args[2])[1]
