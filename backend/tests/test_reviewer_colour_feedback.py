"""Confirmed named palettes and retained language only; no model execution."""
from copy import deepcopy
from types import SimpleNamespace
from pathlib import Path
import os,json,re
import pytest
from tests.test_outfit_review_request_feedback import no_execution,active,env,source,evaluate
from tests.test_outfit_review_request_corrections import formal_body
from tests.test_reviewer_comprehensive_feedback import setup,fixture
from tests.reviewer_colour_controls import controls,development_keep_control
from app.application.outfit_review import review_feedback_v143 as feedback,review_request_v123 as reader,review_colour as colour,review_dispatch

pytestmark=pytest.mark.usefixtures('no_execution');CASES=controls()


def body(row):
    value=formal_body();value.update(row['sources'],garments=deepcopy(row['garments']),layers=deepcopy(row['layers']),review_request_version=reader.VERSION)
    value['occasion_review'].update(goal_text=value['goal'],occasion_text=value['occasion'],requirements_text=value['requirements'],requirements_state='none_known')
    return value


@pytest.mark.parametrize('row',CASES,ids=lambda r:r['id'])
def test_eight_genuine_requests_through_authenticated_disposable_assessment(active,monkeypatch,row):
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.COLOUR);monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    original=deepcopy(row);result=evaluate(active,body(row));f=result['occasion_feedback'];a=f['review_assessment'];e=a['appearance_evaluation'];p=f['presentation'];text=' '.join(p.get(k,'') for k in ('summary','explanation','improvement'))
    assert f['version']==feedback.VERSION and e['version']==feedback.POLICY_VERSION and e['scores'] is None
    assert a['request']==row['request'] and row==original
    assert result['occasion_feedback']['assessment']['inventory'][0]['colours']==dict(state='observed',values=['olive','green'])
    assert a['evidence_references']['item1.colours']['value']==['olive','green']
    assert not row['request']['unresolved']
    if row['id'] not in ('C06','C08'):
        assert all(c in text.lower() for c in ('olive','green','beige'))
        assert 'earthy' in text and 'at least two' not in text and 'Check the missing detail' not in text
        d=next(d for d in e['dimensions'] if d['dimension']=='colour');assert d['relation']=='earthy' and d['complete']
        assert d['projection'][0]['confirmed_names']==['olive','green'] and d['projection'][0]['semantic_family_groups']==[['green']]
        assert all(p['primary_colour'] is None and p['brightness'] is None for p in d['projection'])
    if row['id'] in ('C01','C03','C04','C05','C07'):assert not any(d['dimension'] in ('style','pattern') for d in e['dimensions'])
    if row['id']=='C03':assert e['advice'] and 'does not need fixing' in text
    if row['id']=='C04':assert 'contrast' in text and 'intensity' in text
    if row['id']=='C05':assert 'optional' in text and 'not a requirement' in text and 'navy or a deeper green' in text and not a['requirements']
    if row['id']=='C07':assert 'date' in text and 'no dress code' in text
    if row['id'] in ('C06','C08'):
        assert a['requirements'][0]['truth'] is False and 'trousers are beige' in text and 'need to wear black trousers' in text
        assert 'black pair' in p['improvement'] and 'Check the actual requirement' not in text
    assert evaluate(active,body(row))==result
    target=os.getenv('SMART_WARDROBE_COLOUR_RESULTS')
    if target:Path(target,f"{row['id']}.json").write_text(json.dumps(result,indent=2),encoding='utf8')


def args_for(colours):
    args=setup(fixture('formal_shirt_trousers'),'colour_coordination')
    for n,(g,values) in enumerate(zip(args[1],colours),1):g['colours']=dict(state='observed',values=values);args[2][f'item{n}.colours']['value']=values
    return args


@pytest.mark.parametrize('value',sorted(colour.COLOURS))
def test_every_selectable_colour_has_a_representation_or_specific_limitation(value):
    args=args_for([[value],['white']]);before=deepcopy(args);d=colour.evaluate(args[1],args[2])
    assert args==before and d==colour.evaluate(args[1],args[2])
    assert d['projection'][0]['confirmed_names']==[value] and d['primary_colour_inferred'] is False
    if value=='multicoloured':assert d['state']=='unresolved' and 'component colours' in d['text']
    else:assert d['state']=='positive' and d['complete']


