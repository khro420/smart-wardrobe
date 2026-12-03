"""Disposable authenticated garment changes and retained language; no models."""
from copy import deepcopy
from pathlib import Path
import json,os
import pytest
from tests.test_occasion_garment_preferences import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post,configure_review)
from tests.test_occasion_garment_preferences import install as parent_install,sports_trousers
from tests.test_attribute_persistence import qualify
from tests.test_owner_style_confirmation import garment,prepare
from tests.test_description_persistence import body
from app.application.recommendation import registered_recommendations as dispatch
from app.application.wardrobe import owner_colour_family as family
from app.development.mixed_wardrobe import core


def install(monkeypatch):
    parent_install(monkeypatch);monkeypatch.setenv(dispatch.SEMANTIC_ENV,'attribute_cleanup_v1')
    module=dispatch.active();monkeypatch.setattr(module,'_guarded_cpu',lambda f,*a:f(*a));return module


def confirm(client,gid,value,revision=None):
    g=garment(client,gid)
    return client.patch('/api/v1/wardrobe/garments/'+gid,json=dict(colour_family_confirmation=dict(contract=family.CONTRACT,expected_revision=revision or g['colour_family_confirmation']['revision'],family=value)))


def captured(module,legacy,wearer):
    store=module.RegisteredStore()
    with store.connection() as c:catalog=store.capture(c,legacy.catalog['owner_id'],wearer)
    return catalog,{r.snapshot.garment_id:r for r in core.rows_from_catalog(catalog,catalog['fixture']['profiles'][wearer]['gender'])}


def test_explicit_family_changes_only_named_evidence_and_filter(mixed,monkeypatch):
    client,legacy,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_trousers(client,ids)
    gid=ids['Control sporty trousers'];qualify(client,gid,primary_colour='#343635',colour_palette=[dict(hex='#343635',coverage='1')])
    before=garment(client,gid);assert before['colour_family_confirmation']['state']=='Absent'
    r=confirm(client,gid,'black');assert r.status_code==200,r.text
    after=r.json();assert after['primary_colour']==before['primary_colour']
    assert after['attributes']['color_palette']==before['attributes']['color_palette']
    assert after['attributes'][family.KEY]==after['additional_attributes'][family.KEY]
    assert after['colour_family_confirmation']['state']=='Known'
    catalog,rows=captured(module,legacy,wearer);row=rows[gid]
    value=core.fact(row,'primary_colour','test','in');assert value.state=='Known' and value.values==('black',) and value.source=='owner_confirmed_colour_family'
    exact=core.fact(row,'primary_colour','test','exact_hex');assert exact.values==('#343635',)
    assert gid in {g['id'] for g in client.get('/api/v1/wardrobe/garments?colour=black').json()}
    assert gid not in {g['id'] for g in client.get('/api/v1/wardrobe/garments?colour=grey').json()}
    ranked=[];previous=module.assessment.AssessmentRanking
    class Capture(previous):
        def choose(self,*a):
            result=super().choose(*a);ranked.extend(self.scores);return result
    monkeypatch.setattr(module.assessment,'AssessmentRanking',Capture)
    r=post(client,wearer,'I need black trousers.');assert r.status_code==201,r.text
    assert any(('lower',gid) in key for key in ranked)  # Eligible; another black pair may rank higher.
    assert r.json()['score_metadata']['weights']==[dict(numerator=3,denominator=5),dict(numerator=1,denominator=5),dict(numerator=1,denominator=5)]


def test_unknown_and_stale_family_do_not_fall_back_to_positive_guess(mixed,monkeypatch):
    client,legacy,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_trousers(client,ids);gid=ids['Control sporty trousers']
    qualify(client,gid,primary_colour='#010101',colour_palette=[dict(hex='#010101',coverage='1')])
    assert confirm(client,gid,None).status_code==200
    _,rows=captured(module,legacy,wearer);assert core.fact(rows[gid],'primary_colour','test').state=='Unknown'
    assert confirm(client,gid,'black').status_code==200
    qualify(client,gid,primary_colour='#888888')
    assert garment(client,gid)['colour_family_confirmation']['state']=='Stale'
    _,rows=captured(module,legacy,wearer);assert core.fact(rows[gid],'primary_colour','test').state=='Stale'
    assert confirm(client,gid,'grey').status_code==200
    assert client.patch('/api/v1/wardrobe/garments/'+gid,json={'name':'Renamed'}).status_code==200
    assert garment(client,gid)['colour_family_confirmation']['family']=='grey'


