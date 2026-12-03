"""Controlled facts and retained real language; no inference in this suite."""
from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path
import json
import pytest
from tests.test_manual_ui_corrections import install as previous_install
from tests.test_manual_ui_transport import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post,sports_control,configure_review,image,review_body)
from app.application.recommendation import registered_recommendations as dispatch,occasion_garment_preferences as policy
from app.application.outfit_review import review_dispatch,review_request_v13 as review,review_feedback_v15 as feedback,review_reference_v2 as references
from tests.test_reviewer_comprehensive_feedback import fixture,setup


def install(monkeypatch):
    previous_install(monkeypatch)
    from spacy.tokens import Doc
    from spacy.lang.en import English
    from app.development.mixed_wardrobe import semantic_model as models,semantic_shared_corrected as source_language
    from app.application.outfit_review import review_intent_semantics,review_request
    traces=json.loads(Path(__file__).with_name('fixtures').joinpath('occasion_category_language_replay.json').read_text())
    parse=models.load()[0];score=source_language.score;classify=review_intent_semantics.classify;compile_clause=review_request.compile_clause
    vocab=English().vocab;docs={}
    for raw,ts in traces['syntax'].items():docs[raw]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    monkeypatch.setattr(models,'load',lambda:(lambda raw:docs[raw] if raw in docs else parse(raw),None,None))
    monkeypatch.setattr(source_language,'score',lambda raw,**kw:deepcopy(traces['scores'][('purpose:' if kw.get('purpose') else '')+raw]) if ('purpose:' if kw.get('purpose') else '')+raw in traces['scores'] else score(raw,**kw))
    monkeypatch.setattr(review_intent_semantics,'classify',lambda raw:deepcopy(traces['classifiers'][raw]) if raw in traces['classifiers'] else classify(raw))
    monkeypatch.setattr(review_request,'compile_clause',lambda raw:deepcopy(traces['compilers'][raw]) if raw in traces['compilers'] else compile_clause(raw))
    monkeypatch.setenv(dispatch.SEMANTIC_ENV,'activity_category_v1')
    module=dispatch.active();monkeypatch.setattr(module,'_guarded_cpu',lambda f,*a:f(*a));return module


def sports_trousers(client,ids):
    sports_control(client,ids)
    from tests.test_automatic_admission_integration import legacy
    from tests.test_attribute_persistence import qualify
    from tests.test_owner_style_confirmation import edit
    gid=legacy(client,'sporty','trousers');ids['Control sporty trousers']=gid
    qualify(client,gid,primary_colour='black',pattern='plain',style=['sporty']);assert edit(client,gid,'sporty').status_code==200


