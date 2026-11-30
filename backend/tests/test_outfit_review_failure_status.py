"""Existing failure/status API remains the authority for the new error UI."""
import json

import pytest

from app.development.outfit_review_pilot import analysis,student1_analysis as flow
from tests.test_outfit_review_active_student1 import active,BASE,env,source,no_execution,body
from tests.test_outfit_review_student1_integration import permission


@pytest.mark.parametrize('reason',[
    'Preload available RAM below8GiB; model not started',
    'Free VRAM below512MiB',
    'Preflight stop: Sustained external GPU-engine activity detected',
    'Five valid quiet GPU intervals not established within20seconds',
    'Clothes extraction timed out; manual details are preserved',
    'The clothing extractor failed. Your manual details are preserved.',
    'Unclassified worker error',
])
def test_failed_status_recovery_is_stable_private_and_never_retries(active,reason):
    client,store,_,photo,clock,state=active
    error=RuntimeError(reason);error.extraction_diagnostics={'private_log':'PRIVATE_ONLY_GPU_LOG'};state['error']=error
    data=permission();data['initial_draft']=body()['garments']
    image=store.path('UNIT_ACCOUNT','photos',photo,'image.png').read_bytes()
    response=client.post(f'{BASE}/photos/{photo}/extract',json=data)
    assert response.status_code==200,response.text
    failed=response.json();assert failed['state']=='failed' and failed['error']['reason']==reason
    attempt=flow.folder(store,'UNIT_ACCOUNT',photo)/'attempt.json';result=attempt.with_name('result.json')
    original_attempt=attempt.read_bytes();original_result=result.read_bytes()
    assert analysis.read(store,attempt)['initial_draft'][0]['category']=='shirt'
    for suffix in ('extraction','extraction/'+data['request_id']):
        recovered=client.get(f'{BASE}/photos/{photo}/{suffix}')
        assert recovered.status_code==200 and recovered.json()==failed
        assert 'PRIVATE_ONLY_GPU_LOG' not in recovered.text and 'diagnostics' not in recovered.json()
    assert store.path('UNIT_ACCOUNT','photos',photo,'image.png').read_bytes()==image
    assert attempt.read_bytes()==original_attempt and result.read_bytes()==original_result
    assert client.post(f'{BASE}/photos/{photo}/extract',json=data).json()==failed
    other=permission();other['request_id']='c'*32
    assert client.post(f'{BASE}/photos/{photo}/extract',json=other).status_code==409 and state['calls']==1


def test_expiry_and_source_conflicts_stay_explicit_http_errors(active):
    client,store,_,photo,clock,state=active;state['error']=RuntimeError('Available RAM below8GiB')
    client.post(f'{BASE}/photos/{photo}/extract',json=permission())
    path=flow.folder(store,'UNIT_ACCOUNT',photo)/'result.json';original=path.read_bytes()
    value=json.loads(original);value['sha256']='0'*64;path.write_text(json.dumps(value))
    assert client.get(f'{BASE}/photos/{photo}/extraction').status_code==409
    path.write_bytes(original);clock[0]+=901
    expired=client.get(f'{BASE}/photos/{photo}/extraction')
    assert expired.status_code==410 and 'expired' in expired.json()['detail'].lower()
    assert path.read_bytes()==original and state['calls']==1