@pytest.mark.parametrize('mutation',['stale_revision','unsupported','extra','forged_attributes'])
def test_family_contract_is_strict_atomic_and_owner_bound(mixed,monkeypatch,mutation):
    client,_,_,ids,_,_=mixed;install(monkeypatch);gid=next(iter(ids.values()));g=garment(client,gid)
    action=dict(contract=family.CONTRACT,expected_revision=g['colour_family_confirmation']['revision'],family='black');payload=dict(colour_family_confirmation=action)
    if mutation=='stale_revision':action['expected_revision']='0'*64
    if mutation=='unsupported':action['family']='invisible'
    if mutation=='extra':action['owner_id']='foreign'
    if mutation=='forged_attributes':payload=dict(attributes={family.KEY:action})
    r=client.patch('/api/v1/wardrobe/garments/'+gid,json=payload);assert r.status_code==(409 if mutation=='stale_revision' else 422)
    assert garment(client,gid)==g


def test_candidate_review_transfers_family_without_changing_extraction(attribute_api):
    client,_=attribute_api
    job,item,update=prepare(client,None,category='short_sleeve_top',intent=False)
    update['primary_colour']='#373938';update['colour_family_confirmation']=dict(contract=family.CONTRACT,expected_revision=item['colour_family_confirmation']['revision'],family='black')
    r=client.post('/api/v1/processing/jobs/'+job['id']+'/review',json={'items':[update]});assert r.status_code==200,r.text
    after=r.json()['items'][0];assert after['attributes']['primary_colour']=='#373938'
    assert after['colour_family_confirmation']['state']=='Known'
    r=client.post('/api/v1/processing/jobs/'+job['id']+'/confirm',json={'item_ids':[item['id']],'save_mode':'garments'});assert r.status_code==201,r.text
    g=garment(client,r.json()['garment_ids'][0]);assert g['colour_family_confirmation']['family']=='black'
    assert g['attributes'][family.KEY]['processing_item_id']==item['id']
    assert not g['description']['source_qualified']['style']


@pytest.mark.parametrize('styles',[['sporty'],['casual','sporty']])
def test_normal_save_qualifies_explicit_single_or_multiple_styles_without_second_review(mixed,monkeypatch,styles):
    client,legacy,wearer,ids,_,_=mixed;module=install(monkeypatch);gid=ids['Blue T-shirt']
    g=garment(client,gid);r=client.patch('/api/v1/wardrobe/garments/'+gid,json=body(g,{'style':dict(kind='set',value=styles)}));assert r.status_code==200,r.text
    g=r.json();assert g['description']['source_qualified']['style']
    _,rows=captured(module,legacy,wearer);f=core.fact(rows[gid],'style','test','contains_any');assert f.state=='Known' and set(f.values)==set(styles)
    assert not g['style_confirmation']['source']  # No second single-label authority was fabricated.


def test_unchanged_model_suggestions_are_not_confirmed_by_accepting_or_renaming(attribute_api):
    client,_=attribute_api;job,item,update=prepare(client,None,intent=False)
    update['attributes'].pop('style',None)
    r=client.post('/api/v1/processing/jobs/'+job['id']+'/review',json={'items':[update]});assert r.status_code==200,r.text
    r=client.post('/api/v1/processing/jobs/'+job['id']+'/confirm',json={'item_ids':[item['id']],'save_mode':'garments'});assert r.status_code==201
    gid=r.json()['garment_ids'][0];g=garment(client,gid)
    r=client.patch('/api/v1/wardrobe/garments/'+gid,json={'name':'A new name'});assert r.status_code==200
    assert not r.json()['description']['source_qualified']['style']
    assert r.json()['colour_family_confirmation']['state']=='Absent'


def test_previous_resources_are_accepted_exactly_not_rewritten():
    from app.application.recommendation.registered_archive_resources import accepts_resources
    data=json.loads(Path(__file__).parents[1].joinpath('app/application/recommendation/config/registered_pre_attribute_resources.v1.json').read_text())
    for version,value in data['resources'].items():
        assert accepts_resources(value,{},version)
        changed=deepcopy(value);changed['grammar_sha256']='0'*64
        assert not accepts_resources(changed,{},version)


