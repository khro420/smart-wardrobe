"""New language/selection code on authenticated disposable registered sources.

Wardrobe processing is mocked. This is integration evidence, not fashion accuracy.
"""
import pytest
from tests.test_semantic_appearance import (mixed,bank,composition_boundary,category_api,
    language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,
    automatic_api,everyday_api,release,lifecycle)
from tests.recommender_comparison_replay import BANK,run,documents
from app.development.recommender_language import next_candidate,soft_selection,turn_execution
from app.application.recommendation import registered_recommendations as registered
from app.development.mixed_wardrobe import semantic_model

def test_registered_capture_and_real_auth_preserve_source_scope(mixed,monkeypatch):
    def forbidden(*args):raise AssertionError('No additional NLP/model inference')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    client,old,pid,ids,_,_=mixed;owner=old.catalog['owner_id']
    monkeypatch.setenv(registered.ENV,registered.PROFILE)
    store=registered.RegisteredStore()
    with store.connection() as c:catalog=store.capture(c,owner,pid)
    assert catalog['fixture']['garments']==[]
    row=next(r for r in BANK['cases'] if r['id']=='V47');d=run(row,next_candidate)
    result=soft_selection.select(catalog,d,pid,d['soft_wishes'])
    assert result['hard_status']=='Selected'
    assert {g for _,g in result['selection']['selected']}<=set(ids.values())
    start=turn_execution.start(catalog,d,pid,parent_id='disposable-parent')
    follow=next(r for r in BANK['cases'] if r['id']=='V49')
    child=turn_execution.turn(catalog,start['state'],follow['raw'],documents()['V49'],owner=owner,wearer=pid,parent_id='disposable-parent')
    if child['result']['selection']['selected']:
        assert {g for _,g in child['result']['selection']['selected']}<=set(ids.values())
        assert child['result']['selection']['selected']!=start['result']['selection']['selected']
    assert child['publication']=='withheld'
    # The normal active route remains unchanged; experimental IR is not an API
    # payload and cannot select a new production profile.
    caps=client.get('/api/v1/recommendations/capabilities')
    assert caps.status_code==200
    assert caps.json()['registered_wardrobe']['grammar_version']=='hybrid-semantic-intent-1.4.3'
    headers=dict(client.headers);client.headers.pop('Authorization',None)
    assert client.get('/api/v1/recommendations/capabilities').status_code==401
    client.headers.update(headers)
    with pytest.raises(ValueError):turn_execution.turn(catalog,start['state'],follow['raw'],documents()['V49'],owner='foreign',wearer=pid,parent_id='disposable-parent')

def test_model_assisted_semantics_and_multiple_wishes_use_only_registered_garments(mixed,monkeypatch):
    from tests.test_recommender_semantic_authority_replay import read,row,docs
    from app.development.recommender_language import verified_turn
    def forbidden(*args):raise AssertionError('No additional approved inference')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    client,old,pid,ids,_,_=mixed;owner=old.catalog['owner_id']
    monkeypatch.setenv(registered.ENV,registered.PROFILE)
    store=registered.RegisteredStore()
    with store.connection() as c:catalog=store.capture(c,owner,pid)
    assert catalog['fixture']['garments']==[]
    for ident in ('M02','M33','M35'):
        document=read(ident)
        selected=soft_selection.select(catalog,document,pid,document['soft_wishes'])
        key=selected['selection']['selected']
        if key:assert {gid for _,gid in key}<=set(ids.values())
        assert selected['publication']=='withheld'
    start=turn_execution.start(catalog,read('M35'),pid,parent_id='owned-parent')
    follow=row('M49')
    result=verified_turn.turn(catalog,start['state'],follow['raw'],docs()['M49'],owner=owner,wearer=pid,parent_id='owned-parent',evidence=follow['model_evidence'])
    if result['result']['selection']['selected']:assert {gid for _,gid in result['result']['selection']['selected']}<=set(ids.values())
    assert len(result['state']['document']['soft_wishes'])==2
    with pytest.raises(ValueError):verified_turn.turn(catalog,start['state'],follow['raw'],docs()['M49'],owner='foreign',wearer=pid,parent_id='owned-parent')
    assert client.get('/api/v1/recommendations/capabilities').json()['registered_wardrobe']['grammar_version']=='hybrid-semantic-intent-1.4.3'

def test_partial_clarification_uses_authenticated_registered_capture(mixed,monkeypatch):
    from tests.test_recommender_semantic_authority_replay import row,docs
    from tests.test_recommender_partial import answer_doc,evidence
    from app.development.recommender_language import partial
    monkeypatch.setattr(semantic_model,'load',lambda:(_ for _ in ()).throw(AssertionError('No model execution')))
    client,old,pid,ids,_,_=mixed;owner=old.catalog['owner_id']
    monkeypatch.setenv(registered.ENV,registered.PROFILE)
    store=registered.RegisteredStore()
    with store.connection() as c:catalog=store.capture(c,owner,pid)
    r=row('M06');sessions=partial.Conversation()
    opened=sessions.open(r['raw'],docs()['M06'],evidence=r['model_evidence'],owner=owner,wearer=pid,catalog=catalog)
    with pytest.raises(ValueError):sessions.execute(opened['id'],owner='foreign',wearer=pid,revision=opened['revision'],catalog=catalog)
    d=answer_doc();ready=sessions.answer(opened['id'],d.text,d,evidence=evidence(d.text,d,'academic.presentation','presenter'),owner=owner,wearer=pid,revision=opened['revision'],catalog=catalog)
    result=sessions.execute(ready['id'],owner=owner,wearer=pid,revision=ready['revision'],catalog=catalog)
    if result['selection']['selected']:assert {gid for _,gid in result['selection']['selected']}<=set(ids.values())
    assert result['publication']=='withheld'
    assert client.get('/api/v1/recommendations/capabilities').status_code==200
