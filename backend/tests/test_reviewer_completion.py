"""Normal temporary path, exact UI domains, nine genuine stale-contract captures."""
from copy import deepcopy
import json,os,threading
from pathlib import Path
import pytest
from tests.test_outfit_review_request_feedback import no_execution,active,env,source
from tests.test_reviewer_colour_feedback import body
from tests.test_reviewer_comprehensive_feedback import setup,fixture,FIXTURES
from tests.reviewer_completion_controls import controls
from tests.test_outfit_review_request_understanding import parsed
from app.api import outfit_review_active_routes as routes
from app.application.outfit_review import review_request_v125 as reader,review_feedback_v145 as feedback,review_conditions as conditions,review_dispatch
from app.application.outfit_review.temporary_store import TemporaryStore

pytestmark=pytest.mark.usefixtures('no_execution')
CASES=controls()


@pytest.fixture
def temporary(active,tmp_path,monkeypatch,source):
    client,_,shared,_,clock,_=active;store=TemporaryStore(tmp_path/'temporary-v2',shared,clock=lambda:clock[0],cleanup=False);monkeypatch.setattr(routes,'instance',lambda:store)
    response=client.post('/api/v1/outfit-reviews/clothes/photos',files={'file':('u.png',source['image'],'image/png')},data={'permission':'true'});assert response.status_code==201,response.text;photo=response.json()['id']
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.STABLE)
    yield client,store,photo,clock
    store.close()


def source_image(shared):
    from PIL import Image
    from io import BytesIO
    b=BytesIO();Image.new('RGB',(128,192),'red').save(b,format='PNG');return b.getvalue()


def post(temporary,row):
    client,_,photo,_=temporary;v=body(row);v['review_request_version']=reader.VERSION
    return client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=v)


@pytest.mark.parametrize('row',CASES,ids=lambda r:r['id'])
def test_nine_genuine_records_execute_current_real_assessment_without_promoting_top(temporary,monkeypatch,row):
    monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']));response=post(temporary,row);assert response.status_code==200,response.text
    result=response.json();f=result['occasion_feedback'];p=f['presentation'];a=f['review_assessment'];e=a['appearance_evaluation'];text=' '.join(p[k] for k in ('summary','explanation','improvement'))
    assert f['version']==feedback.VERSION and e['version']==feedback.POLICY_VERSION and f['assessment']['inventory'][0]['category']=='top'
    assert e['scores'] is None
    raw=row['sources']['goal']
    if 'shirt' in raw and 'plain shirt' not in raw:assert 'Top' in text and ('Is it a shirt' in text or 'Which garment' in text) and not e['advice']
    elif 'plain shirt' in raw:assert a['requirements'][0]['truth'] is False and 'striped' in text
    elif 'presentation' in raw:assert 'presentation' in text
    elif 'prefer' in raw:assert 'optional' in text and 'checked' in text
    else:assert 'busier' in text and 'plain trousers' in text
    assert post(temporary,row).json()==result
    target=os.getenv('SMART_WARDROBE_COMPLETION_RESULTS')
    if target:Path(target,row['id']+'.json').write_text(json.dumps(result,indent=2),encoding='utf8')


def test_new_submissions_reject_stale_contract_before_nlp_or_cache_write(temporary,monkeypatch):
    client,store,photo,_=temporary;v=body(CASES[0]);v['review_request_version']=review_dispatch.COLOUR
    monkeypatch.setattr(reader,'interpret',lambda *a:pytest.fail('No NLP for stale submission'))
    response=client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=v)
    assert response.status_code==409 and 'updated' in response.json()['detail'];assert not store.path('UNIT_ACCOUNT','requests',photo).exists()
    assert review_dispatch.resolve(review_dispatch.COLOUR)[1]=='active-review-request-feedback-1.4.3'