def test_frontend_backend_and_adapter_vocabulary_are_exactly_the_same():
    text=(Path(__file__).parents[2]/'frontend/lib/outfit-review.ts').read_text(encoding='utf8');m=re.search(r'colours:"([^"]+)"\.split',text)
    assert set(m[1].split())==set(colour.COLOURS)==set(colour.FAMILIES)
    assert 'burgundy' not in colour.COLOURS and 'cream' not in colour.COLOURS


@pytest.mark.parametrize('palettes,relation',[
 ([['black'],['white']],'neutral_base'),([['white'],['navy']],'neutral_base'),([['olive','green'],['beige']],'earthy'),
 ([['green'],['brown']],'earthy'),([['red'],['white']],'neutral_accent'),([['blue'],['orange']],'intentional_contrast'),
 ([['navy'],['blue']],'neutral_accent'),([['red'],['blue']],'stronger_contrast'),([['red','blue'],['yellow']],'potentially_busy'),
 ([['green'],['green']],'related'),([['blue'],['green']],'analogous'),([['teal'],['red']],'limited_hue'),
 ([['multicoloured'],['black']],'insufficient')])
def test_distinct_colour_relationships_do_not_become_indiscriminate_praise(palettes,relation):
    args=args_for(palettes);d=colour.evaluate(args[1],args[2]);assert d['relation']==relation
    if relation in ('intentional_contrast','stronger_contrast','potentially_busy'):assert d['state']=='mixed'
    assert d['primary_colour_inferred'] is False


def test_overlapping_labels_are_not_extra_accents_or_a_physical_colour_count():
    args=args_for([['olive','green'],['beige']]);d=colour.evaluate(args[1],args[2]);p=d['projection'][0]
    assert p['confirmed_names']==['olive','green'] and p['semantic_family_groups']==[['green']]
    assert p['physical_colour_count'] is None and 'overlapping' in d['text']


@pytest.mark.parametrize('state',['unknown','uncertain','unconfirmed'])
def test_unknown_or_unconfirmed_colour_evidence_identifies_the_garment(state):
    args=args_for([['olive'],['beige']]);args[2]['item1.colours']['state']=state
    d=colour.evaluate(args[1],args[2]);assert d['state']=='unresolved' and 'shirt' in d['text'] and not d['projection'][0]['confirmed_names']


@pytest.mark.parametrize('raw,expected',[
 ('Are these colours too contrasting?','contrast'),('Do these colours clash?','contrast'),('Is there too much colour?','amount'),
 ('Are the colours too similar?','similarity'),('Does this colour combination look balanced?','balance'),('Are these colours too bright together?','brightness')])
def test_synthetic_relationship_source_frames(raw,expected):
    s=dict(field='goal',start=0,end=len(raw),text=raw);assert reader.frame(s)['relationship']==expected


@pytest.mark.parametrize('raw',['Are the colours too bright if I wear a jacket?','I would prefer a darker colour for my cotton shirt.','I must wear a darker shirt.','Do these colours clash and buy a new shirt?','How can I improve the colours without changing my shirt or trousers?'])
def test_source_frames_preserve_real_conditions_and_unrepresented_scope(raw):
    assert reader.frame(dict(field='goal',start=0,end=len(raw),text=raw)) is None


@pytest.mark.parametrize('direction',['darker','lighter','brighter','more muted','less colourful','more neutral'])
def test_optional_relative_colour_directions_are_not_exact_mandatory_colours(direction):
    raw='I would prefer '+direction+' colours for my shirt.';f=reader.frame(dict(field='goal',start=0,end=len(raw),text=raw))
    assert f['kind']=='colour_preference' and f['direction']==direction and f['member']['category']=='shirt'


def test_development_only_keep_control_through_actual_route(active,monkeypatch):
    row=development_keep_control();monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.COLOUR);monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    result=evaluate(active,body(row));e=result['occasion_feedback']['review_assessment']['appearance_evaluation']
    assert e['advice'] and all('student1-2' not in a['garment_ids'] for a in e['advice'])
    assert 'Keep your trousers' in e['improvement'] and e['restriction_bindings'][0]['garment_ids']==['student1-2']