def test_corrected_twenty_case_retained_api_replay(mixed,monkeypatch,tmp_path):
    """Corrected adapter and completed fixture, never a fresh accuracy result."""
    import httpx,os
    client,_,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_trousers(client,ids)
    client.base_url=httpx.URL('http://localhost');configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CATEGORY)
    cases=json.loads(Path(__file__).with_name('fixtures').joinpath('occasion_category_requests.json').read_text());results=[]
    for raw,wanted,subtype in cases['assistant']:
        r=post(client,wearer,raw);body=r.json();proof=body.get('provenance',{}).get('registered_wardrobe_selection',{})
        a=proof.get('decision',{}).get('intent',{}).get('semantic_metadata',{}).get('activity_context')
        ok=r.status_code==201 and (a or {}).get('subtype')==subtype if wanted=='Selected' else r.status_code==422
        if 'prefer trousers' in raw or 'need trousers' in raw:
            selected=proof.get('decision',{}).get('selected',{}).get('key',[])
            ok=ok and any(gid==ids['Control sporty trousers'] for role,gid in selected)
        results.append(dict(kind='assistant',raw=raw,passed=bool(ok),http=r.status_code,body=body))
    base='/api/v1/outfit-reviews/clothes'
    for raw,category,lower,style,subtype,diagnostic in cases['reviewer']:
        photo=client.post(base+'/photos',files={'file':('control.png',image(),'image/png')},data={'permission':'true'})
        body=review_body(raw,style);body['review_request_version']=review_dispatch.CATEGORY
        body['garments'][0].update(category=category,colours=dict(state='observed',values=['black']));body['garments'][1]['category']=lower
        r=client.post(base+'/photos/'+photo.json()['id']+'/evaluate',json=body);v=r.json().get('occasion_feedback',{}).get('review_assessment',{});req=v.get('request',{});ev=v.get('appearance_evaluation',{})
        a=(req.get('occasions') or [{}])[-1].get('activity_context')
        ok=r.status_code==200 and not req.get('unresolved') and (a or {}).get('subtype')==subtype
        if diagnostic in ('category_mismatch','unknown_category'):ok=ok and any(c.get('reference_diagnostic',{}).get('issue')==diagnostic for c in ev.get('clarifications',[]))
        if diagnostic=='exact':ok=ok and not any(c.get('reference_diagnostic') for c in ev.get('clarifications',[]))
        if diagnostic=='no_lower_default':ok=ok and not any(d['dimension']=='category_preference' and body['garments'][1]['id'] in d['garment_ids'] for d in ev.get('dimensions',[]))
        if subtype and diagnostic!='no_lower_default':ok=ok and any(d['dimension']=='category_preference' for d in ev.get('dimensions',[]))
        results.append(dict(kind='reviewer',raw=raw,passed=bool(ok),http=r.status_code,body=r.json()))
    out=Path(os.getenv('SMART_WARDROBE_CATEGORY_REPLAY_EVIDENCE',str(tmp_path)));out.mkdir(exist_ok=True,parents=True)
    (out/'CORRECTED_REPLAY.json').write_text(json.dumps(dict(method='Retained genuine language, corrected adapter; added missing qualified sporty trousers in disposable fixture only',total=len(results),passed=sum(r['passed'] for r in results),results=results),indent=2),encoding='utf8')
    assert all(r['passed'] for r in results),[(r['raw'],r['http'],r['body'].get('detail')) for r in results if not r['passed']]


def activity(subtype='volleyball'):
    return dict(version=policy.VERSION,policy_sha256=policy.HASH,context='activity.sports_exercise',subtype=subtype,default_available=subtype in policy.policy()['preferences'])


@pytest.mark.parametrize('subtype',['volleyball','badminton','running'])
def test_exact_bounded_relevance_and_shared_soft_rules(subtype):
    rules=policy.defaults(activity(subtype),{})
    assert policy.match('shorts',None,rules['lower']) is True
    assert policy.match('trousers',None,rules['lower']) is False
    assert policy.match(None,None,rules['lower']) is None
    assert policy.match('shirt',['short'],rules['upper']) is True
    assert policy.relevance(F(1),[dict(matched=True),dict(matched=True)])==1
    assert policy.relevance(F(1),[dict(matched=True),dict(matched=False)])==F(9,10)
    assert policy.relevance(F(1),[dict(matched=None)])==F(4,5)
    assert not policy.policy()['mandatory'] and not policy.policy()['human_validated']


def test_explicit_choices_override_only_applicable_defaults():
    groups=[dict(role='lower',conditions=[dict(attribute='category',value='trousers')])]
    assert set(policy.defaults(activity(),policy.suppressed(groups)))=={'upper'}
    assert not policy.defaults(activity(),policy.suppressed(groups,True))
    assert policy.suppressed([dict(role='lower',conditions=[dict(attribute='primary_colour')])])=={}
    assert not policy.defaults(activity(),policy.suppressed([dict(role='all_selected',conditions=[dict(attribute='category')])]))
    for subtype in ('gym','weightlifting','general_exercise'):assert not policy.defaults(activity(subtype),{})