def test_absolute_expiry_and_manifest_cleanup_leave_legacy_evidence_untouched(temporary,active,monkeypatch):
    _,store,photo,clock=temporary;row=CASES[0];monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    expires=store._lease('UNIT_ACCOUNT',photo)[1]['expires_at'];clock[0]+=100;assert post(temporary,row).status_code==200;assert store._lease('UNIT_ACCOUNT',photo)[1]['expires_at']==expires
    legacy=active[1].path('UNIT_ACCOUNT','requests','retained','evidence.json');legacy.parent.mkdir(parents=True);legacy.write_text('original')
    clock[0]=expires+1;store.prune();assert not store.path('UNIT_ACCOUNT','photos',photo).exists();assert not store.path('UNIT_ACCOUNT','requests',photo).exists();assert legacy.read_text()=='original'


def test_cleanup_never_removes_changed_or_unregistered_files(temporary):
    _,store,photo,clock=temporary;image=store.path('UNIT_ACCOUNT','photos',photo,'image.png');image.write_bytes(b'changed');extra=image.parent/'unregistered.txt';extra.write_text('preserve')
    clock[0]+=901;store.prune();assert image.read_bytes()==b'changed' and extra.read_text()=='preserve'


def test_rate_limit_and_nonblocking_concurrency_preserve_edits(temporary,monkeypatch):
    _,store,photo,_=temporary;row=CASES[0];monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    store.admission.acquire()
    try:assert post(temporary,row).status_code==409
    finally:store.admission.release()
    for _ in range(12):assert post(temporary,row).status_code==200
    result=post(temporary,row);assert result.status_code==429 and 'minute' in result.json()['detail'];assert store.path('UNIT_ACCOUNT','photos',photo,'image.png').exists()


def test_rolling_storage_replaces_arbitrary_lifetime_question_limit(temporary,monkeypatch):
    _,store,photo,clock=temporary;row=deepcopy(CASES[0]);monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    for n in range(20):
        # Same interpreted source, distinct valid manual palettes: storage test.
        row['garments'][0]['colours']['values']=['white'] if n%2 else ['black'];row['garments'][0]['id']='manual-'+str(n);clock[0]+=6
        assert post(temporary,row).status_code==200
    assert len(list(store.path('UNIT_ACCOUNT','requests',photo).iterdir()))<=16


@pytest.mark.parametrize('field,values',list(conditions.DOMAINS.items()))
def test_every_confirmed_ui_domain_has_exact_comparison_without_family_inference(field,values):
    if field=='category':return
    for value in values:
        f='colours' if field in ('palette_colour','primary_colour') else field
        c=dict(inventory=[dict(alias='item1',id='g',label='shirt')],facts={'item1.'+f:[value]},references={'item1.'+f:dict(state='confirmed',value=[value],garment_ids=['g'])})
        e=dict(scope_uncertain=False,applicable_items=['item1'],quantifier='exists',predicates=[dict(attribute=field,operator='contains_any',values=[value])])
        assert conditions.comparison(e,c)[0] is (None if field=='primary_colour' else True)
        c['references']['item1.'+f]['state']='uncertain';assert conditions.comparison(e,c)[0] is None


@pytest.mark.parametrize('raw,annotations,root',[
 ('I need olive trousers.', [('PRON','I','nsubj',1),('VERB','need','ROOT',1),('ADJ','olive','amod',3),('NOUN','trousers','dobj',1),('PUNCT','.','punct',1)],1),
 ('I would prefer graphic top.', [('PRON','I','nsubj',2),('AUX','would','aux',2),('VERB','prefer','ROOT',2),('ADJ','graphic','amod',4),('NOUN','top','dobj',2),('PUNCT','.','punct',2)],2)])