@pytest.mark.parametrize('field,expected',[('palette_colour',False),('primary_colour',None)])
def test_exact_and_qualified_colour_requirements_are_never_satisfied_by_family_aliases(field,expected):
    from app.application.outfit_review import review_requirement_v122
    c=dict(inventory=[dict(alias='item1',id='g',label='shirt')],facts={'item1.category':['shirt'],'item1.role':['upper'],'item1.colours':['olive']},references={'item1.category':dict(state='confirmed',value=['shirt'],garment_ids=['g'])})
    e=dict(scope_uncertain=False,applicable_items=['item1'],quantifier='exists',predicates=[dict(attribute='category',operator='in',values=['shirt']),dict(attribute=field,operator='contains_any' if field=='palette_colour' else 'in',values=['green'])])
    assert review_requirement_v122.comparison(e,c)[0] is expected


def test_new_reference_family_matching_is_unique_but_historical_policy_is_unchanged():
    args=args_for([['olive'],['beige']]);s=dict(category='shirt',role='upper',reference_attributes=[dict(attribute='primary_colour',value='green')])
    assert feedback.bind([s],args[1],args[2])[0][0][1]['id']==args[1][0]['id']
    assert feedback.parent.bind([s],args[1],args[2])[1]
    duplicate=deepcopy(args[1][0]);duplicate['id']='duplicate';args[1].append(duplicate)
    for k,v in list(args[2].items()):
        if k.startswith('item1.'):args[2]['item3.'+k.split('.')[1]]=dict(v,garment_ids=['duplicate'])
    assert feedback.bind([s],args[1],args[2])[1]


def test_new_version_is_inactive_until_explicit_dispatch_selection(monkeypatch):
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.DIVERSE)
    with pytest.raises(ValueError):review_dispatch.resolve(reader.VERSION)
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.COLOUR)
    assert review_dispatch.resolve(reader.VERSION)[1]==feedback.VERSION
    assert review_dispatch.resolve(review_dispatch.DIVERSE)[1]=='active-review-request-feedback-1.4.2'