def test_retained_activity_provenance_and_unchanged_nonsports(monkeypatch):
    module=install(monkeypatch)
    for raw,expected in [("I'm going to play volleyball.",'volleyball'),("I'm going somewhere to lift weights and do cardio.",'general_exercise'),("I'm playing badminton and I need black shorts.",'badminton')]:
        document=module.language.document(raw,module.language.propose(raw));a=document['semantic_metadata']['activity_context']
        assert a['subtype']==expected
        assert all(raw[s['start']:s['end']]==s['text'] for s in a['sources'])
        assert not a['mandatory'] and a['policy_sha256']==policy.HASH
    from tests.test_shared_occasion_policy import BANK
    from app.development.mixed_wardrobe import semantic_shared_corrected as old
    for case in [r for r in BANK['paired_cases'] if r['id'].startswith('P')]:
        raw=case['assistant'];value=module.language.document(raw,module.language.propose(raw));before=old.document(raw,old.propose(raw))
        assert value['request']==before['request']
        if before['hard_intent']:
            assert value['hard_intent']['conditions']==before['hard_intent']['conditions']
            assert value['hard_intent']['spans']==before['hard_intent']['spans']
        if case['expected_context']!='activity.sports_exercise':assert value['semantic_metadata']['activity_context'] is None


def reference_fixture(category='shirt',colours=('black',),duplicate=False):
    args=setup(fixture('smart_casual'),'occasion_appearance');inventory,refs=args[1:3]
    for n,g in enumerate(inventory,1):
        g['category']=category if g['role']=='upper' else 'trousers'
        g['colours']=dict(state='observed' if colours else 'unknown',values=list(colours) if g['role']=='upper' else ['black'])
        for field in ('category','colours'):
            v=g[field];refs[f'item{n}.{field}'].update(value=v['values'] if isinstance(v,dict) else [v],state='confirmed' if not isinstance(v,dict) or colours else 'unknown')
    if duplicate:
        g=deepcopy(inventory[0]);g['id']='another-upper';inventory.append(g)
        for field in ('category','role','colours','style','pattern'):
            v=deepcopy(refs['item1.'+field]);v['garment_ids']=[g['id']];refs[f'item{len(inventory)}.{field}']=v
    return args


def selector(category='t_shirt',colour='black'):
    return dict(role='upper',category=category,reference_attributes=[dict(attribute='palette_colour',value=colour)])


@pytest.mark.parametrize('category,colours,dup,wanted',[('shirt',('black',),False,'category_mismatch'),('top',('black',),False,'unknown_category'),('t_shirt',('white',),False,'colour_mismatch'),('t_shirt',(),False,'unknown_colour'),('t_shirt',('black',),True,'multiple_matches')])
def test_precise_reference_causes_without_rebinding(category,colours,dup,wanted):
    args=reference_fixture(category,colours,dup);before=deepcopy(args)
    chosen,error,detail=references.diagnose([selector()],args[1],args[2])
    assert not chosen and error and detail['issue']==wanted and args==before
    assert all(args[2][r]['state']=='confirmed' for r in detail['evidence_refs'])
    if wanted=='category_mismatch':assert 'black shirt, but no confirmed black T-shirt' in error


def test_exact_reference_missing_member_and_same_item_colour_binding():
    args=reference_fixture('t_shirt',('white',))
    assert references.diagnose([selector('t_shirt','white')],args[1],args[2])[1:] == (None,None)
    assert references.diagnose([dict(role='outerwear',category='jacket',reference_attributes=[])],args[1],args[2])[2]['issue']=='missing_garment'
    # Black lower cannot turn the white upper into a black T-shirt.
    assert references.diagnose([selector()],args[1],args[2])[2]['issue']=='colour_mismatch'


def test_descriptor_problem_is_not_misreported_as_matching_colour_mismatch():
    args=reference_fixture('t_shirt',('black',));s=selector();s['reference_attributes'].append(dict(attribute='pattern',value='striped'))
    args[1][0]['pattern']=dict(state='observed',values=['plain']);args[2]['item1.pattern']['value']=['plain']
    assert references.diagnose([s],args[1],args[2])[2]['issue']=='unresolved_attributes'
    missing=dict(role='outerwear',category='jacket',reference_attributes=[])
    assert references.diagnose([selector(),missing],args[1],args[2])[2]['issue']=='missing_garment'


