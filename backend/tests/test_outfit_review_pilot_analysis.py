"""Mocked observation outputs only. No GPU, model loading or live data."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
from threading import Event

import pytest

from app.development.outfit_review_pilot import analysis
from app.application.outfit_review import output_handling
from app.application.outfit_review.service import ReviewError
from app.infrastructure import security
from tests.test_outfit_review_local_pilot import env, upload, body, evaluate, png
from tests.test_outfit_review_observation import observation, prediction, item, fact


def mock_prediction():
    return prediction(version='outfit-review-observation-1.1.0', feet_observation='feet_out_of_frame',
        items=[item('source-jersey', category='jersey', role='upper', pattern=fact('graphic'),
            style=fact(), colours=dict(state='observed', values=['red','black']), region={'xyxy':[100,100,800,450]})])


@pytest.fixture
def candidate(env, monkeypatch):
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_ENABLED','true')
    state={'calls':0,'value':mock_prediction(),'error':None}
    class CPUObserver:
        last_metrics={'stage':'completed','fixture_only':True}
        def __call__(self,image,payload):
            state['calls']+=1
            if state['error']:raise state['error']
            return output_handling.observe(image, observation().run, json.dumps(state['value']))
    monkeypatch.setattr(analysis,'observer',CPUObserver)
    return state


def approval(request='a'*32,**changes):
    return dict(mode='quick',request_id=request,gpu_available=True,games_closed=True,real_photo_confirmed=True,**changes)


def scan(client,id,data=None):
    return client.post(f'/api/v1/outfit-review-pilot/photos/{id}/analyze',json=data or approval())


def checked(result):
    data=body()
    data.update(requirements='',occasion='Playing volleyball',palette_goal='not_requested',style_goal='not_requested',
        garments=[{k:g[k] for k in ('id','category','role','colours','pattern','style')} for g in result['proposals']['garments']],layers=[],
        analysis_source=dict(request_id=result['binding']['request_id'],observation_sha256=result['observation_sha256'],reviewed=True))
    data['occasion_review']=dict(goal_text=data['goal'],occasion_text=data['occasion'],requirements_text='',
        intended_style='sporty',requirements_state='none_known',dress_code=None,confirmed=True)
    return data


def test_scan_preserves_jersey_raw_normalization_unknown_style_and_no_invented_footwear(env,candidate):
    client,store,_=env;id=upload(client)
    response=scan(client,id);assert response.status_code==200,response.text
    result=response.json();assert result['state']=='completed'
    assert result['proposals']['confirmed'] is False and result['proposals']['usable']
    jersey,=result['proposals']['garments']
    assert jersey['category']=='jersey' and jersey['source_item_id']=='source-jersey'
    assert jersey['colours']['values']==['red','black'] and jersey['style']==fact()
    assert result['proposals']['layers']==[]
    assert json.loads(result['observation']['raw_response'])==candidate['value']
    assert result['observation']['normalization']['basis']=='identical_labels_only_not_visual_verification'
    assert result['observation']['image']['original_sha256']==store.photo('UNIT_ACCOUNT',id)['original_sha256']
    assert not store.path('UNIT_ACCOUNT','requests').exists()
    assert scan(client,id).json()==result and candidate['calls']==1
    assert scan(client,id,approval('b'*32)).status_code==409 and candidate['calls']==1


@pytest.mark.parametrize('flag',['gpu_available','games_closed','real_photo_confirmed'])
def test_each_fresh_permission_required_before_any_worker_or_receipt(env,candidate,flag):
    client,store,_=env;id=upload(client);data=approval();data[flag]=False
    assert scan(client,id,data).status_code==422
    assert candidate['calls']==0 and not analysis.paths(store,'UNIT_ACCOUNT',id).exists()


def test_disabled_or_formal_request_never_loads_observer(env,candidate,monkeypatch):
    client,_,_=env;id=upload(client)
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_ENABLED','false')
    assert scan(client,id).status_code==503
    assert client.get('/api/v1/outfit-review-pilot/capabilities').json()['analysis_enabled'] is False
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_ENABLED','true')
    data=approval();data['mode']='formal'
    assert scan(client,id,data).status_code==422 and candidate['calls']==0


def test_actual_corrections_missing_shorts_unknowns_and_removal_reach_existing_occasion_engine(env,candidate):
    client,store,_=env;id=upload(client)
    # Clearly labelled model-output double, not a new wearer/accuracy claim.
    candidate['value']['items'].append(item('wrong-footwear',category='footwear',role='footwear',colours=fact('blue'),style=fact('casual'),region={'xyxy':[100,700,800,950]}))
    candidate['value'].update(footwear_visibility='visible',feet_observation='shoes_visible')
    result=scan(client,id).json();data=checked(result)
    data['garments']=data['garments'][:1]  # Explicitly remove false shoes.
    data['garments'][0]['style']=fact('sporty')
    data['garments'].append(dict(id='manual-shorts',category='shorts',role='lower',colours=fact('black'),pattern=fact('plain'),style=fact('sporty')))
    data['garments'][0]['colours']=dict(state='observed',values=['black','red'])
    unconfirmed=deepcopy(data);unconfirmed['manual_confirmed']=False
    assert evaluate(client,id,unconfirmed).status_code==422
    response=evaluate(client,id,data);assert response.status_code==200,response.text
    new=response.json();proof=new['analysis_provenance']
    assert proof['removed_proposal_ids']==['ai2'] and proof['added_manual_ids']==['manual-shorts']
    assert proof['field_provenance']['ai1.style']=='authenticated_user_declaration_not_model_verified'
    assert proof['field_provenance']['ai1.pattern']=='ai_prediction_explicitly_user_reviewed_not_model_verified'
    assert proof['observation_sha256']==result['observation_sha256']
    assert new['occasion_feedback']['assessment']['styling_assessment']=='plausible_declared_context_style'
    assert [g['category'] for g in new['occasion_feedback']['assessment']['inventory']]==['jersey','shorts']
    assert new['occasion_feedback']['assessment']['typed_occasion']['dress_code'] is None
    assert evaluate(client,id,data).json()==new and candidate['calls']==1
    assert len(list(store.path('UNIT_ACCOUNT','requests',id).iterdir()))==1
    # Uncertain alternatives must not become confirmed even after review.
    data['garments'][0]['colours']=dict(state='uncertain',values=['red','orange'])
    second=evaluate(client,id,data);assert second.status_code==200,second.text
    assert 'item1.colours' not in second.json()['candidate']['confirmed_facts']
    assert second.json()['analysis_provenance']['field_provenance']['ai1.colours']=='uncertain_or_unknown_not_authoritative'


def test_wrong_colours_categories_and_unknown_style_are_explicit_manual_declarations(env,candidate):
    client,_,_=env;id=upload(client);candidate['value']['items'][0].update(category='t_shirt',colours=fact('blue'))
    result=scan(client,id).json();data=checked(result)
    data['garments'][0].update(category='jersey',colours=dict(state='observed',values=['black','red']))
    response=evaluate(client,id,data);assert response.status_code==200,response.text
    proof=response.json()['analysis_provenance']
    assert set(proof['corrected_fields']['ai1'])=={'category','colours'}
    assert proof['field_provenance']['ai1.style']=='uncertain_or_unknown_not_authoritative'
    assert response.json()['occasion_feedback']['assessment']['appearance_comparison']['truth'] is None


def test_multiple_garments_and_layers_need_explicit_confirmation(env,candidate):
    client,_,_=env;id=upload(client)
    candidate['value']['items'].append(item('jacket',category='jacket',role='outerwear',region={'xyxy':[80,90,850,500]},style=fact('classic')))
    candidate['value']['layering']=[dict(over='jacket',under='source-jersey',state='observed')]
    result=scan(client,id).json()
    assert result['proposals']['layers']==[dict(over='ai2',under='ai1',wearer_confirmed=False,ai_state='observed')]
    data=checked(result);data['layers']=[{k:l[k] for k in ('over','under','wearer_confirmed')} for l in result['proposals']['layers']]
    assert evaluate(client,id,data).status_code==422
    data['layers'][0]['wearer_confirmed']=True
    response=evaluate(client,id,data);assert response.status_code==200,response.text
    assert response.json()['candidate']['wearer_declared_layers'][0]['over']=='ai2'


@pytest.mark.parametrize('change',['multiple_people','identity','off_frame_footwear','wrong_role'])
def test_ambiguous_sources_are_retained_without_clean_automatic_inventory(env,candidate,change):
    client,_,_=env;id=upload(client);p=candidate['value']
    if change=='multiple_people':p['scene']='multiple_people';p['people'].append(dict(id='p2',region={'xyxy':[0,0,1000,1000]}))
    if change=='identity':
        p['items'].append(item('duplicate-physical',category='jersey',role='upper',style=fact()))
        p['identity_questions']=[dict(items=['source-jersey','duplicate-physical'],relation='possibly_same_garment')]
    if change=='off_frame_footwear':p['items'].append(item('shoe',category='footwear',role='footwear',style=fact()))
    if change=='wrong_role':p['items'][0]['role']='lower'
    result=scan(client,id).json();assert result['state']=='completed' and result['proposals']['usable'] is False
    assert result['observation']['prediction']['items']==json.loads(result['observation']['raw_response'])['items']
    data=body();data['analysis_source']=dict(request_id=result['binding']['request_id'],observation_sha256=result['observation_sha256'],reviewed=True)
    response=evaluate(client,id,data);assert response.status_code==200,response.text
    assert response.json()['analysis_provenance']['ai_scene_adopted'] is False


@pytest.mark.parametrize('failure',['resource','schema','generic'])
def test_failed_analysis_retains_raw_when_available_and_manual_fallback_without_retry(env,candidate,failure):
    client,_,_=env;id=upload(client)
    exc=ReviewError('ResourceSafetyStop','Preload available RAM below8GiB; model not started',503) if failure=='resource' else ReviewError('InvalidObservation','Invalid structured output',422) if failure=='schema' else RuntimeError('CPU test exception')
    exc.raw_response='Retained rejected CPU fixture response'
    candidate['error']=exc
    result=scan(client,id).json()
    assert result['state']=='failed' and result['raw_response']==exc.raw_response and 'proposals' not in result
    assert scan(client,id).json()==result and candidate['calls']==1
    assert evaluate(client,id,body()).status_code==200
    assert not analysis.LOCK.locked()


def test_foreign_user_and_replacement_photo_cannot_reuse_predictions(env,candidate):
    client,_,_=env;id=upload(client);result=scan(client,id).json()
    other=upload(client,'red')
    assert evaluate(client,other,checked(result)).status_code==404
    foreign={'Authorization':'Bearer '+security.issue_access_token('OTHER_UNIT')}
    assert client.get(f'/api/v1/outfit-review-pilot/photos/{id}/analysis/'+result['binding']['request_id'],headers=foreign).status_code==404
    assert client.post(f'/api/v1/outfit-review-pilot/photos/{id}/analyze',json=approval(),headers=foreign).status_code==404
    assert candidate['calls']==1


def test_scan_source_and_confirmation_tampering_refuse_without_saving_result(env,candidate):
    client,store,_=env;id=upload(client);result=scan(client,id).json();data=checked(result)
    for change in ('digest','review','missing','role'):
        altered=deepcopy(data)
        if change=='digest':altered['analysis_source']['observation_sha256']='f'*64
        if change=='review':altered['analysis_source']['reviewed']=False
        if change=='missing':del altered['analysis_source']
        if change=='role':altered['garments'][0]['role']='lower'
        assert evaluate(client,id,altered).status_code in (409,422)
    source=analysis.paths(store,'UNIT_ACCOUNT',id)/'result.json'
    record=store.json(source);record['data']['proposals']['garments'][0]['colours']=fact('blue')
    source.write_text(json.dumps(record))
    assert evaluate(client,id,data).status_code==409
    assert not store.path('UNIT_ACCOUNT','requests',id).exists()


def test_observation_and_current_image_must_match_and_owned_locks_release(env,candidate,monkeypatch):
    client,store,_=env;id=upload(client)
    class WrongImage:
        def __call__(self,image,png):
            return output_handling.observe(image.model_copy(update={'original_sha256':'f'*64}),observation().run,json.dumps(mock_prediction()))
    monkeypatch.setattr(analysis,'observer',WrongImage)
    result=scan(client,id).json()
    assert result['state']=='failed' and result['raw_response'] and not analysis.LOCK.locked()


def test_concurrent_duplicate_is_status_replay_and_new_worker_refuses(env,candidate,monkeypatch):
    client,store,_=env;id=upload(client);other=upload(client,'red');entered,release=Event(),Event()
    class Slow:
        def __call__(self,image,payload):
            candidate['calls']+=1;entered.set();assert release.wait(5)
            return output_handling.observe(image,observation().run,json.dumps(mock_prediction()))
    monkeypatch.setattr(analysis,'observer',Slow)
    with ThreadPoolExecutor(max_workers=1) as executor:
        job=executor.submit(analysis.analyze,store,'UNIT_ACCOUNT',id,approval())
        try:
            assert entered.wait(3)
            assert analysis.analyze(store,'UNIT_ACCOUNT',id,approval())['state']=='analyzing'
            with pytest.raises(analysis.PilotFailure,match='pending'):analysis.analyze(store,'UNIT_ACCOUNT',other,approval())
            assert evaluate(client,id,body()).status_code==409
        finally:release.set()
        assert job.result()['state']=='completed'
    assert candidate['calls']==1 and not analysis.LOCK.locked()


def test_formal_exposure_and_known_synthetic_sources_stay_separate(env,candidate,monkeypatch):
    client,store,_=env;id=upload(client)
    result=scan(client,id).json()
    assert evaluate(client,id,body('formal')).status_code in (409,422)
    fresh=upload(client,'red');formal=evaluate(client,fresh,body('formal'));assert formal.status_code==200,formal.text
    assert scan(client,fresh).status_code==409
    from app.development.outfit_review_pilot import occasion_view
    from app.application.outfit_review.images import prepare_image
    identity,_=prepare_image(png('green'))
    monkeypatch.setattr(occasion_view,'DEMO_PIXELS_SHA',identity.oriented_pixels_sha256)
    assert client.post('/api/v1/outfit-review-pilot/photos',files={'file':('synthetic.png',png('green'),'image/png')},data={'permission':'true'}).status_code==422
    assert candidate['calls']==1


def test_duplicate_label_normalization_keeps_original_and_is_not_confirmation(env,candidate):
    client,_,_=env;id=upload(client)
    candidate['value']['items'][0]['pattern']=dict(state='observed',values=['checked','checked','checked'])
    result=scan(client,id).json()
    assert result['proposals']['garments'][0]['pattern']['values']==['checked']
    assert json.loads(result['observation']['raw_response'])['items'][0]['pattern']['values']==['checked','checked','checked']
    assert len(result['observation']['normalization']['changes'])==1 and not result['proposals']['confirmed']


def test_source_changes_during_inference_refuse_and_preserve_rejected_output(env,candidate,monkeypatch):
    client,store,_=env;id=upload(client)
    class Changed:
        def __call__(self,image,payload):
            result=output_handling.observe(image,observation().run,json.dumps(mock_prediction()))
            store.path('UNIT_ACCOUNT','photos',id,'image.png').write_bytes(png('red'))
            return result
    monkeypatch.setattr(analysis,'observer',Changed)
    assert scan(client,id).status_code==409
    assert (analysis.paths(store,'UNIT_ACCOUNT',id)/'rejected-result.json').is_file()
    assert not (analysis.paths(store,'UNIT_ACCOUNT',id)/'result.json').exists() and not analysis.LOCK.locked()


def category_choice_prediction():
    # Synthetic control of the retained response's structural issue. No private
    # image, real source identities or owner facts are committed to the repo.
    value=mock_prediction()
    value['items'][0]['category_alternatives']=['t_shirt']
    value['items'][0]['colours']=fact();value['items'][0]['pattern']=fact()
    value['items'].append(item('source-lower',category='shorts',role='lower',
        category_alternatives=['skirt'],colours=fact(),pattern=fact(),style=fact(),region={'xyxy':[100,460,800,650]}))
    value['items'].append(item('source-socks',category='socks',role='hosiery',unit='pair',
        colours=fact(),pattern=fact(),style=fact(),region={'xyxy':[100,700,800,950]}))
    value['feet_observation']='socks_only_visible'
    return value


def test_type_ambiguity_can_prefill_without_rewriting_the_strict_legacy_receipt(env,candidate):
    client,store,_=env;id=upload(client);candidate['value']=category_choice_prediction()
    result=scan(client,id).json();view=result['proposal_view']
    assert result['proposals']['usable'] is False  # Original E16A meaning preserved.
    assert view['usable'] and view['version']==analysis.PARTIAL_VERSION
    assert [g['category'] for g in view['garments']]==['jersey','shorts','socks']
    assert [g['category_review_required'] for g in view['garments']]==[True,True,False]
    assert view['garments'][0]['category_candidates']==['jersey','t_shirt']
    assert view['garments'][1]['category_candidates']==['shorts','skirt']
    assert all(g[field]==fact() for g in view['garments'] for field in ('colours','pattern','style'))
    path=analysis.paths(store,'UNIT_ACCOUNT',id)/'result.json'
    frozen=path.read_bytes()
    assert 'proposal_view' not in store.json(path)['data']
    assert client.get(f'/api/v1/outfit-review-pilot/photos/{id}/analysis/'+result['binding']['request_id']).json()==result
    assert path.read_bytes()==frozen and candidate['calls']==1


def partial_checked(result):
    data=checked(result)
    data['analysis_source'].update(projection_version=analysis.PARTIAL_VERSION,
        category_reviews=[dict(id=g['id'],category=g['category']) for g in result['proposal_view']['garments'] if g['category_review_required']])
    return data


@pytest.mark.parametrize('change',['missing','duplicate','stale','extra','wrong_version'])
def test_category_alternatives_need_explicit_current_source_bound_review(env,candidate,change):
    client,store,_=env;id=upload(client);candidate['value']=category_choice_prediction()
    data=partial_checked(scan(client,id).json())
    if change=='missing':data['analysis_source']['category_reviews']=[]
    if change=='duplicate':data['analysis_source']['category_reviews'].append(data['analysis_source']['category_reviews'][0])
    if change=='stale':data['garments'][1]['category']='skirt'
    if change=='extra':data['analysis_source']['category_reviews'].append(dict(id='invented',category='shirt'))
    if change=='wrong_version':data['analysis_source']['projection_version']='unapproved'
    assert evaluate(client,id,data).status_code in (409,422)
    assert not store.path('UNIT_ACCOUNT','requests',id).exists()


def test_type_review_unknown_and_removal_never_create_colour_style_or_footwear_facts(env,candidate):
    client,_,_=env;id=upload(client);candidate['value']=category_choice_prediction()
    result=scan(client,id).json();data=partial_checked(result)
    data['garments'][1]['category']='skirt'
    data['analysis_source']['category_reviews'][1]['category']='skirt'
    first=evaluate(client,id,data);assert first.status_code==200,first.text
    proof=first.json()['analysis_provenance']
    assert proof['category_resolutions'][1]['selected_category']=='skirt'
    assert proof['field_provenance']['ai1.category']=='authenticated_user_category_resolution_not_model_verified'
    assert all(not key.endswith(('.colours','.pattern','.style')) for key in first.json()['candidate']['confirmed_facts'])
    assert first.json()['occasion_feedback']['assessment']['appearance_comparison']['truth'] is None
    # Reject an unwanted garment and retain type Unknown for another.
    data['garments']=data['garments'][:2]
    data['garments'][1]['category']='unknown'
    data['analysis_source']['category_reviews'][1]['category']='unknown'
    second=evaluate(client,id,data);assert second.status_code==200,second.text
    assert second.json()['analysis_provenance']['removed_proposal_ids']==['ai3']
    assert 'item2.category' not in second.json()['candidate']['confirmed_facts']
    assert all(g['category']!='footwear' for g in second.json()['occasion_feedback']['assessment']['inventory'])


@pytest.mark.parametrize('change',['multiple_people','wrong_person','outside','same_region','identity_question','unresolved_unit','cross_role','malformed_alternatives'])
def test_partial_prefill_never_weakens_person_or_physical_identity_refusals(env,candidate,change):
    client,_,_=env;id=upload(client);p=category_choice_prediction();candidate['value']=p
    if change=='multiple_people':p['scene']='multiple_people';p['people'].append(dict(id='p2',region={'xyxy':[0,0,1000,1000]}))
    if change=='wrong_person':p['items'][1]['person_id']='p2'
    if change=='outside':p['people'][0]['region']['xyxy']=[200,200,700,900]
    if change=='same_region':p['items'][1]['region']=deepcopy(p['items'][0]['region'])
    if change=='identity_question':p['identity_questions']=[dict(items=['source-jersey','source-lower'],relation='possibly_same_garment')]
    if change=='unresolved_unit':p['items'][0]['unit']='unresolved'
    if change=='cross_role':p['items'][0]['category_alternatives']=['dress']
    if change=='malformed_alternatives':p['items'][0]['category_alternatives']=['unknown']
    result=scan(client,id).json()
    assert result['state']=='completed' and not result['proposal_view']['usable']
    assert result['proposal_view']['blocking_issues']


@pytest.mark.skipif(not os.getenv('SMART_WARDROBE_E16B_PRIVATE_FIXTURE'),reason='Protected real output is intentionally outside Git')
def test_retained_real_response_offline_without_loading_a_model(env):
    path=Path(os.environ['SMART_WARDROBE_E16B_PRIVATE_FIXTURE'])
    before=path.read_bytes();record=json.loads(before)
    assert record['sha256']==analysis.engine().digest(record['data'])
    source=record['data'];obs=analysis.parse_observation(json.dumps(source['observation']))
    assert analysis.digest(obs)==source['observation_sha256']
    assert analysis.proposals(obs)==source['proposals'] and source['proposals']['usable'] is False
    view=analysis.partial_proposals(obs)
    assert view['usable'] and [g['category'] for g in view['garments']]==['jersey','shorts','socks']
    assert view['issues']==source['proposals']['issues']
    assert all(g[field]==fact() for g in view['garments'] for field in ('colours','pattern','style'))
    assert obs.normalization.changes==() and not obs.prediction.identity_questions
    assert all('style' not in item for item in json.loads(obs.raw_response)['items'])
    assert path.read_bytes()==before
