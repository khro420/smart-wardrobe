"""Authored quality controls and real authenticated disposable SQL acquisition.

These tests establish behavior, not wearer-validated fashion quality.
"""
import copy,json,uuid,os
from dataclasses import replace
from fractions import Fraction as F
import pytest
from app.application.recommendation.quality_policy import (QualityFashion,QualityRanking,
    FeedbackPreference,PROFILE,POLICY_HASH)
from app.application.recommendation import registered_recommendations as registered
from app.development.mixed_wardrobe import core,context_selection,gateway
from app.application.recommendation.decision_score_codec import score_from_json,score_to_json
from tests.test_fashion_compatibility_v2 import frozen,scope
from tests.test_semantic_appearance import (mixed,bank,composition_boundary,category_api,
    language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,
    automatic_api,everyday_api,release,lifecycle,post)
from tests.recommender_language_replay import install
from tests.test_mixed_context_development import CONTEXTS


def personal(**kw):return {'feedback':[],'recent':[],**kw}

def selected(monkeypatch,raw='Recommend an outfit.',rows=None,*,context=False,p=None,**kw):
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:rows or frozen())
    return (context_selection.select if context else core.select)(scope(),raw,'wearer',
        _fashion=QualityFashion,_quality=QualityRanking(p or personal()),**kw)


def test_no_pair_is_explicit_neutral_reference_not_fabricated_measurement(monkeypatch):
    dress=frozen()[5]
    result=selected(monkeypatch,rows=(dress,))
    assert result['status']=='Selected'
    score=score_from_json(json.dumps(result['selected']['score']))
    assert score.compatibility.summary.state=='NotApplicable'
    assert score.compatibility.contribution==F(1,2)
    assert score.preference.summary.state=='NoPreferences' and score.preference.contribution==F(1,2)
    assert score_from_json(score_to_json(score))==score
    assert result==selected(monkeypatch,rows=(dress,),independent=True)


@pytest.mark.parametrize('change',['total','weights','policy_version','feedback'])
def test_quality_codec_rejects_changed_decisions(monkeypatch,change):
    result=selected(monkeypatch);data=copy.deepcopy(result['selected']['score'])
    if change=='feedback':data['preference']['feedback']='fabricated'
    elif change=='weights':data['weights'][0]={'numerator':1,'denominator':1}
    elif change=='policy_version':data[change]='unknown'
    else:data['total']={'numerator':1,'denominator':1}
    with pytest.raises(ValueError):score_from_json(json.dumps(data))


def test_feedback_is_exact_complete_outfit_not_inferred_dislike(monkeypatch):
    first=selected(monkeypatch);key=first['selected']['key']
    p=personal(feedback=[{'outfit':key,'verdict':'dislike'}])
    next_result=selected(monkeypatch,p=p)
    assert next_result['selected']['key']!=key
    unchanged=score_from_json(json.dumps(first['selected']['score']))
    liked=QualityRanking(personal(feedback=[{'outfit':key,'verdict':'like'}])).finalize(tuple(map(tuple,key)),unchanged)
    assert liked.preference.contribution==1 and liked.total-unchanged.total==F(1,10)
    assert QualityRanking(p).preference(key+[ ['outerwear','different'] ],unchanged.preference).feedback is None


def test_explicit_dress_preference_can_overcome_structure_bias_without_a_perfect_C(monkeypatch):
    dress=frozen()[5];key=[['one_piece',dress.snapshot.garment_id]]
    result=selected(monkeypatch,p=personal(feedback=[{'outfit':key,'verdict':'like'}]))
    assert result['selected']['key']==key
    score=score_from_json(json.dumps(result['selected']['score']))
    assert score.compatibility.contribution==F(1,2) and score.preference.contribution==1
    assert score.total==F(3,10)


def test_diversity_never_promotes_a_lower_total(monkeypatch):
    first=selected(monkeypatch);key=first['selected']['key']
    result=selected(monkeypatch,p=personal(recent=[{'outfit':key}]))
    assert score_from_json(json.dumps(first['selected']['score'])).total==score_from_json(json.dumps(result['selected']['score'])).total
    assert result==selected(monkeypatch,p=personal(recent=[{'outfit':key}]),independent=True)


