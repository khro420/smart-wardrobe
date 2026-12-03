"""Real disposable SQL/API signed-receipt boundaries; retained NLP only."""
import json,uuid
import pytest
from tests.test_shared_occasion_policy import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post,sports_control)
from tests.test_manual_ui_corrections import install
from app.infrastructure.persistence import history_retention as policy


def seed(c,owner,wearer,garments,n=99):
    """Labelled ordinary persisted controls, not fabricated signed receipts."""
    for index in range(n):
        key=str(uuid.uuid4());date=f'2026-01-01T00:{index//60:02d}:{index%60:02d}+00:00'
        c.execute("INSERT INTO nlp_chats VALUES(?,?,?,'Older retention control',NULL,'{}','completed',?,?)",(key,owner,wearer,date,date))
        c.execute("INSERT INTO recommendations VALUES(?,?,?,?,'assistant','available',?,NULL,1,1,0.5,0.9)",(key,owner,wearer,key,date))
        c.execute('INSERT INTO recommendation_items VALUES(?,?,?,?,?)',(key,garments[0],'upper',1,date))


def test_signed_retained_alternative_survives_parent_pruning_without_rewriting(mixed,monkeypatch):
    client,legacy,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_control(client,ids)
    monkeypatch.setenv(policy.ENV,policy.PROFILE)
    raw="I'm attending a job interview."
    first=post(client,wearer,raw);assert first.status_code==201,first.text
    root=first.json();action=root['registered_continuation']['next_action'];assert action
    second=post(client,wearer,raw,action['submission_key'],refinement=action['refinement'])
    assert second.status_code==201,second.text
    child=second.json();owner=legacy.catalog['owner_id'];store=module.RegisteredStore()
    vote=client.put('/api/v1/recommendations/'+root['id']+'/feedback',json={'wearer_profile_id':wearer,'verdict':'like'},headers={'X-Wardrobe-Profile-Id':wearer})
    assert vote.status_code==200,vote.text
    with store.connection() as c:
        original=dict(c.execute('SELECT * FROM recommendation_selection_proofs WHERE id=?',(child['id'],)).fetchone())
        before={t:[tuple(x) for x in c.execute('SELECT * FROM '+t)] for t in ('user_preferences','outfits','outfit_items','garments','media_assets')}
        # Make only the real root older than 99 ordinary controls. Child stays newest.
        # All timestamps in the signed real records themselves remain untouched.
        seed(c,owner,wearer,list(ids.values()))
        c.execute("UPDATE nlp_chats SET created_at='2025-01-01' WHERE id=?",(root['chat_id'],))
        # Retention uses chat creation time, not a signed proof field. Do not mutate
        # any retained record, its mirrors or signature to manufacture acceptance.
        c.commit();c.execute('BEGIN IMMEDIATE');assert policy.enforce(c,owner)==1;c.commit()
        assert dict(c.execute('SELECT * FROM recommendation_selection_proofs WHERE id=?',(child['id'],)).fetchone())==original
        parent=c.execute('SELECT * FROM recommendation_selection_proofs WHERE id=?',(root['id'],)).fetchone()
        assert policy.boundary(parent) and 'catalog' not in json.loads(parent['proof_json']) and 'raw' not in json.loads(parent['proof_json'])
        assert not c.execute('SELECT 1 FROM recommendation_metadata WHERE recommendation_id=?',(root['id'],)).fetchone()
        for t,rows in before.items():assert [tuple(x) for x in c.execute('SELECT * FROM '+t)]==rows
    history=client.get('/api/v1/chats/'+child['chat_id'],headers={'X-Wardrobe-Profile-Id':wearer})
    assert history.status_code==200,history.text
    assert history.json()['recommendation']['provenance']==child['provenance']
    assert client.get('/api/v1/chats/'+root['chat_id'],headers={'X-Wardrobe-Profile-Id':wearer}).status_code==404
    replay=post(client,wearer,raw,action['submission_key'],refinement=action['refinement'])
    assert replay.status_code==200,replay.text
    assert replay.json()['replayed']
    changed=post(client,wearer,'I need black trousers.',action['submission_key'],refinement=action['refinement'])
    assert changed.status_code==409,changed.text
    # An expired idempotency key cannot regenerate deleted history or run NLP.
    monkeypatch.setattr(module,'_guarded_cpu',lambda *_:pytest.fail('Expired retry attempted NLP'))
    expired=post(client,wearer,raw,root['provenance']['registered_wardrobe_selection']['receipt'])
    assert expired.status_code==410,expired.text
    with store.connection() as c:
        c.execute("UPDATE recommendation_selection_proofs SET signature='changed' WHERE id=?",(root['id'],))
    assert client.get('/api/v1/chats/'+child['chat_id'],headers={'X-Wardrobe-Profile-Id':wearer}).status_code==503


def test_completion_hook_prunes_inside_normal_api_transaction_and_retry_is_idempotent(mixed,monkeypatch):
    client,legacy,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_control(client,ids)
    monkeypatch.setenv(policy.ENV,policy.PROFILE);owner=legacy.catalog['owner_id'];store=module.RegisteredStore()
    with store.connection() as c:seed(c,owner,wearer,list(ids.values()),100)
    raw='I need black trousers.';key=uuid.uuid4().hex
    response=post(client,wearer,raw,key);assert response.status_code==201,response.text
    with store.connection() as c:
        assert c.execute('SELECT COUNT(*) '+policy.COMPLETED_HISTORY_FROM,(owner,)).fetchone()[0]==100
        assert c.execute('SELECT COUNT(*) FROM recommendations WHERE user_id=? AND status=?',(owner,policy.EXPIRED)).fetchone()[0]==1
    retry=post(client,wearer,raw,key);assert retry.status_code==200 and retry.json()['replayed'],retry.text
    with store.connection() as c:
        assert c.execute('SELECT COUNT(*) '+policy.COMPLETED_HISTORY_FROM,(owner,)).fetchone()[0]==100
        assert c.execute('SELECT COUNT(*) FROM recommendations WHERE user_id=? AND status=?',(owner,policy.EXPIRED)).fetchone()[0]==1