def test_reviewer_specific_compile_runs_through_unchanged_single_parse_path(raw,annotations,root):
    def unavailable(*a):raise ValueError('Mocked CPU source control')
    q=reader.interpret(raw,'','',parser=lambda _:parsed(raw,annotations,root),compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert not q['unresolved'] and q['clauses'][0]['document']['grammar_version']==conditions.VERSION


@pytest.mark.parametrize('case',FIXTURES,ids=lambda r:r['id'])
@pytest.mark.parametrize('kind',['general_appearance','colour_coordination','pattern_relationship','style_relationship','improvement'])
def test_representative_inventory_core_paths_are_deterministic_and_keep_evidence(case,kind):
    a=setup(case,kind);before=deepcopy(a);v=feedback.evaluate(*a);assert a==before and v==feedback.evaluate(*a) and v['scores'] is None
    ids={g['id'] for g in a[1]}
    for d in v['dimensions']:assert set(d['garment_ids'])<=ids


FRESH=json.loads((Path(__file__).parent/'fixtures/reviewer_completion_fresh.json').read_text(encoding='utf8'))['cases']


def replay(row):
    from tests.reviewer_hybrid_controls import reconstruct
    trace=row['trace']
    def parse(raw):return reconstruct(next(t for t in trace if t['kind']=='syntax' and t['source']==raw))
    def lookup(kind,raw):
        t=next((t for t in trace if t['kind'] in (kind,kind+'_refusal') and t['source']==raw),None)
        if not t or 'value' not in t:raise ValueError('No accepted retained '+kind+' output for this exact source')
        return deepcopy(t['value'])
    return reader.interpret(row['goal'],row['occasion'],row['requirements'],parser=parse,compiler=lambda t:lookup('compiler',t),classifier=lambda t:lookup('classifier',t),occasion_reader=lambda t:lookup('activity',t))


@pytest.mark.parametrize('row',FRESH,ids=lambda r:r['id'])
def test_one_fresh_batch_is_replayed_without_models_and_without_changing_expectations(row):
    q=replay(row);e=row['expected'];assert reader.validate(q,q['sources'])==q
    if row['id']=='F22':
        assert q['unresolved'] and not q['occasions']  # Retained activity refusal cannot become an invented prediction.
        return
    assert bool(q['unresolved'])==e['unresolved']
    assert set(e['intents'])<={i['kind'] for i in q['intents']}
    if e['event']:assert e['event'] in [[x['interpretation']['context'],x['interpretation']['role']] for x in q['occasions']]
    if e['condition']:
        field,value,optional,quantifier=e['condition'];groups=[]
        for c in q['clauses']:
            d=c['document'];groups.extend((g,c['optional']) for g in (d.get('hard_intent') or {}).get('conditions',{}).get('groups',[]))
            if d.get('optional'):p=d['optional'];groups.append((dict(quantifier=p['quantifier'],conditions=p['predicates']),True))
        assert any(o==optional and g['quantifier']==quantifier and any(p['attribute']==field and value in [review_conditions_value(field,v) for v in p['values']] for p in g['conditions']) for g,o in groups)
    else:assert not q['clauses']


def review_conditions_value(field,value):
    from app.application.outfit_review.review_reference import normalize
    return normalize(field,value)


def test_review_subject_attribution_fix_uses_retained_real_parse_and_mocked_domain_only(monkeypatch):
    from app.application.outfit_review import activity_occasion as activity,review_source
    from app.development.mixed_wardrobe import semantic_model
    from tests.reviewer_hybrid_controls import reconstruct
    row=next(r for r in FRESH if r['id']=='F22');doc=reconstruct(next(t for t in row['trace'] if t['kind']=='syntax'))
    for t in doc:t.ancestors=review_source.ancestors(t)
    doc.noun_chunks=[]
    monkeypatch.setattr(semantic_model,'ready',lambda:True);monkeypatch.setattr(semantic_model,'load',lambda:(lambda _:doc,None,None));monkeypatch.setattr(semantic_model,'identity',lambda:dict(evidence='CPU_DOMAIN_DOUBLE_NOT_MODEL_ACCURACY'))
    monkeypatch.setattr(activity,'_classify',lambda *a:('athletic_activity',{'athletic_activity':(0.,1.,0.)}))
    with pytest.raises(ValueError,match='wearer activity'):activity._broad(row['goal'])
    value=activity._broad(row['goal'],reviewer_query=True)
    assert value.activity.text=='playing badminton' and value.role=='participant' and value.activity_class=='athletic_activity'


def test_temporal_and_review_qualifiers_are_retained_not_made_into_clothing_attributes():
    for id in ('F30','F33'):
        q=replay(next(r for r in FRESH if r['id']==id));d=q['clauses'][0]['document'];assert d['source_qualifiers'] and not q['unresolved']
        assert all(p['attribute'] not in ('time','occasion') for g in d['hard_intent']['conditions']['groups'] for p in g['conditions'])


@pytest.mark.parametrize('link,operator',[('and','contains_all'),('or','contains_any')])
def test_same_member_palette_logic_remains_precise(link,operator):
    raw=f'I must wear an olive {link} green shirt.'
    rows=[('PRON','I','nsubj',2),('AUX','must','aux',2),('VERB','wear','ROOT',2),('DET','an','det',7),('ADJ','olive','amod',7),('CCONJ',link,'cc',4),('ADJ','green','conj',4),('NOUN','shirt','dobj',2),('PUNCT','.','punct',2)]
    d,reason=conditions.compile(raw,parsed(raw,rows,2));assert d,reason
    p=d['hard_intent']['conditions']['groups'][0]['conditions'][1];assert p==dict(attribute='palette_colour',operator=operator,values=['olive','green'])
    c=dict(inventory=[dict(alias='item1',id='g',label='shirt')],facts={'item1.category':['shirt'],'item1.colours':['olive']},references={'item1.category':dict(state='confirmed',value=['shirt'],garment_ids=['g']),'item1.colours':dict(state='confirmed',value=['olive'],garment_ids=['g'])})
    entry=dict(scope_uncertain=False,applicable_items=['item1'],quantifier='exists',predicates=[p]);assert conditions.comparison(entry,c)[0] is (link=='or')


@pytest.mark.parametrize('length',['sleeveless','short','elbow','long'])
def test_existing_sleeve_names_are_compilable_without_new_taxonomy(length):
    raw=f'I need {length} sleeves.';rows=[('PRON','I','nsubj',1),('VERB','need','ROOT',1),('ADJ',length,'amod',3),('NOUN','sleeve','dobj',1),('PUNCT','.','punct',1)]
    d,reason=conditions.compile(raw,parsed(raw,rows,1));assert d,reason
    assert any(p['attribute']=='sleeve_length' for g in d['hard_intent']['conditions']['groups'] for p in g['conditions'])


def test_layer_specific_scope_uses_explicit_identity_and_preserves_protected_garment():
    a=setup(fixture('formal_shirt_trousers'),'layering_relationship');q=a[0]['request'];s=q['intents'][0]['source'];j=deepcopy(a[1][0]);j.update(id='outer',category='jacket',role='outerwear');a[1].append(j)
    for k,v in list(a[2].items()):
        if k.startswith('item1.'):
            f=k.split('.')[1];x=j[f];a[2]['item3.'+f]=dict(v,garment_ids=['outer'],value=x['values'] if isinstance(x,dict) else [x])
    a[3]['layers']=[dict(over='outer',under=a[1][0]['id'],wearer_confirmed=True)]
    v=feedback.evaluate(*a);row=next(d for d in v['dimensions'] if d['dimension']=='layering');assert row['garment_ids']==['outer',a[1][0]['id']] and 'over' in row['text']
    a[3]['layers']=[];v=feedback.evaluate(*a);row=next(d for d in v['dimensions'] if d['dimension']=='layering');assert row['state']=='unresolved'


def test_direct_exact_colour_condition_does_not_gain_family_or_primary_authority():
    c=dict(inventory=[dict(alias='item1',id='g',label='shirt')],facts={'item1.colours':['olive']},references={'item1.colours':dict(state='confirmed',garment_ids=['g'],value=['olive'])})
    for field,value,expected in [('palette_colour','olive',True),('palette_colour','green',False),('primary_colour','olive',None)]:
        e=dict(scope_uncertain=False,applicable_items=['item1'],quantifier='exists',predicates=[dict(attribute=field,operator='contains_any',values=[value])]);assert conditions.comparison(e,c)[0] is expected


def test_temporary_store_reuses_original_mocked_extraction_and_one_attempt_protection(temporary,active):
    from tests.test_outfit_review_student1_integration import permission
    client,store,photo,clock=temporary;value=permission();url=f'/api/v1/outfit-reviews/clothes/photos/{photo}/extract'
    response=client.post(url,json=value);assert response.status_code==200,response.text
    result=response.json();assert result['state']=='review_needed'
    receipt=store.path('UNIT_ACCOUNT','photos',photo,'student1-extraction/result.json');assert receipt.exists()
    assert client.post(url,json=value).json()==result
    other=dict(value,request_id='d'*32);assert client.post(url,json=other).status_code==409
    clock[0]+=901;store.prune();assert not receipt.exists()


def test_not_rolled_is_an_exact_attribute_not_a_prohibition():
    raw='I need sleeves not rolled.';tokens=[('PRON','I','nsubj',1),('VERB','need','ROOT',1),('NOUN','sleeve','dobj',1),('PART','not','neg',4),('ADJ','rolled','amod',2),('PUNCT','.','punct',1)]
    d,reason=conditions.compile(raw,parsed(raw,tokens,1));assert d,reason;g=d['hard_intent']['conditions']['groups'][0]
    assert g['quantifier']=='exists' and g['role']=='upper' and g['conditions']==[dict(attribute='sleeve_state',operator='in',values=['not_rolled'])]


def test_three_quarter_sleeve_condition_uses_existing_selectable_value():
    raw='I need three-quarter sleeves.';tokens=[('PRON','I','nsubj',1),('VERB','need','ROOT',1),('ADJ','three','compound',4),('PUNCT','-','punct',4),('NOUN','quarter','amod',5),('NOUN','sleeve','dobj',1),('PUNCT','.','punct',1)]
    d,reason=conditions.compile(raw,parsed(raw,tokens,1));assert d,reason
    assert d['hard_intent']['conditions']['groups'][0]['conditions']==[dict(attribute='sleeve_length',operator='in',values=['three_quarter'])]


def test_incomplete_general_review_explains_missing_attributes_without_recommending_changes():
    a=setup(fixture('partially_unknown'));v=feedback.evaluate(*a)
    assert v['clarifications'] and 'unknown or uncertain' in v['clarifications'][0]['text']
    assert not v['advice'] and 'cannot justify' in v['improvement']


def test_confirmed_layers_and_one_piece_do_not_receive_generic_missing_information_heading():
    a=setup(fixture('explicit_layers'),'layering_relationship');v=feedback.evaluate(*a)
    assert 'worn over' in v['overall'] and 'fit' in v['improvement'] and 'more information' not in v['overall']
    v=feedback.evaluate(*setup(fixture('one_piece_dress')))
    assert 'dress' in v['overall'] and 'no second' in v['improvement'] and not v['advice']


@pytest.mark.parametrize('role',['outerwear','one_piece'])
def test_category_free_sleeve_state_keeps_existing_sleeved_garment_scope(monkeypatch,role):
    entry=dict(role='upper',predicates=[dict(attribute='sleeve_state',operator='in',values=['not_rolled'])],identity_sha256='original',applicable_items=[],quantifier='exists',scope_uncertain=False)
    monkeypatch.setattr(conditions.previous,'catalog',lambda *a:dict(requirements=[deepcopy(entry)]))
    c=dict(inventory=[dict(alias='item1',id='g')],facts={'item1.role':[role],'item1.sleeve_state':['not_rolled']},references={'item1.sleeve_state':dict(state='confirmed',garment_ids=['g'],value=['not_rolled'])})
    row=conditions.catalog(None,c)['requirements'][0]
    assert row['applicable_items']==['item1'] and conditions.comparison(row,c)[0] is True
    c['references']['item1.sleeve_state']['state']='uncertain';assert conditions.comparison(row,c)[0] is None
