"""Existing owner review retrieval and ordinary edit persistence; no model execution."""
from copy import deepcopy
import json
import pytest
from app.application.wardrobe import description_projector as d, owner_style_confirmation as owner
from app.application.wardrobe.description_normalizer import qualified
from app.application.wardrobe.description_policy import DescriptionPolicy
from tests.test_description_persistence import description_api, garment, body, read_row
from tests.test_everyday_context import everyday_api, release, lifecycle
from tests.test_owner_style_confirmation import add, edit

POLICY = DescriptionPolicy.load()


def row():
    attrs = {'style': ['casual']}
    owner.admit(attrs, owner.event('a', 'i', 'j', 'vest', 'm', 'casual', '2026-11-30T10:00:00+08:00', 'candidate_accept'))
    return dict(id='g', user_id='a', processing_item_id='i', category='vest',
        preferred_media_id='m', style_tags='["casual"]', attributes_json=json.dumps(attrs), additional_attributes=json.dumps(attrs))


def field(r):
    return d.project(r, 'a', POLICY).to_dict()['fields']['style']


def test_current_existing_owner_event_is_reused_read_only_and_deterministically():
    r = row(); before = deepcopy(r); result = field(r)
    assert qualified(result) and result == field(r) and r == before
    audit = json.loads(r['attributes_json'])[owner.KEY]
    assert result['selected']['source_revision'] == d.digest(audit)
    assert result['selected']['recorded_at'] == audit['confirmed_at']
    assert result['canonical_values'] == ['casual']
    assert not qualified(d.project(r, 'a', POLICY).to_dict()['fields']['material'])


@pytest.mark.parametrize('spelling',['CASUAL',' casual '])
def test_existing_confirmed_canonical_style_retains_legacy_source_bytes(spelling):
    r=row();attrs=json.loads(r['attributes_json']);attrs['style']=[spelling]
    r.update(attributes_json=json.dumps(attrs),additional_attributes=json.dumps(attrs),style_tags=json.dumps([spelling]))
    before=deepcopy(r);result=field(r)
    assert qualified(result) and result['canonical_values']==['casual']
    assert result['selected']['source_digest']==d.digest([spelling])
    assert r==before


@pytest.mark.parametrize('mutation', ['owner','entity','category','media','review_hash','time','event','style','column','mirror','missing','model_only','generic_accepted'])
def test_wrong_stale_or_unconfirmed_review_cannot_qualify(mutation):
    r = row(); attrs = json.loads(r['attributes_json']); audit = attrs[owner.KEY]
    key = {'owner':'owner_id', 'entity':'entity_id', 'category':'category', 'media':'media_id', 'review_hash':'review_sha256', 'time':'confirmed_at', 'event':'event', 'style':'style'}.get(mutation)
    if key: audit[key] = 'wrong'
    if mutation == 'missing': attrs.pop(owner.KEY)
    if mutation == 'model_only': attrs = {'style':['casual'], 'fashionpedia_visible_attributes':{'style':{'value':'casual'}}}
    if mutation == 'generic_accepted': attrs = {'style':['casual'], 'review_status':'confirmed'}
    if mutation == 'mirror': attrs[owner.KEY]['entity_id'] = 'different'
    r['attributes_json'] = json.dumps(attrs)
    if mutation != 'mirror': r['additional_attributes'] = r['attributes_json']
    if mutation == 'column': r['style_tags'] = '["classic"]'
    assert not qualified(field(r))


def test_garment_edit_event_binds_the_registered_garment_not_processing_item():
    r = row(); attrs = json.loads(r['attributes_json'])
    owner.admit(attrs, owner.event('a', 'g', None, 'vest', 'm', 'casual', '2026-11-30T10:00:00+08:00', 'garment_edit'))
    r.update(attributes_json=json.dumps(attrs), additional_attributes=json.dumps(attrs))
    assert qualified(field(r))


def test_explicit_typed_unknown_is_not_replaced_by_older_style_confirmation():
    r = row(); attrs = json.loads(r['attributes_json'])
    _, plan = d.prepare_update(r, 'a', {'description_update':{'contract':d.UPDATE_CONTRACT, 'expected_revision':d.revision(r,'a'), 'operations':{'style':{'kind':'clear'}}}}, POLICY)
    attrs['style'] = None
    d.finish_update(r, 'a', attrs, 'vest', 'm', plan, POLICY, '2026-11-30T11:00:00+08:00')
    # Even a stale caller retaining an old review cannot override the withdrawal.
    r.update(attributes_json=json.dumps(attrs), additional_attributes=json.dumps(attrs), style_tags=None)
    assert field(r)['state'] == 'Absent' and not qualified(field(r))


def test_candidate_acceptance_and_unchanged_prefill_are_not_human_evidence():
    r = row(); payload = {'pattern':'plain', 'attributes':{'style':['casual'], 'material':['cotton']}}
    assert d.prepare_update(r,'a',payload,POLICY,candidate=True)[1] is None
    assert d.prepare_update(r,'a',{'attributes':{'style':['casual']}},POLICY,manual_edits=True)[1] is None


