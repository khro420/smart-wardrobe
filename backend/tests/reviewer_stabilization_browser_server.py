"""Disposable browser-to-real-route control. Never a production entry point.

Synthetic manual inventory/confirmation doubles and retained NLP only; no human
validation, recognition, live DB, model execution or production service reuse.
"""
import argparse,json,os,sys,tempfile
from pathlib import Path

def main():
    args=argparse.ArgumentParser();args.add_argument('--root',required=True);args.add_argument('--port',type=int,required=True);options=args.parse_args()
    folder=Path(options.root).resolve()
    if not folder.is_relative_to(Path(tempfile.gettempdir()).resolve()) or not folder.name.startswith('wardrobe-review-stabilization-'):
        raise SystemExit('Disposable test namespace required')
    os.environ['SMART_WARDROBE_OUTFIT_REVIEW_ENABLED']='true'
    practical=os.getenv('SMART_WARDROBE_PRACTICAL_BROWSER')=='true'
    diverse=os.getenv('SMART_WARDROBE_DIVERSE_BROWSER')=='true'
    colour=os.getenv('SMART_WARDROBE_COLOUR_BROWSER')=='true'
    pattern=os.getenv('SMART_WARDROBE_PATTERN_BROWSER')=='true'
    conversation_mode=os.getenv('SMART_WARDROBE_CONVERSATION_BROWSER')=='true'
    scenario_mode=os.getenv('SMART_WARDROBE_CONDITIONAL_BROWSER')=='true'
    occasion_mode=os.getenv('SMART_WARDROBE_OCCASION_BROWSER')=='true'
    stable=os.getenv('SMART_WARDROBE_COMPLETION_BROWSER')=='true' or scenario_mode or conversation_mode or occasion_mode
    os.environ['SMART_WARDROBE_REVIEWER_REQUEST_VERSION']='outfit-review-request-1.2.7' if conversation_mode else 'outfit-review-request-1.2.6' if scenario_mode else 'outfit-review-request-1.2.5' if stable else 'outfit-review-request-1.2.4' if pattern else 'outfit-review-request-1.2.3' if colour else 'outfit-review-request-1.2.2' if diverse else 'outfit-review-request-1.2.1' if practical else 'outfit-review-request-1.2.0'
    os.environ['SMART_WARDROBE_ENVIRONMENT']='development'
    if occasion_mode:os.environ['SMART_WARDROBE_REVIEWER_REQUEST_VERSION']='outfit-review-request-1.2.8'
    sys.path.insert(0,str(Path.cwd()))
    from copy import deepcopy
    from fastapi import FastAPI,Header,HTTPException
    from fastapi.responses import HTMLResponse
    from app.api import outfit_review_active_routes as routes
    from app.application.outfit_review.active_store import ActiveStore
    from app.application.outfit_review import review_request_consolidated as reader
    from app.development.outfit_review_pilot.store import LocalPilot
    from app.development.outfit_review_pilot import student1_runtime
    from app.infrastructure import security
    from tests.test_reviewer_consolidated import retained,ROWS
    cache={tuple(ROWS[k]['sources'][f] for f in ('goal','occasion','requirements')):retained(k)[0] for k in ('A003','B014','A075')}
    from tests.reviewer_live_integration_controls import controls
    controls=controls()
    if practical:
        from tests.reviewer_practical_controls import controls as practical_controls
        from app.application.outfit_review import review_request_v121
        reader=review_request_v121
        controls=practical_controls()+[{**r,'request':reader.replay_retained(r['request'])} for r in controls if r['id'] in ('DEV09','DEV10')]
        cache={}
    if diverse:
        from tests.reviewer_diverse_controls import controls as diverse_controls
        from app.application.outfit_review import review_request_v122
        reader=review_request_v122;controls=diverse_controls();cache={}
    if colour:
        from tests.reviewer_colour_controls import controls as colour_controls,development_keep_control
        from app.application.outfit_review import review_request_v123
        reader=review_request_v123;controls=colour_controls()+[development_keep_control()];cache={}
    if pattern:
        from tests.reviewer_pattern_controls import controls as pattern_controls,development_controls
        from app.application.outfit_review import review_request_v124
        reader=review_request_v124;controls=pattern_controls()+development_controls();cache={}
    if stable:
        from tests.reviewer_completion_controls import controls as completion_controls,extended_controls
        from app.application.outfit_review import review_request_v125
        reader=review_request_v125;controls=completion_controls()+extended_controls();cache={}
    if scenario_mode:
        from tests.reviewer_conditional_controls import controls as scenario_controls
        from app.application.outfit_review import review_request_v126
        reader=review_request_v126;controls=scenario_controls();cache={}
    if conversation_mode:
        from tests.reviewer_conversation_controls import controls as conversation_controls
        from app.application.outfit_review import review_request_v127
        reader=review_request_v127;controls=conversation_controls();cache={}
        if os.getenv('SMART_WARDROBE_CONVERSATION_EXPOSED_BROWSER')=='true':
            from tests.reviewer_conversation_controls import exposed_controls
            controls=exposed_controls()
    if occasion_mode:
        from tests.test_reviewer_occasion_deployment import question,interpret,fixture
        from app.application.outfit_review import review_request_v128
        reader=review_request_v128;controls=[];cache={}
        for tail in ('a wedding','the office'):
            raw,doc=question(tail);request=interpret(raw,doc)
            controls.append(dict(id='CPU_OCCASION_'+tail.replace(' ','_'),sources=request['sources'],request=request,
                garments=deepcopy(fixture('formal_shirt_sporty_shorts')['garments']),layers=[],verification='Annotated source control, not a fresh model result'))
    cache.update({tuple(row['sources'][f] for f in ('goal','occasion','requirements')):row['request'] for row in controls})
    (folder/'CONTROL_CASES.json').write_text(json.dumps([{k:v for k,v in row.items() if k!='request'} for row in controls],indent=2),encoding='utf8')
    def interpreted(*sources):
        if sources not in cache:raise ValueError('No approved retained-source control exists; no new model call is allowed')
        return deepcopy(cache[sources])
    reader.interpret=interpreted
    # Real signed-token verification remains; only external revocation DB IO is
    # doubled. The single synthetic owner has no live wardrobe or account.
    security.revocations.is_revoked=lambda *a:False
    student1_runtime.available=lambda:False
    shared=LocalPilot(folder/'shared');store=ActiveStore(folder/'active',shared,cleanup=False)
    if stable:
        from app.application.outfit_review.temporary_store import TemporaryStore
        controlled_clock=[1000.0];store=TemporaryStore(folder/'temporary',shared,clock=lambda:controlled_clock[0],cleanup=False)
    if os.getenv('SMART_WARDROBE_QUOTA_CONTROL')=='true':
        for n in range(60):store.path('DISPOSABLE_BROWSER_CONTROL','requests',f'{n:032x}',f'{n:064x}').mkdir(parents=True)
    routes.instance=lambda:store
    token=security.issue_access_token('DISPOSABLE_BROWSER_CONTROL')
    (folder/'AUTH.private.json').write_text(json.dumps(dict(access_token=token)),encoding='utf8')
    from PIL import Image
    Image.new('RGB',(128,192),'purple').save(folder/'synthetic-control.png')
    import builtins,subprocess,sqlite3
    original=builtins.__import__
    def guarded(name,*a,**kw):
        if name.split('.')[0] in ('torch','transformers','ultralytics'):raise AssertionError('No model runtime in browser control')
        return original(name,*a,**kw)
    def forbidden(*a,**kw):raise AssertionError('No worker spawning or database IO in browser control')
    builtins.__import__=guarded;subprocess.Popen=forbidden;sqlite3.connect=forbidden
    app=FastAPI();app.include_router(routes.router,prefix='/api/v1')
    @app.get('/')
    def root():return HTMLResponse('<!doctype html><div id="app"></div>')
    @app.get('/health')
    def health():return dict(ok=True,disposable=True,models=False)
    @app.post('/test-stop')
    def stop(authorization:str|None=Header(default=None)):
        if authorization!='Bearer '+token:raise HTTPException(401)
        server.should_exit=True
        return dict(stopping=True)
    @app.post('/test-fill-capacity/{photo}')
    def capacity(photo:str,authorization:str|None=Header(default=None)):
        if authorization!='Bearer '+token:raise HTTPException(401)
        store.photo('DISPOSABLE_BROWSER_CONTROL',photo)
        for n in range(60):store.path('DISPOSABLE_BROWSER_CONTROL','requests',photo,f'{n:064x}').mkdir(exist_ok=True,parents=True)
        return dict(disposable=True,capacity=60)
    @app.post('/test-advance')
    def advance(authorization:str|None=Header(default=None)):
        if authorization!='Bearer '+token or not stable:raise HTTPException(401)
        controlled_clock[0]+=6
        return dict(disposable=True,time=controlled_clock[0])
    import uvicorn
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=options.port,log_level='warning'))
    try:server.run()
    finally:store.close()

if __name__=='__main__':main()
