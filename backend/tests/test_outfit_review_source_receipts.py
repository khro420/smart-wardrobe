"""E18.1 receipt round-trip and source boundaries; CPU doubles only."""
from copy import deepcopy
import json

import pytest

from app.development.outfit_review_pilot import analysis,student1_analysis as flow
from app.development.outfit_review_pilot.student1_worker import WEIGHTS_SHA
from app.application.outfit_review.active_store import VERSION
from tests.test_outfit_review_active_student1 import active,extract,BASE,env,source,no_execution,body
from tests.test_outfit_review_student1_integration import permission


def test_receipt_hashes_exact_json_value_not_numeric_pid_key_order():
    data=dict(error='Worker conflict',diagnostics=dict(external_gpu_contexts={90:1.0,100:2.0}),note='Original source')
    record=analysis.packed(data)
    wire=json.loads(json.dumps(record,ensure_ascii=False))
    assert wire['sha256']==analysis.engine().digest(wire['data'])
    assert wire['data']['diagnostics']['external_gpu_contexts']=={'90':1.0,'100':2.0}
    data['error']='Later mutation'
    assert record['data']['error']=='Worker conflict'


def test_failed_worker_diagnostics_are_recoverable_without_retry(active):
    client,store,_,photo,_,state=active
    error=RuntimeError('Another extraction/evaluation worker is running')
    error.extraction_diagnostics=dict(stage='owned_student1_extraction',external_gpu_contexts={90:1.0,100:2.0})
    state['error']=error
    response=client.post(f'{BASE}/photos/{photo}/extract',json=permission())
    assert response.status_code==200,response.text
    assert response.json()['state']=='failed' and response.json()['error']['reason']==str(error)
    saved=flow.folder(store,'UNIT_ACCOUNT',photo)/'result.json';before=saved.read_bytes()
    assert analysis.read(store,saved)['diagnostics']['external_gpu_contexts']=={'90':1.0,'100':2.0}
    for suffix in ('extraction','extraction/'+permission()['request_id']):
        recovered=client.get(f'{BASE}/photos/{photo}/{suffix}')
        assert recovered.status_code==200 and recovered.json()['error']==response.json()['error']
    assert client.post(f'{BASE}/photos/{photo}/extract',json=permission()).status_code==200
    other=permission();other['request_id']='f'*32
    assert client.post(f'{BASE}/photos/{photo}/extract',json=other).status_code==409
    assert saved.read_bytes()==before and state['calls']==1


def test_new_upload_student1_identity_proposals_and_status_stay_consistent(active):
    client,store,_,photo,_,state=active
    meta=store.photo('UNIT_ACCOUNT',photo)
    session=store.json(store.path('UNIT_ACCOUNT','photos',photo,'session.json'))
    assert session['version']==VERSION and session['original_png_sha256']==meta['stored_png_sha256']
    assert client.get(BASE+'/capabilities').json()['automatic_recognition']=='student1_only'
    result=extract(active);binding=result['binding']
    assert binding['model_sha256']==WEIGHTS_SHA
    assert binding['photo_id']==photo and binding['stored_png_sha256']==meta['stored_png_sha256']
    assert binding['pixels_sha256']==meta['pixels_sha256'] and binding['original_sha256']==meta['original_sha256']
    assert binding['owner_sha256']==session['owner_sha256']
    assert result['proposals']['capture_provenance']['integration_version']=='student1-complete-transfer-e18-0.1.0'
    assert result['proposals']['garments'][0]['id']=='student1-1'
    assert not store.path('UNIT_ACCOUNT','photos',photo,'analysis').exists()
    recovered=client.get(f'{BASE}/photos/{photo}/extraction')
    assert recovered.status_code==200 and recovered.json()==result and state['calls']==1


@pytest.mark.parametrize('field',['owner_sha256','photo_id','stored_png_sha256','pixels_sha256','model_sha256'])
def test_resealed_genuine_binding_mismatches_still_refuse_409(active,field):
    client,store,_,photo,_,state=active;extract(active)
    path=flow.folder(store,'UNIT_ACCOUNT',photo)/'attempt.json'
    record=json.loads(path.read_text());record['data']['binding'][field]='0'*64
    # Even a syntactically valid sealed envelope cannot change authenticated source authority.
    path.write_text(json.dumps(analysis.packed(record['data'])))
    response=client.get(f'{BASE}/photos/{photo}/extraction')
    assert response.status_code==409 and state['calls']==1


def test_receipt_and_photo_byte_tampering_still_refuse_409(active):
    client,store,_,photo,_,state=active;extract(active)
    path=flow.folder(store,'UNIT_ACCOUNT',photo)/'result.json';original=path.read_bytes()
    record=json.loads(original);record['data']['state']='tampered'
    path.write_text(json.dumps(record))
    assert client.get(f'{BASE}/photos/{photo}/extraction').status_code==409
    path.write_bytes(original)
    store.path('UNIT_ACCOUNT','photos',photo,'image.png').write_bytes(b'CHANGED_IMAGE')
    assert client.get(f'{BASE}/photos/{photo}/extraction').status_code==409
    assert state['calls']==1


def test_original_bad_receipt_is_never_repaired_or_retried(active):
    client,store,_,photo,_,state=active;result=extract(active)
    path=flow.folder(store,'UNIT_ACCOUNT',photo)/'result.json'
    value=analysis.read(store,path)
    value['diagnostics']={'external_gpu_contexts':{90:1.0,100:2.0}}
    legacy=dict(data=value,sha256=analysis.engine().digest(value))
    path.write_text(json.dumps(legacy));before=path.read_bytes()
    assert client.get(f'{BASE}/photos/{photo}/extraction').status_code==409
    assert client.post(f'{BASE}/photos/{photo}/extract',json=permission()).status_code==409
    assert path.read_bytes()==before and state['calls']==1


def test_existing_legacy_qwen_envelope_is_identical_and_remains_strict(tmp_path):
    from types import SimpleNamespace
    data=dict(version=analysis.VERSION,binding=dict(owner_sha256='a'*64,photo_id='old-qwen'),
        observation=dict(model='Qwen3-VL-4B-Instruct-Q4_K_M'),state='completed')
    original=dict(data=deepcopy(data),sha256=analysis.engine().digest(data))
    assert analysis.packed(data)==original
    path=tmp_path/'legacy.json';path.write_text(json.dumps(original));before=path.read_bytes()
    reader=SimpleNamespace(json=lambda p:json.loads(p.read_text()))
    assert analysis.read(reader,path)==data and path.read_bytes()==before
    original['data']['observation']['model']='replaced'
    path.write_text(json.dumps(original))
    with pytest.raises(ValueError,match='saved AI source changed'):analysis.read(reader,path)


@pytest.mark.parametrize('value',[{1:'one','1':'different'},{'nested':{90:'one','90':'different'}},{'value':float('nan')}])
def test_invalid_or_colliding_source_values_are_rejected_before_sealing(value):
    with pytest.raises(ValueError):analysis.packed(value)
