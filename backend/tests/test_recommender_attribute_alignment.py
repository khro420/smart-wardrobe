"""Existing stored evidence through both kernels; authored CPU controls, not fashion validation."""
from copy import deepcopy
from dataclasses import replace
import json,uuid
import pytest
from app.application.recommendation import attribute_support as support,registered_recommendations as registered
from app.development.mixed_wardrobe import core,context_selection,semantic_model
from app.development.recommender_language import meaning,soft_selection
from app.domain.value_objects.attribute_conditions import FIELDS
from tests.test_attribute_qualification import make_member,condition,POLICY
from tests.test_attribute_candidate_selection import with_field
from tests.test_semantic_appearance import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post)
from tests.recommender_language_replay import install

SPECS={
 'category':('vest','in'),'garment_name':('Exact name','exact_text'),
 'primary_colour':('blue','in'),'secondary_colour':('white','in'),
 'pattern':('plain','in'),'material':('cotton','contains_any'),'style':('casual','contains_any'),
 'silhouette':('regular','in'),'neckline':('crew','in'),'sleeve_length':('short','in'),
 'colour_temperature':('cool','in'),'colour_dominance':(True,'bool_eq'),
 'palette_colour':('blue','contains_any'),'palette_coverage':({'colour':'blue','minimum':'0.5'},'coverage_ge'),
 'descriptive_tag':('control-label','exact_text'),'condition':('clean_intact','in'),
 'construction_collared':(True,'bool_eq'),'construction_structured':(False,'bool_eq'),'construction_tailored':(False,'bool_eq')}

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('No new model execution authorized')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    import spacy
    monkeypatch.setattr(spacy,'load',forbidden)

def original(item):return core.OriginalRow(item.snapshot,item.description.to_dict(),{},POLICY)
def role(item):return {'top':'upper','bottom':'lower','dress':'one_piece','outerwear':'outerwear'}[item.snapshot.structural_role]
def intent(field,value,operator):return dict(hard_intent=dict(conditions=condition(field,value,op=operator).to_dict()),optional=None,request={})

def test_one_capability_contract_includes_every_existing_typed_field():
    assert set(SPECS)==FIELDS
    assert set(support.capabilities()['mandatory_fields'])==set(support.capabilities()['preference_fields'])==FIELDS

@pytest.mark.parametrize('value',[None,{}, {'grammar_sha256':'unregistered'}])
def test_unknown_legacy_version_and_missing_resources_fail_closed(value):
    assert not support.legacy_resource(value,'unregistered-version')

@pytest.mark.parametrize('field',sorted(SPECS))
def test_qualified_stored_fields_reach_both_hard_and_preference_evaluation(field):
    value,operator=SPECS[field];raw='blue' if field=='palette_coverage' else value
    item=make_member('U',field,raw);rows={'U':original(item)};key=((role(item),'U'),)
    data=intent(field,value,operator);support.validate(data)
    groups=data['hard_intent']['conditions']['groups']
    assert core.first_hard(key,groups,rows,'scope')==core.independent_hard(key,groups,rows,'scope')=='Pass'
    wish=dict(id='w01',role=role(item),quantifier='exists',negative=False,source={'kind':'authored_confirmed_control'},predicates=[dict(attribute=field,operator=operator,values=[value])])
    soft_selection.validate([wish])
    a=soft_selection.evaluate(key,wish,rows,'scope');b=soft_selection.evaluate(key,wish,rows,'scope',independent=True)
    assert a==b and a['state']=='Satisfied'
    assert a['ledger'][0]['garment_id']=='U' and a['ledger'][0]['predicate']['attribute']==field

@pytest.mark.parametrize('field',['neckline','sleeve_length','silhouette','material','pattern','style','secondary_colour'])
@pytest.mark.parametrize('state',['missing','stale','unqualified_model'])
def test_missing_or_suggested_evidence_is_never_a_satisfied_requirement_or_preference(field,state):
    value,op=SPECS[field];item=make_member('U',field,value,state);row=original(item);rows={'U':row};key=(('upper','U'),)
    groups=condition(field,value,op=op).to_dict()['groups']
    assert core.first_hard(key,groups,rows,'s')==core.independent_hard(key,groups,rows,'s')=='Unknown'
    wish=dict(id='w01',role='upper',quantifier='exists',negative=False,source={'kind':'control'},predicates=[dict(attribute=field,operator=op,values=[value])])
    for negative in [False,True]:
        wish['negative']=negative
        assert soft_selection.evaluate(key,wish,rows,'s')['state']==soft_selection.evaluate(key,wish,rows,'s',independent=True)['state']=='Unverifiable'