@pytest.mark.parametrize('value',sorted(colour.COLOURS))
def test_complete_colour_vocabulary_exact_reference_and_typed_requirement_boundary(value):
    from tests.test_outfit_review_request_understanding import parsed
    from app.domain.value_objects.garment_description_evidence import CANONICAL_ENUMS
    args=args_for([[value],['beige']]);s=dict(category='shirt',role='upper',reference_attributes=[dict(attribute='primary_colour',value=value)])
    # Multicoloured is an exact editable label, not evidence of component hues.
    assert feedback.bind([s],args[1],args[2])[0][0][1]['id']==args[1][0]['id']
    raw=f'I must wear {value} shirt.';annotations=[('PRON','I','nsubj',2),('AUX','must','aux',2),('VERB','wear','ROOT',2),('ADJ',value,'amod',4),('NOUN','shirt','dobj',2),('PUNCT','.','punct',2)]
    def unavailable(*a):raise ValueError('CPU source control, no model execution')
    q=reader.interpret(raw,'','',parser=lambda _:parsed(raw,annotations,2),compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    if value in CANONICAL_ENUMS['primary_colour']:
        predicates=q['clauses'][0]['document']['hard_intent']['conditions']['groups'][0]['conditions'];assert dict(attribute='palette_colour',operator='contains_any',values=[value]) in predicates
    else:assert not q['clauses'] and q['unresolved'][0]['kind']=='unsupported_colour_condition' and q['unresolved'][0]['source']['text']==raw


@pytest.mark.parametrize('raw,annotations,root',[
 ('Are the colours too contrasting?', [('AUX','be','cop',4),('DET','the','det',2),('NOUN','colour','nsubj',4),('ADV','too','advmod',4),('ADJ','contrasting','ROOT',4),('PUNCT','?','punct',4)],4),
 ('I would prefer a darker colour for my shirt.', [('PRON','I','nsubj',2),('AUX','would','aux',2),('VERB','prefer','ROOT',2),('DET','a','det',5),('ADJ','dark','amod',5),('NOUN','colour','dobj',2),('ADP','for','prep',5),('PRON','my','poss',8),('NOUN','shirt','pobj',6),('PUNCT','.','punct',2)],2),
])
def test_single_parse_entry_runs_colour_correction_with_labelled_dependency_controls(raw,annotations,root):
    from tests.test_outfit_review_request_understanding import parsed
    calls=[]
    def parser(t):calls.append(t);return parsed(t,annotations,root)
    def unavailable(*a):raise ValueError('No retained model evidence; synthetic dependency control')
    q=reader.interpret(raw,'','',parser=parser,compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert calls==[raw] and q['fully_interpreted'] and not q['clauses']
    assert q['semantic_evidence'][-1]['prediction'] is None


@pytest.mark.parametrize('row',CASES,ids=lambda r:r['id'])
def test_original_source_binding_and_new_replay_are_idempotent(row):
    q=row['request'];assert reader.validate(q,row['sources'])==q and reader.replay_retained(q)==q
    changed=deepcopy(q);changed['sources']['goal']+=' altered'
    with pytest.raises(ValueError):reader.validate(changed,changed['sources'])


def test_colour_family_selection_never_uses_unknown_competitors_or_counts_one_item_twice():
    args=args_for([['olive'],['beige']]);s=dict(category='shirt',role='upper',reference_attributes=[dict(attribute='primary_colour',value='green')])
    assert len(feedback.bind([s,s],args[1],args[2])[0])==1
    args[1][1]['category']='unknown';args[2]['item2.category'].update(state='unknown',value=['unknown'])
    assert feedback.bind([s],args[1],args[2])[1]


@pytest.mark.parametrize('kind',['general_appearance','colour_coordination','improvement'])
def test_new_feedback_preserves_confirmed_names_and_policy_identity_on_successful_outfits(kind):
    for palettes in ([['white'],['navy']],[['black'],['white']],[['olive','green'],['beige']]):
        args=args_for(palettes);args[0]['request']['intents'][0]['kind']=kind;old=deepcopy(args);v=feedback.evaluate(*args)
        assert args==old and v==feedback.evaluate(*args) and v['scores'] is None
        for d in v['dimensions']:
            if d['dimension']=='colour':assert d['state']=='positive' and d['complete']


def test_simple_colour_conflict_does_not_recommend_changing_protected_trousers():
    args=args_for([['olive','green'],['beige']]);q=deepcopy(CASES[7]['request']);span=q['intents'][0]['source']
    q['restrictions']=[dict(source=span,kind='keep_garment',selectors=[dict(category='trousers',role='lower')],reference_attributes=[],state='pending_inventory_binding')]
    args[0]['request']=q
    from app.application.outfit_review import review_feedback,review_requirement_v122
    from tests.test_reviewer_diverse_feedback import build_for
    # A typed handoff uses the real compiled group and independent comparator.
    c=dict(inventory=[dict(alias=f'item{n}',id=g['id'],label=g['category']) for n,g in enumerate(args[1],1)],facts={k:v['value'] for k,v in args[2].items() if v['state']=='confirmed'},references=args[2],confirmation_sha256='f'*64)
    args[0]['requirements']=review_feedback._requirement_results(q,c,clause_model=feedback.base.parent.CompiledReviewClause,requirement_reader=review_requirement_v122)
    v=feedback.evaluate(*args);assert v['overall'].startswith('Your outfit does not meet') and 'asked to keep' in v['improvement'] and not v['advice']


@pytest.mark.parametrize('field,value,expected',[
 ('palette_colour','olive',False),('palette_colour','navy',False),('palette_colour','black',True),('primary_colour','black',None)])
@pytest.mark.parametrize('quantifier',['exists','none','all_present'])
def test_comparator_quantifiers_remain_exact_with_unordered_palette(field,value,expected,quantifier):
    from app.application.outfit_review import review_requirement_v122
    c=dict(inventory=[dict(alias='item1',id='g',label='shirt')],facts={'item1.category':['shirt'],'item1.role':['upper'],'item1.colours':['black','green']},references={'item1.category':dict(state='confirmed',value=['shirt'],garment_ids=['g'])})
    e=dict(scope_uncertain=False,applicable_items=['item1'],quantifier=quantifier,predicates=[dict(attribute='category',operator='in',values=['shirt']),dict(attribute=field,operator='contains_any' if field=='palette_colour' else 'in',values=[value])])
    result=review_requirement_v122.comparison(e,c)[0]
    assert result is (None if expected is None else not expected if quantifier=='none' else expected)


def test_partial_colour_review_names_the_missing_garment_without_losing_valid_findings():
    args=args_for([['olive','green'],['beige']]);extra=deepcopy(args[1][0]);extra.update(id='unconfirmed-footwear',category='footwear',role='footwear',colours=dict(state='unknown',values=[]));args[1].append(extra)
    for key,v in list(args[2].items()):
        if key.startswith('item1.'):
            field=key.split('.')[1];value=extra[field];args[2]['item3.'+field]=dict(v,garment_ids=[extra['id']],value=value['values'] if isinstance(value,dict) else [value],state='unknown' if field=='colours' else 'confirmed')
    d=colour.evaluate(args[1],args[2]);assert d['state']=='positive' and not d['complete'] and 'earthy' in d['text'] and 'footwear remain unconfirmed' in d['text']
    assert len(d['evidence_refs'])==2


@pytest.mark.parametrize('raw,phrase',[
 ('Are these colours too bright together?','brightness or saturation'),
 ('Does this colour combination look balanced?','area coverage'),
 ('Are these colours too similar?','desired look'),
 ('Do these colours clash?','not establish a colour clash')])
def test_actual_assessment_preserves_uncertainty_for_subjective_relationship_questions(raw,phrase):
    row=deepcopy(CASES[0]);q=row['request'];s=dict(field='goal',start=0,end=len(raw),text=raw)
    q.update(version=reader.parent.VERSION,sources=dict(goal=raw,occasion='',requirements=''),intents=[],clauses=[],occasions=[],comparison_scopes=[],appearance_targets=[],restrictions=[],components=[dict(source=s,speech_act='SYNTHETIC_DEVELOPMENT_CONTROL')],semantic_evidence=[],unresolved=[],fully_interpreted=True)
    q['identity_sha256']=reader.digest({k:v for k,v in q.items() if k!='identity_sha256'});q=reader.replay_retained(q)
    args=args_for([['olive','green'],['beige']]);args[0]['request']=q;value=feedback.evaluate(*args)
    assert phrase in str(value) and value['dimensions'][0]['requested_precision_assessment'] is None
    assert not any(d['dimension'] in ('style','pattern') for d in value['dimensions'])


def test_mixed_same_garment_palette_does_not_transfer_attributes_to_a_requirement():
    from app.application.outfit_review import review_requirement_v122
    c=dict(inventory=[dict(alias='item1',id='shirt',label='shirt'),dict(alias='item2',id='trousers',label='trousers')],facts={'item1.category':['shirt'],'item1.role':['upper'],'item1.colours':['black'],'item2.category':['trousers'],'item2.role':['lower'],'item2.colours':['beige']},references={'item1.category':dict(state='confirmed',value=['shirt'],garment_ids=['shirt']),'item2.category':dict(state='confirmed',value=['trousers'],garment_ids=['trousers'])})
    entry=dict(scope_uncertain=False,applicable_items=['item1','item2'],quantifier='exists',predicates=[dict(attribute='category',operator='in',values=['trousers']),dict(attribute='palette_colour',operator='contains_any',values=['black'])])
    assert review_requirement_v122.comparison(entry,c)[0] is False


def test_multiple_requirements_do_not_receive_a_single_unverified_replacement():
    args=args_for([['olive','green'],['beige']]);q=deepcopy(CASES[7]['request']);args[0]['request']=q
    from app.application.outfit_review import review_feedback,review_requirement_v122
    c=dict(inventory=[dict(alias=f'item{n}',id=g['id'],label=g['category']) for n,g in enumerate(args[1],1)],facts={k:v['value'] for k,v in args[2].items() if v['state']=='confirmed'},references=args[2],confirmation_sha256='f'*64)
    records=review_feedback._requirement_results(q,c,clause_model=feedback.base.parent.CompiledReviewClause,requirement_reader=review_requirement_v122)
    extra=deepcopy(records[0]);extra['identity_sha256']='d'*64;extra['predicates'].append(dict(attribute='material',operator='contains_any',values=['cotton']));extra.update(truth=None,disposition='unresolved',reason='unsupported_criteria')
    args[0]['requirements']=[*records,extra];v=feedback.evaluate(*args)
    assert not v['advice'] and 'black pair' not in v['improvement']


def test_positive_colour_finding_cannot_override_a_general_style_concern():
    args=setup(fixture('formal_shirt_sporty_shorts'),'general_appearance');old=feedback.parent.evaluate(*args);new=feedback.evaluate(*args)
    assert old['overall']==new['overall'] and 'contrast' in new['overall']