def test_existing_requests_scores_saved_outfits_and_completed_history_remain_compatible(mixed,monkeypatch):
    from app.application.recommendation import registered_recommendations_v10 as previous
    client,legacy,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_trousers(client,ids)
    store=module.RegisteredStore();owner=legacy.catalog['owner_id']
    with store.connection() as c:
        catalog=store.capture(c,owner,wearer);personal=store.capture_personal(c,owner,wearer,module.VERSION)
    for raw in ["I'm going to play volleyball.","I'm attending a wedding.",'I have a presentation tomorrow.',"I'm attending a job interview."]:
        decisions=[]
        for m in (previous,module):
            cat=deepcopy(catalog);cat['resources']=m.resources()
            d=m.RegisteredStore.select_version(m.VERSION,cat,raw,wearer,_semantic_proposal=m.language.propose(raw),_personalization=personal)
            assert d['status']=='Selected',d
            decisions.append(d)
        assert decisions[0]['selected']==decisions[1]['selected']
        r=post(client,wearer,raw);assert r.status_code==201,r.text
        # Opening the saved record uses its reader, not a new model operation.
        history=client.get('/api/v1/chats/'+r.json()['chat_id'],headers={'X-Wardrobe-Profile-Id':wearer})
        assert history.status_code==200,history.text


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_ATTRIBUTE_BROWSER')!='true',reason='Explicit disposable actual-browser workflow')
def test_attribute_cleanup_actual_browser(mixed,monkeypatch,tmp_path):
    from tests.test_active_minilm_registered import run_registered_browser
    from tests.test_garment_workflow import Detector,GeneratedVtoffStub,jpeg
    from app.application.garment_processing import garment_processing_orchestrator as processing
    client,_,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_trousers(client,ids)
    # The entire Add Garment path uses authored detector/representation results.
    # Neither Student 1 models nor their device configuration are executed.
    monkeypatch.setattr(processing,'get_garment_adapter',lambda:Detector())
    monkeypatch.setattr(processing,'get_standardisation_adapter',lambda:GeneratedVtoffStub())
    out=Path(os.environ['SMART_WARDROBE_ATTRIBUTE_BROWSER_EVIDENCE']);out.mkdir(parents=True,exist_ok=True)
    (out/'CONTROL.jpg').write_bytes(jpeg())
    (out/'FIXTURE.json').write_text(json.dumps(dict(garment_id=ids['Control sporty trousers'])))
    run_registered_browser(client,wearer,module,out,'attribute_cleanup_v1',browser_config='playwright.attribute-cleanup.config.ts')
    (out/'METHOD.json').write_text(json.dumps(dict(browser='Actual Chrome/Next and authenticated disposable API',nlp='Retained genuine evidence only',recognition='Authored detector and reconstruction doubles',live_data_changed=False)))


@pytest.mark.parametrize('change',['owner','garment','processing','mirror','media','category','palette','exact_colour'])
def test_family_authority_cannot_cross_identity_or_source_bindings(change):
    attrs={'color_palette':[{'hex':'#373938','coverage':'1'}]}
    row=dict(id='garment-a',user_id='owner-a',processing_item_id='item-a',category='trousers',preferred_media_id='media-a',primary_colour='#373938')
    attrs[family.KEY]=dict(contract=family.CONTRACT,owner_id='owner-a',garment_id='garment-a',processing_item_id='item-a',
        binding=family.binding(row['category'],row['preferred_media_id'],row['primary_colour'],attrs),family='black',
        confirmed_at='2026-12-03T00:00:00+00:00',event='garment_edit')
    row.update(attributes_json=json.dumps(attrs),additional_attributes=json.dumps(attrs))
    assert family.read(row,'owner-a')['state']=='Known'
    owner='foreign' if change=='owner' else 'owner-a'
    if change=='garment':row['id']='garment-b'
    if change=='processing':row['processing_item_id']='item-b'
    if change=='mirror':row['additional_attributes']='{}'
    if change=='media':row['preferred_media_id']='media-b'
    if change=='category':row['category']='shorts'
    if change=='exact_colour':row['primary_colour']='#ffffff'
    if change=='palette':
        attrs['color_palette'][0]['coverage']='0.5';row.update(attributes_json=json.dumps(attrs),additional_attributes=json.dumps(attrs))
    result=family.read(row,owner)
    assert result['state']==('Malformed' if change in ('owner','garment','processing','mirror') else 'Stale')
    assert result['family'] is None