def test_neckline_is_not_transferred_between_garments_or_applied_to_trousers():
    cotton=with_field(make_member('cotton','material','cotton'),'neckline','crew')
    round_=with_field(make_member('round','material','linen'),'neckline','round')
    groups=condition('material','cotton',role='upper').to_dict()['groups']
    groups[0]['conditions'].append(dict(id='c02',attribute='neckline',operator='in',values=['round']))
    rows={x.snapshot.garment_id:original(x) for x in [cotton,round_]}
    for key in [(('upper','cotton'),),(('upper','round'),)]:assert core.first_hard(key,groups,rows,'s')==core.independent_hard(key,groups,rows,'s')=='Fail'
    lower=make_member('lower','neckline','round',category='trousers')
    assert core.fact(original(lower),'neckline','s').applicability=='inapplicable'

@pytest.mark.parametrize('contextual',[False,True])
def test_neckline_runs_through_actual_candidate_selection_and_independent_verification(monkeypatch,contextual):
    from tests.test_fashion_compatibility_v2 import frozen,scope
    rows=tuple(replace(r,declaration=r.declaration|{'neckline':'round'}) for r in frozen())
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:rows)
    if contextual:data=context_selection.document('Going shopping.')
    else:
        from app.application.nlp.compositional_request_v1 import CompositionalIntent
        data=CompositionalIntent.capture('Recommend an outfit.').to_dict()
    data['hard_intent']={'conditions':condition('neckline','round',role='upper').to_dict()}
    choose=context_selection.select if contextual else core.select
    a=choose(scope(),'control','wearer',_interpret=lambda _:deepcopy(data))
    assert a['status']=='Selected'
    assert a==choose(scope(),'control','wearer',_interpret=lambda _:deepcopy(data),independent=True)

@pytest.mark.parametrize('field',sorted(SPECS))
@pytest.mark.parametrize('contextual',[False,True])
def test_every_typed_field_executes_complete_outfit_filtering(monkeypatch,field,contextual):
    from tests.test_fashion_compatibility_v2 import scope
    value,operator=SPECS[field];raw='blue' if field=='palette_coverage' else value
    upper=make_member('U',field,raw);lower=make_member('L',category='trousers')
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:tuple(map(original,[upper,lower])))
    if contextual:data=context_selection.document('Going shopping.')
    else:
        from app.application.nlp.compositional_request_v1 import CompositionalIntent
        data=CompositionalIntent.capture('Recommend an outfit.').to_dict()
    groups=condition(field,value,op=operator,role='upper').to_dict()
    data['hard_intent']={'conditions':groups}
    choose=context_selection.select if contextual else core.select
    catalog=scope();catalog['fixture']['owner_id']=upper.snapshot.user_id
    first=choose(catalog,'control','wearer',_interpret=lambda _:deepcopy(data))
    assert first['status']=='Selected',(field,first['status'])
    assert first==choose(catalog,'control','wearer',_interpret=lambda _:deepcopy(data),independent=True)

@pytest.mark.parametrize('contextual',[False,True])
def test_neckline_optional_selection_uses_existing_bounds_without_hardening(monkeypatch,contextual):
    from tests.test_fashion_compatibility_v2 import scope
    upper=make_member('U','neckline','round');lower=make_member('L',category='trousers')
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:tuple(map(original,[upper,lower])))
    if contextual:data=context_selection.document('Going shopping.')
    else:
        from app.application.nlp.compositional_request_v1 import CompositionalIntent
        data=CompositionalIntent.capture('Recommend an outfit.').to_dict()
    data['optional']=dict(role='upper',predicates=[dict(attribute='neckline',operator='in',values=['round'])],resolution={'state':'Active'})
    choose=context_selection.select if contextual else core.select
    catalog=scope();catalog['fixture']['owner_id']=upper.snapshot.user_id
    first=choose(catalog,'control','wearer',_interpret=lambda _:deepcopy(data))
    assert first['status']=='Selected' and first['optional']['state']=='Satisfied'
    assert not first['intent']['hard_intent']
    assert first==choose(catalog,'control','wearer',_interpret=lambda _:deepcopy(data),independent=True)