def test_category_guidance_requires_same_garment_qualified_role():
    from app.application.recommendation.shared_occasion_policy import appearance
    event=dict(context='activity.sports_exercise',role='unspecified',original_text='Volleyball',appearance_policy=appearance('activity.sports_exercise'))
    args=setup(fixture('jersey_sports_shorts'),'occasion_appearance',event);args[0]['request']['occasions'][0]['activity_context']=activity()
    args[2]['item2.role']['garment_ids']=['foreign']
    value=feedback.evaluate(*args)
    assert not any(d['dimension']=='category_preference' and d['state']=='positive' and args[1][1]['id'] in d['garment_ids'] for d in value['dimensions'])


def test_partial_reference_remains_unassessed_despite_whole_occasion_alignment(monkeypatch):
    install(monkeypatch);args=reference_fixture();request=review.interpret('Is my black T-shirt suitable for shopping?','','')
    args[0]['request']=request;before=deepcopy(args);value=feedback.evaluate(*args)
    assert args==before and 'needs clarification' in value['overall']
    assert 'Did you mean the shirt?' in value['improvement'] and not value['advice']
    assert any(c.get('reference_diagnostic',{}).get('issue')=='category_mismatch' for c in value['clarifications'])
    assert all('whole confirmed outfit only' in d['text'] for d in value['dimensions'] if d['dimension']=='occasion')


@pytest.mark.parametrize('lower',['shorts','trousers'])
def test_reviewer_soft_category_guidance_never_a_requirement(lower):
    from app.application.recommendation.shared_occasion_policy import appearance
    event=dict(context='activity.sports_exercise',role='unspecified',original_text='Playing volleyball',appearance_policy=appearance('activity.sports_exercise'))
    args=setup(fixture('jersey_sports_shorts'),'occasion_appearance',event)
    args[0]['request']['occasions'][0]['activity_context']=activity()
    g=args[1][1];g['category']=lower;args[2]['item2.category']['value']=[lower]
    before=deepcopy(args);value=feedback.evaluate(*args)
    assert args==before and value['scores'] is None
    rows=[r for r in value['dimensions'] if r['dimension']=='category_preference'];assert rows
    assert all(not r['mandatory'] for r in rows)
    if lower=='trousers':assert 'Trousers remain allowed' in value['improvement'] and value['advice'][-1]['owned_alternative'] is False
    else:assert any('confirmed shorts match' in r['text'] for r in rows)


def test_registered_api_and_reviewer_version_binding(mixed,monkeypatch,tmp_path):
    import httpx
    client,_,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_control(client,ids)
    client.base_url=httpx.URL('http://localhost');configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CATEGORY)
    r=post(client,wearer,"I'm going to play volleyball.");assert r.status_code==201,r.text
    value=r.json()['registered_wardrobe_display']['decision']['evidence_assessment']
    assert value['version']=='recommendation-evidence-assessment-1.1.0' and 'Shorts were preferred' in value['category_explanation']
    assert r.json()['score_metadata']['weights']==[dict(numerator=3,denominator=5),dict(numerator=1,denominator=5),dict(numerator=1,denominator=5)]
    base='/api/v1/outfit-reviews/clothes';photo=client.post(base+'/photos',files={'file':('control.png',image(),'image/png')},data={'permission':'true'})
    body=review_body('Is my black T-shirt suitable for shopping?','casual');body['review_request_version']=review_dispatch.CATEGORY;body['garments'][0]['colours']=dict(state='observed',values=['black'])
    r=client.post(base+'/photos/'+photo.json()['id']+'/evaluate',json=body);assert r.status_code==200,r.text
    result=r.json()['occasion_feedback'];assert result['version']==feedback.VERSION
    assert 'Did you mean the shirt?' in result['presentation']['improvement']
    assert review_dispatch.resolve(review_dispatch.MANUAL)[1]=='active-review-request-feedback-1.4.10'


