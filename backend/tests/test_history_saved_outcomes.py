"""Read-only archive controls. No language models or generation are required."""
import hashlib
import json
from unittest.mock import Mock
import pytest
from app.infrastructure.persistence.chat_history_query_adapter import SqliteChatHistoryQuery
from app.application.recommendation import registered_recommendations_v4 as current
from app.development.mixed_wardrobe.core import encoded
from tests.test_recommendation_persistence import store, connect
from tests.test_chat_history import save, query

WEARER = '10000000-0000-4000-8000-000000000001'


def signed(store, version=current.VERSION):
    """An authored signed receipt over a persisted synthetic score/snapshot."""
    saved = save(store)
    with connect(store[0]) as conn:
        conn.executescript(current.RegisteredStore.proof_schema)
        conn.execute('UPDATE recommendations SET chat_id=NULL')
        conn.execute('UPDATE nlp_chats SET id=?',(saved['id'],))
        conn.execute('UPDATE recommendations SET chat_id=?',(saved['id'],))
        saved['chat_id']=saved['id']
        conn.execute("INSERT INTO wardrobe_profiles VALUES(?, 'owner','My wardrobe',1,'active','now','now')", (WEARER,))
        conn.execute('UPDATE nlp_chats SET profile_id=?', (WEARER,))
        conn.execute('UPDATE recommendations SET profile_id=?,compatibility_score=0', (WEARER,))
        from fractions import Fraction as F
        from app.domain.value_objects.recommendation_score import ComponentScore, ScoreEvidence, RecommendationScore
        from app.application.recommendation.quality_policy import FeedbackPreference, SCORE_PROFILE, POLICY_VERSION
        from app.application.recommendation.compatibility_decision_policy import CompatibilityDecisionPolicy
        from app.application.recommendation.decision_score_codec import score_to_json
        r=ComponentScore(ScoreEvidence('request',F(1),'Available'))
        p=FeedbackPreference(ScoreEvidence('preference',F(1),'Available'),feedback=None)
        absent=ComponentScore(ScoreEvidence('compatibility',None,'NotApplicable'),tuple(ScoreEvidence(n,None,'NotApplicable') for n in ('colour_coordination','style_consistency')))
        c=CompatibilityDecisionPolicy.load().apply(absent,'dress')
        score=json.loads(score_to_json(RecommendationScore(r,c,p,F(9,10),SCORE_PROFILE,POLICY_VERSION,(F(3,5),F(1,5),F(1,5)))))
        conn.execute('UPDATE recommendation_metadata SET score_json=?',(json.dumps(score),))
        conn.execute('UPDATE recommendations SET compatibility_score=0.5,total_score=0.9')
        proof = dict(version=version, record_id=saved['id'], wearer_id=WEARER, parent_id=None, ordinal=0,
            receipt='key', fingerprint=conn.execute('SELECT fingerprint FROM recommendation_submissions').fetchone()[0],
            raw='Suggest an outfit', catalog=dict(fixture=dict(owner_id='owner',profiles={WEARER:dict(row=dict(id=WEARER,user_id='owner',name='My wardrobe'))}),
                original=dict(owner_id='owner',wearer=dict(selection_origin='explicit'))),
            decision=dict(status='Selected',intent=dict(request={}),selected=dict(score=score),
                items=[dict(garment_id='garment',role='one_piece',name='Original dress',attributes=dict(category='vest_dress'),media_id='media')]))
        conn.execute('UPDATE recommendation_metadata SET provenance_json=?', (json.dumps({'registered_wardrobe_selection':proof}),))
        wire=encoded(proof)
        conn.execute('INSERT INTO recommendation_selection_proofs VALUES(?,?,?,?,?,?,?,?,?,?,?)',
            (saved['id'],'owner',WEARER,'key',proof['fingerprint'],None,0,wire.decode(),hashlib.sha256(wire).hexdigest(),current.RegisteredStore().sign(proof),saved['created_at']))
    return saved


@pytest.mark.parametrize('version',['registered-wardrobe-quality-1.0.0','registered-wardrobe-quality-1.1.0','registered-wardrobe-quality-1.2.0','registered-wardrobe-quality-1.2.1'])
def test_signed_versions_restore_without_models_or_ranking(store,monkeypatch,version):
    from app.development.mixed_wardrobe import semantic_model,core,store as engine
    saved=signed(store,version)
    for target,name in [(semantic_model,'load'),(core,'select'),(engine.Store,'verify_record')]:
        monkeypatch.setattr(target,name,Mock(side_effect=AssertionError('No historical re-execution')))
    monkeypatch.setenv('SMART_WARDROBE_RECOMMENDATION_PROFILE','disabled')
    with connect(store[0]) as c:before=list(c.iterdump())
    from app.application.chat_history.saved_history import read_signed_history
    with connect(store[0]) as c:read_signed_history(c,'owner',saved['id'],'registered_wardrobe_selection')
    value=SqliteChatHistoryQuery(store[0]).get('owner',saved['chat_id'],WEARER)
    assert value['recommendation']['history_restoration']=='signed_saved_outcome'
    assert value['recommendation']['items'][0]['name']=='Original dress'
    assert value['recommendation']['total_score']==.9
    assert 'registered_continuation' not in value['recommendation']
    with connect(store[0]) as c:assert list(c.iterdump())==before


@pytest.mark.parametrize('change',[
    "UPDATE recommendation_selection_proofs SET signature='tampered'",
    "UPDATE recommendation_selection_proofs SET proof_sha256='tampered'",
    "UPDATE recommendation_selection_proofs SET owner_id='other'",
    "UPDATE recommendation_item_snapshots SET display_json='{}'",
    "UPDATE recommendation_metadata SET score_json='{}'",
    "UPDATE recommendations SET total_score=0",
    "UPDATE nlp_chats SET extracted_entities_json='{\"changed\":true}'",
    "DELETE FROM recommendation_submissions",
])
def test_changed_archives_remain_refused(store,change):
    saved=signed(store)
    with connect(store[0]) as c:c.execute(change)
    with pytest.raises(RuntimeError):SqliteChatHistoryQuery(store[0]).get('owner',saved['chat_id'],WEARER)


def test_history_paginates_beyond_100_without_deletion(store):
    for index in range(106):save(store,'Saved question',str(index))
    q=query(store);ids=[];cursor=None;sizes=[]
    with connect(store[0]) as c:before=list(c.iterdump())
    while True:
        page=q.search('owner','',12,cursor);sizes.append(len(page['items']));ids.extend(x['chat_id'] for x in page['items'])
        assert page['total']==106
        cursor=page['next_cursor']
        if not cursor:break
    assert sizes==[12]*8+[10] and len(set(ids))==106
    with connect(store[0]) as c:assert list(c.iterdump())==before


@pytest.mark.parametrize('owner,status,expected',[('owner','available','media'),('other','available',None),('owner','archived',None)])
def test_preview_media_is_owner_bound(store,owner,status,expected):
    save(store)
    with connect(store[0]) as c:
        c.execute("INSERT INTO media_assets(id,user_id,media_type,storage_key,content_type,size_bytes,status,created_at) VALUES('media',?,'crop','private','image/png',1,?,'now')",(owner,status))
    preview=query(store).search('owner')['items'][0]['previews'][0]
    assert preview['name']=='Original dress' and preview['preferred_media_id']==expected