def test_authenticated_ordinary_edit_persists_only_changed_canonical_fields(description_api):
    client, create = description_api; gid = create(['casual']); before = garment(client,gid)
    response = client.patch('/api/v1/wardrobe/garments/'+gid, json={'pattern':'floral', 'attributes':{'material':['cotton'], 'fit':'regular', 'style':['casual']}})
    assert response.status_code == 200, response.text
    g = response.json()
    for name, value in [('pattern','floral'),('material','cotton'),('silhouette','regular')]:
        assert g['description']['source_qualified'][name]
        assert g['description']['evidence']['fields'][name]['canonical_values'] == [value]
    assert not g['description']['source_qualified']['style']
    saved = read_row(gid)
    assert json.loads(saved['attributes_json'])[d.KEY] == json.loads(saved['additional_attributes'])[d.KEY]
    assert garment(client,gid)['description'] == g['description']


def test_unknown_edit_withdraws_previous_qualification_without_qualifying_it(description_api):
    client, create = description_api; gid = create(['casual'])
    assert client.patch('/api/v1/wardrobe/garments/'+gid,json={'attributes':{'material':['cotton']}}).status_code == 200
    response = client.patch('/api/v1/wardrobe/garments/'+gid,json={'attributes':{'material':['unverified mystery textile']}})
    assert response.status_code == 200
    g = response.json(); assert not g['description']['source_qualified']['material']
    assert g['description']['evidence']['fields']['material']['state'] == 'Stale'


def test_existing_saved_style_confirmation_needs_no_second_confirmation(description_api):
    client, _ = description_api; gid = add(client)
    g = garment(client,gid)
    assert g['description']['source_qualified']['style']
    audit = deepcopy(g['attributes'][owner.KEY])
    response = client.patch('/api/v1/wardrobe/garments/'+gid,json={'name':'New name'})
    assert response.status_code == 200 and response.json()['description']['source_qualified']['style']
    assert response.json()['attributes'][owner.KEY] == audit
    current = response.json()
    result = client.post('/api/v1/wardrobe/garments/'+gid+'/contextual-suitability',json={'revision':current['contextual_edit']['revision'],'review_style':False})
    assert result.status_code == 200, result.text
    assert not garment(client,gid)['description']['source_qualified']['style']


def test_model_only_saved_values_stay_unqualified(description_api):
    client, _ = description_api; gid = add(client,intent=False)
    assert not garment(client,gid)['description']['source_qualified']['style']


@pytest.mark.parametrize('expected,status',[(None,428),('0'*64,409),('current',200)])
def test_ordinary_tag_edit_still_requires_exact_client_revision(description_api,expected,status):
    from app.application.wardrobe.garment_tag_edit import tag_revision
    client, create = description_api;gid=create(['casual']);before=read_row(gid)
    # A plain literal tag is eligible for field evidence, but that must never
    # authorize the tag write or replace the client's concurrency revision.
    headers={} if expected is None else {'If-Match':tag_revision(before) if expected=='current' else expected}
    response=client.patch('/api/v1/wardrobe/garments/'+gid,json={'attributes':{'custom_tags':['literal note']}},headers=headers)
    assert response.status_code==status,response.text
    if status==200:
        assert response.json()['description']['source_qualified']['descriptive_tags']
    else:
        assert read_row(gid)==before


@pytest.mark.parametrize('field,value', [('style','casual'), ('material','cotton'), ('pattern','floral')])
def test_owned_registered_query_reaches_hard_and_optional_comparators_without_reconfirmation(description_api,field,value):
    from app.infrastructure.persistence.confirmed_garment_query_adapter import SqliteConfirmedGarmentQuery
    from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy
    from app.development.mixed_wardrobe import core
    from app.development.recommender_language import soft_selection
    from app.domain.value_objects.attribute_conditions import AttributeConditions
    client, _ = description_api; gid = add(client)
    if field != 'style':
        change = {'pattern':value} if field == 'pattern' else {'attributes':{'material':[value]}}
        response=client.patch('/api/v1/wardrobe/garments/'+gid,json=change)
        assert response.status_code == 200, response.text
    saved=read_row(gid)
    members=SqliteConfirmedGarmentQuery().get_confirmed_garment_descriptions(saved['user_id'],POLICY)
    item=next(m for m in members if m.snapshot.garment_id==gid)
    original=core.OriginalRow(item.snapshot,item.description.to_dict(),{},AttributeEvidencePolicy.load())
    rows={gid:original};key=(('one_piece',gid),);op='in' if field=='pattern' else 'contains_any'
    # This integration check needs one explicit condition, not the historical
    # finite-label suite's private coverage artefact at module import time.
    groups=AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=[
        dict(id='g01',role='one_piece',quantifier='exists',conditions=[
            dict(id='c01',attribute=field,operator=op,values=[value])])])).to_dict()['groups']
    assert core.first_hard(key,groups,rows,'owned') == core.independent_hard(key,groups,rows,'owned') == 'Pass'
    wish=dict(id='w01',role='one_piece',quantifier='exists',negative=False,source={'kind':'disposable_owner_event'},predicates=[dict(attribute=field,operator=op,values=[value])])
    assert soft_selection.evaluate(key,wish,rows,'owned') == soft_selection.evaluate(key,wish,rows,'owned',independent=True)
    assert soft_selection.evaluate(key,wish,rows,'owned')['state'] == 'Satisfied'