def test_previous_signed_resource_identities_remain_exact():
    from app.application.recommendation.registered_archive_resources import accepts_resources
    manifest=json.loads(Path(__file__).parents[1].joinpath('app/application/recommendation/config/registered_pre_category_resources.v1.json').read_text())
    for version,saved in manifest['resources'].items():
        assert accepts_resources(saved,{},version)
        bad=deepcopy(saved);bad['grammar_sha256']='f'*64
        assert not accepts_resources(bad,{},version)


def test_identical_candidate_components_and_explicit_precedence(mixed,monkeypatch,tmp_path):
    """Exact before/after numerical comparison, no live generation/history."""
    from app.application.recommendation import registered_recommendations_v9 as old
    from app.application.recommendation import registered_recommendations_v10 as new
    from app.application.recommendation.decision_score_codec import score_to_json
    import os
    client,legacy,wearer,ids,_,_=mixed;install(monkeypatch);sports_trousers(client,ids)
    owner=legacy.catalog['owner_id'];store=new.RegisteredStore()
    with store.connection() as c:
        catalog=store.capture(c,owner,wearer);personal=store.capture_personal(c,owner,wearer,new.VERSION)
    records=[]
    for module in (old,new):
        captured=[];original=module.assessment.AssessmentRanking
        class Capture(original):
            def choose(self,*args):
                result=super().choose(*args);captured.append(self);return result
        monkeypatch.setattr(module.assessment,'AssessmentRanking',Capture)
        for raw in ["I'm going to play volleyball.","I'm going somewhere to lift weights and do cardio.","I'm going to play volleyball and I need trousers.","I'm going to play volleyball and I would prefer trousers."]:
            source=deepcopy(catalog);source['resources']=module.resources()
            decision=module.RegisteredStore.select_version(module.VERSION,source,raw,wearer,_semantic_proposal=module.language.propose(raw),_personalization=personal)
            assert decision['status']=='Selected',decision
            scores=captured[-1].scores
            records.append(dict(version=module.VERSION,raw=raw,selected=decision['selected']['key'],scores=[dict(key=k,score=json.loads(score_to_json(v))) for k,v in scores.items()]))
    # Same candidates/C/P. Only the applicable, non-overridden R changes.
    for before,after in zip(records[:4],records[4:]):
        a={tuple(tuple(x) for x in r['key']):r['score'] for r in before['scores']};b={tuple(tuple(x) for x in r['key']):r['score'] for r in after['scores']}
        assert a.keys()==b.keys()
        for key in a:
            for field in ('compatibility','preference'):assert a[key][field]==b[key][field]
            if 'need trousers' in after['raw'] or 'prefer trousers' in after['raw'] or 'weights' in after['raw']:
                assert a[key]['request_match']['summary']['value']==b[key]['request_match']['summary']['value']
                assert a[key]['total']==b[key]['total']
        if after['raw']=="I'm going to play volleyball.":
            top=ids['Control sporty top'];short=(('upper',top),('lower',ids['Control sporty shorts']));trouser=(('upper',top),('lower',ids['Control sporty trousers']))
            assert b[short]['request_match']['summary']['value']==dict(numerator=1,denominator=1)
            assert b[trouser]['request_match']['summary']['value']==dict(numerator=9,denominator=10)
        if 'need trousers' in after['raw'] or 'prefer trousers' in after['raw']:assert ('lower',ids['Control sporty trousers']) in tuple(tuple(x) for x in after['selected'])
    out=Path(os.getenv('SMART_WARDROBE_CATEGORY_REPLAY_EVIDENCE',str(tmp_path)));out.mkdir(exist_ok=True,parents=True)
    (out/'CONTROLLED_RANKING.json').write_text(json.dumps(records,indent=2),encoding='utf8')


