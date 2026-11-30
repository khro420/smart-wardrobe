"""Candidate integration with authenticated disposable registered facts only."""
import pytest
from tests.test_semantic_appearance import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle)
from app.application.recommendation import registered_recommendations as registered
from app.development.recommender_language import meaning_dialogue
from app.development.mixed_wardrobe import semantic_model
from tests.recommender_meaning_independent_replay import BY_ID,documents


@pytest.mark.parametrize('ident',['N44','N50','N55','V02','V09','V41','S02','S14','S22','F02','F06','F07','F17','F18'])
def test_completion_candidate_hard_soft_binding_on_owned_registered_capture(mixed,monkeypatch,ident):
    import json
    from pathlib import Path
    from spacy.lang.en import English
    from spacy.tokens import Doc
    from app.development.recommender_language import evaluation
    def forbidden(*a,**kw):raise AssertionError('No further model execution authorized')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    filename=('recommender_named_attributes_retained.json' if ident.startswith('F') else
              'recommender_release_075_safety_retained.json' if ident.startswith('S') else
              'recommender_release_074_retained.json' if ident.startswith('V') else
              'recommender_completion_retained.json')
    cases={r['id']:r for r in json.loads((Path(__file__).parent/'fixtures'/filename).read_text())['cases']}
    case=cases[ident]
    ts=case['tokens'];d=Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    client,old,pid,ids,_,_=mixed;owner=old.catalog['owner_id'];monkeypatch.setenv(registered.ENV,registered.PROFILE)
    store=registered.RegisteredStore()
    with store.connection() as c:catalog=store.capture(c,owner,pid)
    assert not catalog['fixture']['garments']
    chain=[];current=ident
    while current:chain.append(cases[current]);current=cases[current]['parent']
    s=meaning_dialogue.Conversation();v=None
    for turn in reversed(chain):
        ts=turn['tokens'];source_doc=Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
        if v is None:v=s.open(turn['raw'],source_doc,evidence=turn['evidence'],owner=owner,wearer=pid,catalog=catalog)
        else:
            before=s.view(v['id']);parent_id=v['id']
            v=s.submit(parent_id,turn['raw'],source_doc,evidence=turn['evidence'],owner=owner,wearer=pid,revision=v['revision'],catalog=catalog)
            assert s.view(parent_id)==before
    measured=evaluation.evaluate(v['understanding'],case)
    assert measured['exact']
    if case['expected']['status']=='ready':
        assert v['result'] is not None
        if v['result']['selection']['selected']:assert {gid for _,gid in v['result']['selection']['selected']}<=set(ids.values())
    else:
        assert v['result'] is None
        assert not v['understanding']['selection_permitted']
    assert client.get('/api/v1/recommendations/capabilities').json()['registered_wardrobe']['grammar_version']=='hybrid-semantic-intent-1.4.3'
    with pytest.raises(ValueError):s.open(case['raw'],d,evidence=case['evidence'],owner='foreign',wearer=pid,catalog=catalog)


def test_corrected_interpreter_uses_owned_registered_capture_without_activation(mixed,monkeypatch):
    def forbidden(*a,**k):raise AssertionError('No new model inference')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    client,old,pid,ids,_,_=mixed;owner=old.catalog['owner_id'];monkeypatch.setenv(registered.ENV,registered.PROFILE)
    store=registered.RegisteredStore()
    with store.connection() as c:catalog=store.capture(c,owner,pid)
    assert catalog['fixture']['garments']==[]
    s=meaning_dialogue.Conversation();r=BY_ID['S20']
    opened=s.open(r['raw'],documents()['S20'],evidence=r['evidence'],owner=owner,wearer=pid,catalog=catalog)
    reply=BY_ID['M14']
    child=s.submit(opened['id'],reply['raw'],documents()['M14'],evidence=reply['evidence'],owner=owner,wearer=pid,revision=opened['revision'],catalog=catalog)
    assert child['understanding']['selection_permitted']
    for value in (opened,child):
        assert value['result'] is not None
        if value['result']['selection']['selected']:assert {gid for _,gid in value['result']['selection']['selected']}<=set(ids.values())
    assert s.view(opened['id'])==opened
    with pytest.raises(ValueError):s.submit(opened['id'],reply['raw'],documents()['M14'],evidence=reply['evidence'],owner='foreign',wearer=pid,revision=opened['revision'],catalog=catalog)
    assert client.get('/api/v1/recommendations/capabilities').json()['registered_wardrobe']['grammar_version']=='hybrid-semantic-intent-1.4.3'
    saved=client.headers.pop('Authorization')
    assert client.get('/api/v1/recommendations/capabilities').status_code==401
    client.headers['Authorization']=saved