@pytest.mark.parametrize('version', ['registered-wardrobe-quality-1.0.0','registered-wardrobe-quality-1.1.0'])
def test_legacy_resources_remain_exact_and_do_not_admit_new_fields(version):
    value=deepcopy(support.legacy()['resources'][version]);assert support.legacy_resource(value,version)
    wrong=deepcopy(value);wrong['grammar_sha256']='0'*64
    assert not support.accepts_resources(wrong,{},version)
    with pytest.raises(ValueError):support.validate(intent('neckline','round','in'),{'resources':value})
    support.validate(intent('pattern','plain','in'),{'resources':value})
    optional=dict(hard_intent=None,request={'context':{'known':True}},optional={'role':'upper','predicates':[dict(attribute='neckline',operator='in',values=['round'])]})
    support.validate(optional,{'resources':value})

def test_signed_legacy_registered_history_is_read_without_rewriting_its_proof(mixed,monkeypatch):
    from app.application.recommendation import registered_recommendations_v2 as current
    client,old,pid,_,_,_=mixed;install(monkeypatch);monkeypatch.setenv(registered.ENV,registered.PROFILE)
    monkeypatch.setattr(registered,'guarded_propose',registered.language.propose);monkeypatch.setattr(registered,'guarded_document',registered.language.document)
    pinned=deepcopy(support.legacy()['resources'][current.VERSION])
    # Disposable simulated historical proof, not an invented live historical record.
    with monkeypatch.context() as m:
        m.setattr(current,'resources',lambda:deepcopy(pinned))
        response=post(client,pid,'I need black trousers.')
        assert response.status_code==201,response.text
        result=response.json();store=registered.RegisteredStore()
        with store.connection() as c:before=c.execute('select proof_json from '+registered.TABLE+' where id=?',(result['id'],)).fetchone()[0]
    history=client.get('/api/v1/chats/'+result['chat_id'],headers={'X-Wardrobe-Profile-Id':pid})
    assert history.status_code==200,history.text
    with store.connection() as c:after=c.execute('select proof_json from '+registered.TABLE+' where id=?',(result['id'],)).fetchone()[0]
    assert before==after and json.loads(after)['catalog']['resources']==pinned

@pytest.mark.parametrize('case_id',['F07','F09'])
def test_authenticated_confirmed_neckline_reaches_retained_request_without_model_execution(mixed,monkeypatch,case_id):
    from app.infrastructure.workflow_runtime import configure_local_workflow
    from tests.test_description_persistence import garment,body
    from tests.test_recommender_named_attributes_retained import BY_ID,docs
    client,old,pid,ids,_,_=mixed;monkeypatch.setenv(registered.ENV,registered.PROFILE)
    monkeypatch.setenv('SMART_WARDROBE_DESCRIPTION_PROFILE','description_evidence_v1');configure_local_workflow()
    target=next(g for g in client.get('/api/v1/wardrobe/garments',headers={'X-Wardrobe-Profile-Id':pid}).json() if g['id'] in ids.values() and g['category'] in ('short_sleeve_top','long_sleeve_top'))
    if case_id=='F09' and target['attributes'].get('material')==['cotton']:
        assert client.patch('/api/v1/wardrobe/garments/'+target['id'],json={'attributes':{'material':['linen']}},headers={'X-Wardrobe-Profile-Id':pid}).status_code==200
    change=body(target,{'neckline':{'kind':'set','value':'round'}}) if case_id=='F07' else {'attributes':{'material':['cotton']}}
    response=client.patch('/api/v1/wardrobe/garments/'+target['id'],json=change,headers={'X-Wardrobe-Profile-Id':pid})
    assert response.status_code==200,response.text
    assert response.json()['description']['source_qualified']['neckline' if case_id=='F07' else 'material']
    store=registered.RegisteredStore();owner=old.catalog['owner_id']
    with store.connection() as c:catalog=store.capture(c,owner,pid)
    ts=BY_ID[case_id]['tokens']
    from spacy.tokens import Doc
    from spacy.lang.en import English
    doc=Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    from app.development.recommender_language.meaning_dialogue import Conversation
    session=Conversation();v=session.open(BY_ID[case_id]['raw'],doc,evidence=BY_ID[case_id]['evidence'],owner=owner,wearer=pid,catalog=catalog)
    assert v['understanding']['selection_permitted'] and v['result']['hard_status']=='Selected'
    assert ('upper',target['id']) in v['result']['selection']['selected']