def test_all_twenty_two_reviewer_occasions_keep_the_same_policy_and_roles(monkeypatch):
    install(monkeypatch)
    from tests.test_shared_occasion_policy import BANK
    from app.application.outfit_review import review_request_v1210 as original
    for case in [r for r in BANK['paired_cases'] if r['id'].startswith('P')]:
        raw=case['review'];before=original.interpret(raw,'','');after=review.interpret(raw,'','')
        assert not after['unresolved']
        for a,b in zip(before['occasions'],after['occasions']):
            assert a['interpretation']['context']==b['interpretation']['context']==case['expected_context']
            assert a['interpretation']['role']==b['interpretation']['role']
            assert a['interpretation']['appearance_policy']==b['interpretation']['appearance_policy']
            if case['expected_context']!='activity.sports_exercise':assert b.get('activity_context') is None


@pytest.mark.parametrize('style',['unknown','casual'])
def test_reviewer_unknown_or_casual_style_never_becomes_confirmed_sporty(style):
    from app.application.recommendation.shared_occasion_policy import appearance
    event=dict(context='activity.sports_exercise',role='unspecified',original_text='Volleyball',appearance_policy=appearance('activity.sports_exercise'))
    args=setup(fixture('jersey_sports_shorts'),'occasion_appearance',event);args[0]['request']['occasions'][0]['activity_context']=activity()
    for n,g in enumerate(args[1],1):
        g['style']=dict(state='unknown' if style=='unknown' else 'observed',values=[] if style=='unknown' else [style]);args[2][f'item{n}.style'].update(state='unknown' if style=='unknown' else 'confirmed',value=[] if style=='unknown' else [style])
    value=feedback.evaluate(*args)
    assert not any(d['dimension']=='category_preference' and d['state']=='positive' for d in value['dimensions'])
    assert not any(a.get('kind')=='optional_activity_category' for a in value['advice'])


def test_bare_activity_query_does_not_adopt_somebody_else_or_a_condition(monkeypatch):
    install(monkeypatch)
    from app.development.mixed_wardrobe import semantic_model as models
    from spacy.tokens import Doc
    doc=models.load()[0]('Is this outfit suitable for volleyball?')
    assert review.activity_purpose(doc.text,list(doc))['text']=='volleyball'
    # Controlled dependencies test the ownership gate without model execution.
    foreign=Doc(doc.vocab,words=['Is','her','outfit','suitable','for','volleyball','?'],spaces=[True]*6+[False],heads=[0,2,0,0,3,4,0],deps=['ROOT','poss','nsubj','acomp','prep','pobj','punct'],pos=['AUX','PRON','NOUN','ADJ','ADP','NOUN','PUNCT'],lemmas=['be','her','outfit','suitable','for','volleyball','?'])
    assert review.activity_purpose(foreign.text,list(foreign)) is None
    assert policy.relevance(F(3,4),[])==F(3,4)  # No structure preference for a one-piece.


@pytest.mark.skipif(__import__('os').getenv('SMART_WARDROBE_CATEGORY_BROWSER')!='true',reason='Explicit disposable actual-browser check')
def test_category_preference_actual_browser(mixed,monkeypatch,tmp_path):
    import os
    from tests.test_active_minilm_registered import run_registered_browser
    client,_,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_trousers(client,ids)
    configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CATEGORY)
    out=Path(os.environ['SMART_WARDROBE_CATEGORY_BROWSER_EVIDENCE']);out.mkdir(exist_ok=True,parents=True);(out/'CONTROL.png').write_bytes(image())
    run_registered_browser(client,wearer,module,out,'activity_category_v1',browser_config='playwright.category-preferences.config.ts')
    (out/'METHOD.json').write_text(json.dumps(dict(browser='Actual Chrome/Next and authenticated disposable API',language='Retained genuine CPU traces',inference=False,recognition=False,live_wardrobe_changed=False)))
