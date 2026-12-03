"""Atomic modal saves with disposable authenticated fixtures; no model execution."""
import os,json
from pathlib import Path
from copy import deepcopy
import pytest
from tests.test_attribute_cleanup import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,prepare,garment,body,install)


def saved(client):
    job,item,update=prepare(client,None,category='short_sleeve_top',intent=False)
    assert client.post('/api/v1/processing/jobs/'+job['id']+'/review',json={'items':[update]}).status_code==200
    r=client.post('/api/v1/processing/jobs/'+job['id']+'/confirm',json={'item_ids':[item['id']],'save_mode':'garments'})
    assert r.status_code==201,r.text
    return garment(client,r.json()['garment_ids'][0])


def observations(g,withdraw=False):
    return dict(revision=g['appearance_edit']['revision'],appearance_review=dict(withdraw=True) if withdraw else dict(construction_features=dict(collared_neckline=True,tailored_cut=False,structured_shape=None),condition_observation='clean_intact'))


def combined(g):
    value=body(g,{'garment_name':dict(kind='set',value='Reviewed top'),'style':dict(kind='set',value=['casual','sporty'])})
    value.update(appearance_update=observations(g),wedding_update=dict(revision=g['contextual_edit']['revision'],wedding_choice='deny'),colour_family_confirmation=dict(contract='owner-colour-family-1.0.0',expected_revision=g['colour_family_confirmation']['revision'],family='grey'))
    return value


def test_one_patch_saves_all_explicit_authorities_atomically(attribute_api):
    client,_=attribute_api;g=saved(client);r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=combined(g));assert r.status_code==200,r.text
    a=r.json();assert a['name']=='Reviewed top' and a['description']['source_qualified']['style']
    assert a['colour_family_confirmation']['family']=='grey' and a['primary_colour']==g['primary_colour']
    assert a['contextual_edit']['wedding_choice']=='deny'
    assert a['appearance_edit']['current'] and dict(a['appearance_edit']['features'])==dict(collared_neckline=True,tailored_cut=False,structured_shape=None)
    assert a['attributes']['appearance_evidence_v1']==a['additional_attributes']['appearance_evidence_v1']
    assert a['attributes']['contextual_suitability_v1']==a['additional_attributes']['contextual_suitability_v1']
    assert garment(client,g['id'])==a
    renamed=client.patch('/api/v1/wardrobe/garments/'+g['id'],json={'name':'Unrelated rename'});assert renamed.status_code==200
    assert renamed.json()['attributes']['appearance_evidence_v1']==a['attributes']['appearance_evidence_v1']
    assert renamed.json()['appearance_edit']['reviewed_at']==a['appearance_edit']['reviewed_at']


@pytest.mark.parametrize('stage',['appearance','wedding','colour'])
def test_conflict_rolls_back_every_other_pending_change(attribute_api,stage):
    client,_=attribute_api;g=saved(client);payload=combined(g)
    key={'appearance':'appearance_update','wedding':'wedding_update','colour':'colour_family_confirmation'}[stage]
    payload[key]['expected_revision' if stage=='colour' else 'revision']='0'*64
    r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=payload)
    assert r.status_code==409,r.text
    assert garment(client,g['id'])==g


def test_withdrawal_and_wedding_revocation_share_normal_save(attribute_api):
    client,_=attribute_api;g=saved(client);r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=combined(g));assert r.status_code==200
    a=r.json();r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=dict(name='Still reviewed',appearance_update=observations(a,True),wedding_update=dict(revision=a['contextual_edit']['revision'],wedding_choice='unknown')))
    assert r.status_code==200,r.text
    a=r.json();assert a['name']=='Still reviewed' and a['appearance_edit']['state']=='Missing'
    assert a['contextual_edit']['wedding_choice']=='unknown' and 'appearance_evidence_v1' not in a['attributes']
    assert a['colour_family_confirmation']['family']=='grey' and a['description']['source_qualified']['style']


def test_untouched_observations_not_confirmed_and_explicit_category_edit_binds_new_fact(attribute_api):
    client,_=attribute_api;g=saved(client)
    r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=dict(name='Name only'));assert r.status_code==200
    assert r.json()['appearance_edit']['state']=='Missing'
    g=r.json();payload=body(g,{'category':dict(kind='set',value='long_sleeve_top')});payload['appearance_update']=observations(g)
    r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=payload);assert r.status_code==200,r.text
    assert r.json()['appearance_edit']['category']=='long_sleeve_top' and r.json()['appearance_edit']['current']