def test_alternatives_exclude_complete_outfit_without_changing_hard_conditions(monkeypatch):
    result=selected(monkeypatch,'I need black trousers.')
    key=tuple(map(tuple,result['selected']['key']))
    child=selected(monkeypatch,'I need black trousers.',seen=(key,))
    assert child['status']=='Selected' and tuple(map(tuple,child['selected']['key']))!=key
    assert all(i['attributes']['primary_colour']=='black' for i in child['items'] if i['role']=='lower')


@pytest.mark.parametrize('raw',['Going shopping.','I need an outfit for a date.'])
def test_context_independence_and_multitag_preservation(monkeypatch,raw):
    # All saved labels are authored controls; adding an applicable label cannot
    # erase a previously usable style. Explicit conditions remain independent.
    rows=tuple(replace(r,snapshot=replace(r.snapshot,style_tags=('casual','smart casual')),
        declaration={**r.declaration,'style':['casual','smart casual']}) for r in frozen())
    first=selected(monkeypatch,raw,rows=rows,context=True)
    assert first['status']=='Selected'
    assert first==selected(monkeypatch,raw,rows=rows,context=True,independent=True)


@pytest.mark.parametrize('sid,raw',list(CONTEXTS.items()),ids=list(CONTEXTS))
def test_all_contexts_preserve_three_path_decisions(monkeypatch,sid,raw):
    first=selected(monkeypatch,raw,context=True)
    assert first['status']=='Selected'
    assert first==selected(monkeypatch,raw,context=True,engine='compact_exhaustive')
    assert first==selected(monkeypatch,raw,context=True,independent=True)


def test_implicit_style_is_ranking_objective_not_a_hidden_mandatory_ban(monkeypatch):
    rows=tuple(replace(r,snapshot=replace(r.snapshot,style_tags=('classic',)),
        declaration={**r.declaration,'style':['classic']}) for r in frozen())
    raw='Going shopping.'
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:rows)
    old=context_selection.select(scope(),raw,'wearer',_fashion=QualityFashion)
    assert old['status']!='Selected'
    result=selected(monkeypatch,raw,rows=rows,context=True)
    assert result['status']=='Selected'
    assert score_from_json(json.dumps(result['selected']['score'])).request_match.contribution==0
    assert result==selected(monkeypatch,raw,rows=rows,context=True,independent=True)


def test_missing_style_and_explicit_style_are_never_replaced_by_context_proxy(monkeypatch):
    missing=tuple(replace(r,snapshot=replace(r.snapshot,style_tags=None),
        declaration={**r.declaration,'style':None}) for r in frozen())
    assert selected(monkeypatch,'Going shopping.',rows=missing,context=True)['status']!='Selected'
    classic=tuple(replace(r,snapshot=replace(r.snapshot,style_tags=('classic',)),
        declaration={**r.declaration,'style':['classic']}) for r in frozen())
    assert selected(monkeypatch,'I need a sporty outfit.',rows=classic)['status']=='NoMatchingCandidates'


@pytest.mark.parametrize('kind',['stale','malformed_source','malformed_review','denied','explicit_formality'])
def test_style_extension_preserves_strict_refusals(kind):
    from app.application.recommendation.quality_context import QualityContextEvaluator
    from app.application.recommendation.general_context_evaluator import EvaluatorSpecification
    from app.domain.value_objects.saved_attribute_evidence import SavedAttributeEvidence
    from app.domain.value_objects.contextual_garment_evidence import ContextualGarmentEvidence
    request=core.restore_request(context_selection.document('Going shopping.')['request'])
    garment=replace(frozen()[0].snapshot,style_tags=('classic',))
    if kind=='stale':garment=replace(garment,saved_attribute_evidence=SavedAttributeEvidence(state='Stale'))
    elif kind=='malformed_source':garment=replace(garment,saved_attribute_evidence=SavedAttributeEvidence(state='Malformed'))
    elif kind=='malformed_review':garment=replace(garment,contextual_suitability=ContextualGarmentEvidence(review_state='Malformed'))
    elif kind=='denied':garment=replace(garment,custom_tags=('rec:v1:occasion:shopping:deny',))
    else:request=replace(request,formality='smart_casual')
    evaluator=QualityContextEvaluator(EvaluatorSpecification.current('context_18_v1'))
    if kind=='explicit_formality':
        assert not evaluator.supports(request)
        with pytest.raises(ValueError,match='Unavailable contextual capability'):evaluator.member_condition(garment,request,'occasion')
        return
    assert evaluator.member_condition(garment,request,'occasion')[0] in ('Unknown','Fail')