def test_recent_reference_and_revision_execute_on_disposable_owned_registered_rows(mixed,monkeypatch):
    from tests.test_recommender_meaning import synthetic
    from app.development.recommender_language import evaluation
    def forbidden(*a,**k):raise AssertionError('No additional model execution')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    client,old,pid,ids,_,_=mixed;owner=old.catalog['owner_id']
    monkeypatch.setenv(registered.ENV,registered.PROFILE)
    store=registered.RegisteredStore()
    with store.connection() as c:catalog=store.capture(c,owner,pid)
    s=meaning_dialogue.Conversation();r=BY_ID['S20']
    root=s.open(r['raw'],documents()['S20'],evidence=r['evidence'],owner=owner,wearer=pid,catalog=catalog)
    d=synthetic(['the','trousers','must','be','plain'],[1,3,3,3,3],['det','nsubj','aux','ROOT','acomp'],['DET','NOUN','AUX','AUX','ADJ'])
    middle=s.submit(root['id'],d.text,d,evidence=None,owner=owner,wearer=pid,revision=root['revision'],catalog=catalog)
    middle_before=s.view(middle['id'])
    d=synthetic(['make','them','navy','instead'],[0,0,0,0],['ROOT','dobj','acomp','advmod'],['VERB','PRON','ADJ','ADV'])
    child=s.submit(middle['id'],d.text,d,evidence=None,owner=owner,wearer=pid,revision=middle['revision'],catalog=catalog)
    assert child['understanding']['selection_permitted'],child
    assert child['operation']=='replace_required_axis'
    conditions=[p for g in evaluation.conditions(child['understanding']) for p in g['conditions']]
    assert any(p['values']==['navy'] for p in conditions) and any(p['values']==['plain'] for p in conditions)
    for view in (root,middle,child):
        assert view['result'] is not None and view['result']['research_only']
        if view['result']['selection']['selected']:assert {gid for _,gid in view['result']['selection']['selected']}<=set(ids.values())
    assert s.view(root['id'])==root and s.view(middle['id'])==middle_before
    assert client.get('/api/v1/recommendations/capabilities').json()['registered_wardrobe']['grammar_version']=='hybrid-semantic-intent-1.4.3'


def test_explicit_context_selection_uses_authorized_registered_facts_without_activation(mixed,monkeypatch):
    from tests.recommender_meaning_conversation_replay import BY_ID as latest,documents as latest_documents
    def forbidden(*a,**k):raise AssertionError('No new model execution')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    client,old,pid,ids,_,_=mixed;owner=old.catalog['owner_id'];monkeypatch.setenv(registered.ENV,registered.PROFILE)
    store=registered.RegisteredStore()
    with store.connection() as c:catalog=store.capture(c,owner,pid)
    assert not catalog['fixture']['garments']
    r=latest['T16'];s=meaning_dialogue.Conversation()
    p=s.open(r['raw'],latest_documents()['T16'],evidence=r['evidence'],owner=owner,wearer=pid,catalog=catalog)
    assert p['result'] is None
    child=s.confirm_context(p['id'],'professional.office_day',owner=owner,wearer=pid,revision=p['revision'],catalog=catalog)
    assert child['understanding']['selection_permitted'] and child['result'] is not None
    assert child['understanding']['context_resolution']['owner']==owner
    if child['result']['selection']['selected']:assert {gid for _,gid in child['result']['selection']['selected']}<=set(ids.values())
    assert s.view(p['id'])==p
    assert client.get('/api/v1/recommendations/capabilities').json()['registered_wardrobe']['grammar_version']=='hybrid-semantic-intent-1.4.3'
