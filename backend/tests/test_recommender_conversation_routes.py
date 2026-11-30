"""Real authenticated routes on disposable SQLite, with retained NLP only."""
import uuid,json,os
from pathlib import Path
import pytest
from tests.test_semantic_appearance import (enable as historical_enable,mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post)
from tests.recommender_language_replay import install
from app.development.mixed_wardrobe import gateway,semantic_conversation as reader
from app.development.mixed_wardrobe.semantic_conversation_contract import PROFILE,GRAMMAR


@pytest.fixture(autouse=True)
def retained_only(monkeypatch):install(monkeypatch)


def test_versioned_routes_receipts_history_continuation_and_owner_binding(mixed,monkeypatch):
    client,store,pid,_,_,_=mixed
    historical_enable(monkeypatch)
    old=post(client,pid,'I need black trousers.');assert old.status_code==201,old.text
    old=old.json()
    monkeypatch.setenv('SMART_WARDROBE_DEVELOPMENT_SEMANTIC_PROFILE',PROFILE)
    caps=client.get('/api/v1/recommendations/capabilities').json()['mixed_wardrobe']
    assert caps['grammar_version']==GRAMMAR and caps['contextual']['semantic_interpreter']['ready']
    key=uuid.uuid4().hex;raw='I need a shirt that is black and plain.'
    response=post(client,pid,raw,key);assert response.status_code==201,response.text
    new=response.json();assert post(client,pid,raw,key).json()['id']==new['id']
    assert post(client,pid,'I need black trousers.',key).status_code==409
    # A context clause reaches eligibility; insufficient garments remain a
    # legitimate result and must never be forced into an accepted outfit.
    context=post(client,pid,"Can you suggest an outfit if I'm giving a presentation at university?")
    assert context.status_code in (200,201),context.text
    assert context.json()['status'] in ('Selected','NoMatchingCandidates','InsufficientEvidence')
    for value in (old,new):
        history=client.get('/api/v1/chats/'+value['chat_id'],headers={'X-Wardrobe-Profile-Id':pid})
        assert history.status_code==200,history.text
        assert history.json()['request_text']==value['request_text']
    action=new['development_continuation']['next_action'];assert action
    child=post(client,pid,raw,action['submission_key'],refinement=action['refinement'])
    assert child.status_code==201,child.text
    assert {i['garment_id'] for i in child.json()['items']}!={i['garment_id'] for i in new['items']}
    assert all(i['attributes']['pattern']=='plain' and i['attributes']['primary_colour']=='black' for i in child.json()['mixed_wardrobe_display']['decision']['items'] if i['role']=='upper')
    # Signed historical proposals are read without calling the live proposer.
    with monkeypatch.context() as history_only:
        history_only.setattr(reader,'propose',lambda *_:(_ for _ in ()).throw(AssertionError('History must not rerun NLI')))
        assert client.get('/api/v1/chats/'+new['chat_id'],headers={'X-Wardrobe-Profile-Id':pid}).status_code==200
    headers=dict(client.headers);client.headers.pop('Authorization',None)
    assert client.get('/api/v1/chats/'+new['chat_id'],headers={'X-Wardrobe-Profile-Id':pid}).status_code==401
    client.headers.update(headers)
    evidence=os.getenv('SMART_WARDROBE_RECOMMENDER_EVIDENCE')
    if evidence:
        folder=Path(evidence);folder.mkdir(parents=True,exist_ok=True)
        (folder/'AUTHENTICATED_ROUTE_RESULTS.json').write_text(json.dumps({'old':old,'new':new,'context':context.json(),'child':child.json()},indent=2))
    if os.getenv('SMART_WARDROBE_RECOMMENDER_BROWSER')=='true':
        # One temporary real HTTP listener around these same authenticated
        # routes. No production process, database or authentication is reused.
        import socket,threading,time,subprocess,tempfile
        import uvicorn
        from app.main import app
        with socket.socket() as listener:
            listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
        server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',log_level='warning'))
        worker=threading.Thread(target=server.run,daemon=True);worker.start()
        try:
            deadline=time.monotonic()+10
            while not server.started and time.monotonic()<deadline:time.sleep(.05)
            assert server.started
            with tempfile.TemporaryDirectory(prefix='recommender-browser-auth-') as private:
                auth=Path(private)/'AUTH.private.json';auth.write_text(json.dumps({'token':client.headers['Authorization'].removeprefix('Bearer '),'profile_id':pid}))
                env=os.environ|{'SMART_WARDROBE_RECOMMENDER_ROUTE_ORIGIN':f'http://127.0.0.1:{port}','SMART_WARDROBE_RECOMMENDER_BROWSER_AUTH':str(auth)}
                npm=__import__('shutil').which('npx.cmd');assert npm
                run=subprocess.run([npm,'playwright','test','--config','playwright.recommender-comprehensive.config.ts'],cwd=Path(__file__).resolve().parents[2]/'frontend',env=env,capture_output=True,text=True,timeout=180,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if evidence:(Path(evidence)/'AUTHENTICATED_BROWSER.log').write_text(run.stdout+run.stderr)
                assert run.returncode==0,run.stdout+run.stderr
        finally:
            server.should_exit=True;worker.join(timeout=15);assert not worker.is_alive()