@pytest.mark.parametrize('operation',['propose','document'])
def test_cpu_admission_refuses_before_loading_and_never_uses_a_gpu(monkeypatch,operation):
    from types import SimpleNamespace as N
    from app.development.mixed_wardrobe import semantic_model
    import psutil
    monkeypatch.setattr(psutil,'virtual_memory',lambda:N(available=7*2**30))
    monkeypatch.setattr(semantic_model,'load',lambda:(_ for _ in ()).throw(AssertionError('No model execution')))
    with pytest.raises(registered.FixtureError,match='SemanticResourceUnavailable'):
        if operation=='propose':registered.guarded_propose('anything')
        else:registered.guarded_document('anything',None)


@pytest.mark.parametrize('index',range(6))
def test_retained_language_preserves_capitalization_without_model_execution(monkeypatch,index):
    from tests.recommender_language_replay import BANK
    from tests.test_semantic_structured import projection
    install(monkeypatch)
    raw=BANK['cases'][index]['raw']
    def meaning(text):return registered.language.document(text,registered.language.propose(text))
    original=meaning(raw);capitalized=meaning(raw.upper())
    assert projection(original)==projection(capitalized)
    assert capitalized['normalization']['original_text']==raw.upper()


def test_normal_capability_check_never_initializes_models(mixed,monkeypatch):
    client,_,_,_,_,_=mixed
    from app.development.mixed_wardrobe import semantic_model
    monkeypatch.setenv(registered.ENV,PROFILE)
    monkeypatch.setattr(semantic_model,'ready',lambda:(_ for _ in ()).throw(AssertionError('No model execution in capabilities')))
    data=client.get('/api/v1/recommendations/capabilities').json()
    assert data['registered_wardrobe']['enabled']
    assert not data['mixed_wardrobe']['enabled'] and not data['synthetic_fixture']['enabled']