@pytest.mark.parametrize('field',['appearance_update','wedding_update'])
def test_new_save_actions_reject_unknown_or_unqualified_fields(attribute_api,field):
    client,_=attribute_api;g=saved(client);payload=combined(g);payload[field]['owner_id']='invented'
    assert client.patch('/api/v1/wardrobe/garments/'+g['id'],json=payload).status_code==422
    assert garment(client,g['id'])==g


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_MODAL_BROWSER')!='true',reason='Explicit disposable Chrome workflow')
def test_edit_modal_actual_browser(mixed,monkeypatch):
    from tests.test_active_minilm_registered import run_registered_browser
    client,_,wearer,ids,_,_=mixed;module=install(monkeypatch)
    monkeypatch.setenv('SMART_WARDROBE_VERIFIED_SUBTYPE_PROFILE','verified_subtype_v1')
    monkeypatch.setenv('SMART_WARDROBE_WEARER_CATEGORY_PROFILE','gender_category_subtype_v2')
    from app.infrastructure.workflow_runtime import configure_local_workflow
    configure_local_workflow()
    out=Path(os.environ['SMART_WARDROBE_MODAL_EVIDENCE']);out.mkdir(parents=True,exist_ok=True)
    g=garment(client,ids['Blue T-shirt'])
    r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json={'wedding_update':dict(revision=g['contextual_edit']['revision'],wedding_choice='deny')});assert r.status_code==200,r.text
    g=r.json()
    r=client.patch('/api/v1/wardrobe/garments/'+g['id'],headers={'If-Match':g['tag_edit']['revision']},json={'attributes':{'custom_tags':['rec:v1:occasion:shopping:deny']}});assert r.status_code==200,r.text
    bottom=next(x['id'] for x in client.get('/api/v1/wardrobe/garments').json() if x['category']=='trousers')
    (out/'FIXTURE.json').write_text(json.dumps(dict(top=g['id'],bottom=bottom)))
    run_registered_browser(client,wearer,module,out,'attribute_cleanup_v1',browser_config='playwright.garment-modal.config.ts')


@pytest.mark.parametrize('namespace',['appearance_evidence_v1','contextual_suitability_v1'])
def test_atomic_save_does_not_repair_inconsistent_original_evidence(attribute_api,namespace):
    from app.application.ports.workflow_runtime import connection
    client,_=attribute_api;g=saved(client)
    r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=combined(g));assert r.status_code==200
    with connection() as c:
        row=c.execute('SELECT additional_attributes FROM garments WHERE id=?',(g['id'],)).fetchone()
        mirror=json.loads(row[0]);mirror.pop(namespace);c.execute('UPDATE garments SET additional_attributes=? WHERE id=?',(json.dumps(mirror),g['id']))
    before=garment(client,g['id']);payload=combined(before)
    r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=payload)
    assert r.status_code==422,r.text
    assert garment(client,g['id'])==before


def test_specific_garment_type_is_saved_in_the_same_transaction(category_api,monkeypatch):
    import uuid
    monkeypatch.setenv('SMART_WARDROBE_VERIFIED_SUBTYPE_PROFILE','verified_subtype_v1')
    monkeypatch.setenv('SMART_WARDROBE_WEARER_CATEGORY_PROFILE','gender_category_subtype_v2')
    from app.infrastructure.workflow_runtime import configure_local_workflow
    configure_local_workflow()
    client,_,female=category_api;client.headers['X-Wardrobe-Profile-Id']=female;g=saved(client);payload=combined(g)
    payload['subtype_update']=dict(action_id=str(uuid.uuid4()),expected_revision=g['verified_subtype']['revision'],state='Known',value='t_shirt',review_basis='owner_review',reason='Synthetic disposable type review')
    bad=deepcopy(payload);bad['wedding_update']['revision']='0'*64
    assert client.patch('/api/v1/wardrobe/garments/'+g['id'],json=bad).status_code==409
    assert garment(client,g['id'])==g
    r=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=payload)
    assert r.status_code==200,r.text
    assert garment(client,g['id'])['verified_subtype']['state']=='Known' and garment(client,g['id'])['verified_subtype']['value']=='t_shirt'
    assert r.json()['appearance_edit']['current'] and r.json()['colour_family_confirmation']['family']=='grey'