def test_registered_owned_scope_receipts_history_feedback_and_continuation(mixed,monkeypatch):
    client,old,pid,ids,_,_=mixed;install(monkeypatch)
    monkeypatch.setattr(registered,'guarded_propose',registered.language.propose)
    monkeypatch.setattr(registered,'guarded_document',registered.language.document)
    monkeypatch.setenv(registered.ENV,PROFILE)
    # The normal path must not require loading a development fixture store.
    store=registered.RegisteredStore();owner=old.catalog['owner_id']
    with store.connection() as c:
        catalog=store.capture(c,owner,pid)
    assert catalog['fixture']['garments']==[]
    assert {r.snapshot.garment_id for r in registered.restore_rows(catalog,'female')}<=set(ids.values())
    raw='I need black trousers.';key=uuid.uuid4().hex
    response=post(client,pid,raw,key);assert response.status_code==201,response.text
    item=response.json();assert item['registered_wardrobe_display']['scope']=='owned_confirmed_registered_only'
    assert 'mixed_wardrobe_display' not in item
    assert {i['garment_id'] for i in item['items']}<=set(ids.values())
    assert all(i['currently_eligible'] for i in item['items'])
    with store.connection() as c:
        captured=store.capture_personal(c,owner,pid,registered.VERSION)
        assert item['id'] in {r['id'] for r in captured['recent']}
    assert post(client,pid,raw,key).json()['id']==item['id']
    assert post(client,pid,'I need jeans.',key).status_code==409
    history=client.get('/api/v1/chats/'+item['chat_id'],headers={'X-Wardrobe-Profile-Id':pid})
    assert history.status_code==200,history.text
    restored=history.json()['recommendation']
    assert restored['registered_wardrobe_display']['decision']==item['registered_wardrobe_display']['decision']
    assert restored['provenance']==item['provenance'] and restored['score_metadata']==item['score_metadata']
    assert restored['read_only'] and restored['history_restoration']=='signed_saved_outcome'
    voted=client.put('/api/v1/recommendations/'+item['id']+'/feedback',json={'wearer_profile_id':pid,'verdict':'dislike'},headers={'X-Wardrobe-Profile-Id':pid})
    assert voted.status_code==200,voted.text
    assert voted.json()=={'verdict':'dislike','scope':'exact_complete_outfit','recommendation_id':item['id'],'wearer_profile_id':pid}
    action=item['registered_continuation']['next_action'];assert action
    child=post(client,pid,raw,action['submission_key'],refinement=action['refinement'])
    assert child.status_code==201,child.text
    assert child.json()['registered_wardrobe_display']['decision']['selected']['key']!=item['registered_wardrobe_display']['decision']['selected']['key']
    saved=client.post('/api/v1/recommendations/'+item['id']+'/save-as-outfit',json={'name':'Disposable registered selection'},headers={'X-Wardrobe-Profile-Id':pid})
    assert saved.status_code==201,saved.text
    assert client.get('/api/v1/recommendations/'+item['id']+'/saved-outfit',headers={'X-Wardrobe-Profile-Id':pid}).status_code==200
    # Fail closed under atomic mirror failure. Reusing the same request key is
    # legitimate only because its transaction never committed a receipt.
    def count():
        with store.connection() as c:return tuple(c.execute('select count(*) from '+t).fetchone()[0] for t in ('recommendations','nlp_chats','recommendation_submissions'))
    unchanged=count();mirror=gateway.mirror
    def fail(c,*args):mirror(c,*args);raise ValueError('Injected atomic failure')
    with monkeypatch.context() as m:
        m.setattr(gateway,'mirror',fail)
        assert post(client,pid,raw).status_code==503
    assert count()==unchanged
    # Neither account/profile ownership nor the signed raw proof is optional.
    assert post(client,str(uuid.uuid4()),raw).status_code==404
    bad=copy.deepcopy(catalog);bad['original']['owner_id']='foreign'
    with pytest.raises(ValueError):registered.restore_rows(bad,'female')
    auto=client.post('/api/v1/recommendations?pipeline=integrated',headers={'X-Wardrobe-Profile-Id':pid},json={'request_text':raw,'submission_key':uuid.uuid4().hex})
    assert auto.status_code==201,auto.text
    auto=auto.json();assert auto['intended_wearer']['selection_origin']=='single_active_auto'
    history=client.get('/api/v1/chats/'+auto['chat_id'],headers={'X-Wardrobe-Profile-Id':pid})
    assert history.status_code==200,history.text
    assert history.json()['recommendation']['intended_wearer']['selection_origin']=='single_active_auto'
    action=auto['registered_continuation']['next_action']
    auto_child=post(client,pid,raw,action['submission_key'],refinement=action['refinement'])
    assert auto_child.status_code==201,auto_child.text
    assert auto_child.json()['intended_wearer']['selection_origin']=='single_active_auto'
    if os.getenv('SMART_WARDROBE_QUALITY_BROWSER')=='true':
        import socket,threading,time,subprocess,tempfile,shutil
        from pathlib import Path
        import uvicorn
        from app.main import app
        with socket.socket() as listener:listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
        server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',log_level='warning'))
        worker=threading.Thread(target=server.run,daemon=True);worker.start()
        try:
            deadline=time.monotonic()+10
            while not server.started and time.monotonic()<deadline:time.sleep(.05)
            assert server.started
            with tempfile.TemporaryDirectory(prefix='quality-browser-auth-') as private:
                auth=Path(private)/'AUTH.private.json';auth.write_text(json.dumps({'token':client.headers['Authorization'].removeprefix('Bearer '),'profile_id':pid}))
                env=os.environ|{'SMART_WARDROBE_RECOMMENDER_ROUTE_ORIGIN':f'http://127.0.0.1:{port}','SMART_WARDROBE_RECOMMENDER_BROWSER_AUTH':str(auth),'SMART_WARDROBE_RECOMMENDER_REGISTERED':'true'}
                result=subprocess.run([shutil.which('npx.cmd'),'playwright','test','--config','playwright.recommender-comprehensive.config.ts'],cwd=Path(__file__).resolve().parents[2]/'frontend',env=env,capture_output=True,text=True,timeout=180,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if env.get('SMART_WARDROBE_QUALITY_EVIDENCE'):(Path(env['SMART_WARDROBE_QUALITY_EVIDENCE'])/'BROWSER.log').write_text(result.stdout+result.stderr)
                assert result.returncode==0,result.stdout+result.stderr
        finally:server.should_exit=True;worker.join(timeout=15);assert not worker.is_alive()

