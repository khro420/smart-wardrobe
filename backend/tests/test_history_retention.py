"""Disposable SQL controls; no live data, models or human-validation claims."""
from pathlib import Path
import concurrent.futures,json,sqlite3,threading,uuid
import pytest
from app.infrastructure.persistence import history_retention as policy
from app.infrastructure.persistence.postgresql_repository import SCHEMA
from app.infrastructure.persistence.recommendation_migrations import migrate_recommendations
from app.infrastructure.persistence.chat_history_query_adapter import SqliteChatHistoryQuery


def uid(value):return str(uuid.uuid5(uuid.NAMESPACE_URL,value))


def connect(path):
    c=sqlite3.connect(path,timeout=15);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');return c


def account(c,owner):
    c.execute("INSERT INTO users VALUES(?,?,?,'Control account','active','2026-01-01','2026-01-01')",(owner,owner+'@control.invalid','not-a-login'))
    for n in (1,2):
        wearer=uid(owner+'wearer'+str(n))
        c.execute("INSERT INTO wardrobe_profiles VALUES(?,?,?,?,'active','2026-01-01','2026-01-01')",(wearer,owner,'Control wearer',int(n==1)))
    for role,category in [('upper','shirt'),('lower','trousers')]:
        c.execute("INSERT INTO garments(id,user_id,preferred_media_id,name,category,attributes_json,status,created_at,updated_at) VALUES(?,?,?,'Control garment',?,'{}','available','2026-01-01','2026-01-01')",(uid(owner+role),owner,uid(owner+'media'),category))


def insert(c,owner,n,profile=1,when=None):
    identifier=uid(owner+'history'+str(n));wearer=uid(owner+'wearer'+str(profile));date=when or f'2026-11-01T00:{n//60:02d}:{n%60:02d}+00:00'
    c.execute("INSERT INTO nlp_chats VALUES(?,?,?,?,'outfit_recommendation','{}','completed',?,?)",(identifier,owner,wearer,'Control request '+str(n),date,date))
    c.execute("INSERT INTO recommendations VALUES(?,?,?,?, 'assistant','available',?,NULL,1,1,0.5,0.9)",(identifier,owner,wearer,identifier,date))
    for i,role in enumerate(('upper','lower'),1):
        c.execute('INSERT INTO recommendation_items VALUES(?,?,?,?,?)',(identifier,uid(owner+role),role,i,date))
        c.execute('INSERT INTO recommendation_item_snapshots VALUES(?,?,?)',(identifier,uid(owner+role),'{}'))
    c.execute("INSERT INTO recommendation_metadata VALUES(?,'{}',NULL)",(identifier,))
    c.execute("INSERT INTO recommendation_submissions VALUES(?,'assistant',?,?,?)",(owner,'receipt'+str(n),'fingerprint'+str(n),identifier))
    return identifier


def count(c,owner):return c.execute('SELECT COUNT(*) '+policy.COMPLETED_HISTORY_FROM,(owner,)).fetchone()[0]


@pytest.fixture
def database(tmp_path,monkeypatch):
    monkeypatch.setenv(policy.ENV,policy.PROFILE)
    path=tmp_path/'retention.sqlite';c=connect(path);c.executescript(SCHEMA);c.commit();migrate_recommendations(c);policy.schema(c)
    account(c,'a');account(c,'b');c.commit();c.close();return path


@pytest.mark.parametrize('before,expected_removed',[(0,0),(99,0),(100,1),(150,51)])
def test_completion_keeps_newest_account_limit(database,before,expected_removed):
    c=connect(database)
    ids=[insert(c,'a',n) for n in range(before)];c.commit();c.execute('BEGIN IMMEDIATE')
    newest=insert(c,'a',before);removed=policy.enforce(c,'a');c.commit()
    assert removed==expected_removed and count(c,'a')==min(before+1,100)
    assert c.execute('SELECT 1 FROM nlp_chats WHERE id=?',(newest,)).fetchone()
    for identifier in ids[:expected_removed]:
        assert not c.execute('SELECT 1 FROM nlp_chats WHERE id=?',(identifier,)).fetchone()
        assert policy.expired(c,'a',identifier)
        assert not c.execute('SELECT 1 FROM recommendation_metadata WHERE recommendation_id=?',(identifier,)).fetchone()
    c.close()


def test_reconcile_150_existing_records_is_idempotent_across_restart(database):
    c=connect(database);ids=[insert(c,'a',n) for n in range(150)];c.commit();c.execute('BEGIN IMMEDIATE')
    assert policy.reconcile(c)=={'a':50};c.commit();c.close()
    c=connect(database);c.execute('BEGIN IMMEDIATE');assert policy.reconcile(c)=={};c.commit()
    assert count(c,'a')==100 and all(not c.execute('SELECT 1 FROM nlp_chats WHERE id=?',(rid,)).fetchone() for rid in ids[:50])
    c.close()


def test_account_scope_across_wearers_never_prunes_another_user(database):
    c=connect(database)
    for n in range(101):insert(c,'a',n,profile=n%2+1)
    for n in range(110):insert(c,'b',n)
    c.commit();c.execute('BEGIN IMMEDIATE');assert policy.enforce(c,'a')==1;c.commit()
    assert count(c,'a')==100 and count(c,'b')==110
    assert c.execute("SELECT COUNT(DISTINCT profile_id) FROM nlp_chats WHERE user_id='a'").fetchone()[0]==2
    c.close()


def test_failed_and_incomplete_requests_do_not_count(database):
    c=connect(database)
    for n in range(99):insert(c,'a',n)
    for state in ('failed','in_progress'):
        c.execute("INSERT INTO nlp_chats VALUES(?,'a',?,'Not completed',NULL,NULL,?,'2026-01-01',NULL)",(uid(state),uid('awearer1'),state))
    c.commit();c.execute('BEGIN IMMEDIATE');assert policy.enforce(c,'a')==0;c.commit()
    assert count(c,'a')==99 and c.execute("SELECT COUNT(*) FROM nlp_chats WHERE user_id='a'").fetchone()[0]==101;c.close()


def test_duplicate_submission_rolls_back_without_extra_pruning(database):
    c=connect(database)
    for n in range(100):insert(c,'a',n)
    c.commit()
    with pytest.raises(sqlite3.IntegrityError):
        with c:
            c.execute('BEGIN IMMEDIATE');insert(c,'a',0);policy.enforce(c,'a')
    assert count(c,'a')==100;c.close()


def test_failure_after_pruning_rolls_back_insertion_and_all_deletions(database):
    c=connect(database);ids=[insert(c,'a',n) for n in range(100)];c.commit()
    with pytest.raises(RuntimeError):
        with c:
            c.execute('BEGIN IMMEDIATE');new=insert(c,'a',100);assert policy.enforce(c,'a')==1
            raise RuntimeError('Controlled failure before commit')
    assert count(c,'a')==100
    assert c.execute('SELECT 1 FROM nlp_chats WHERE id=?',(ids[0],)).fetchone()
    assert not c.execute('SELECT 1 FROM recommendations WHERE id=?',(new,)).fetchone();c.close()


def test_concurrent_completions_are_serialized_inside_sqlite_transaction(database):
    c=connect(database)
    for n in range(100):insert(c,'a',n)
    c.commit();c.close();barrier=threading.Barrier(2)
    def finish(n):
        c=connect(database);barrier.wait()
        try:
            with c:c.execute('BEGIN IMMEDIATE');insert(c,'a',n);return policy.enforce(c,'a')
        finally:c.close()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:assert list(pool.map(finish,(100,101)))==[1,1]
    c=connect(database);assert count(c,'a')==100
    assert all(c.execute('SELECT 1 FROM nlp_chats WHERE id=?',(uid('ahistory'+str(n)),)).fetchone() for n in (100,101));c.close()


def test_identical_creation_timestamps_use_stable_identifier_order(database):
    c=connect(database);ids=[insert(c,'a',n,when='2026-01-01T00:00:00+00:00') for n in range(102)];c.commit();c.execute('BEGIN IMMEDIATE')
    assert policy.enforce(c,'a')==2;c.commit()
    assert {r[0] for r in c.execute("SELECT id FROM recommendations WHERE status=?",(policy.EXPIRED,))}==set(sorted(ids)[:2]);c.close()


def test_search_pagination_deleted_links_and_retained_payload_integrity(database):
    c=connect(database);ids=[insert(c,'a',n) for n in range(105)];c.commit()
    snapshots=[tuple(r) for r in c.execute('SELECT * FROM recommendation_metadata WHERE recommendation_id=?',(ids[-1],))]
    c.execute('BEGIN IMMEDIATE');assert policy.enforce(c,'a')==5;c.commit()
    assert [tuple(r) for r in c.execute('SELECT * FROM recommendation_metadata WHERE recommendation_id=?',(ids[-1],))]==snapshots
    c.close();query=SqliteChatHistoryQuery(database);wearer=uid('awearer1');page=query.search('a',limit=12,profile_id=wearer)
    assert page['total']==100 and len(page['items'])==12
    visited=[]
    while True:
        visited.extend(i['chat_id'] for i in page['items'])
        if not page['next_cursor']:break
        page=query.search('a',limit=12,cursor=page['next_cursor'],profile_id=wearer)
    assert len(visited)==len(set(visited))==100
    assert query.search('a',search='Control request 0',profile_id=wearer)['total']==0
    with pytest.raises(LookupError):query.get('a',ids[0],profile_id=wearer)


def test_outfits_feedback_garments_media_and_diversity_survive(database):
    c=connect(database);ids=[insert(c,'a',n) for n in range(101)]
    c.execute("INSERT INTO outfits VALUES('saved','a',?,'Saved outfit','Independent saved outfit','recommended','available',0,'now','now')",(uid('awearer1'),))
    c.execute("INSERT INTO outfit_items VALUES('saved',?,'upper',1)",(uid('aupper'),))
    c.execute("INSERT INTO user_preferences VALUES('like','a',?,'exact_outfit_feedback',?,0,'control',1,'now','now')",(uid('awearer1'),json.dumps({'outfit':[uid('aupper'),uid('alower')],'source_recommendation_id':ids[0]})))
    c.commit();before={t:[tuple(r) for r in c.execute('SELECT * FROM '+t)] for t in ('outfits','outfit_items','user_preferences','garments','media_assets')}
    recent=policy.recent(c,'a',uid('awearer1'));c.execute('BEGIN IMMEDIATE');policy.enforce(c,'a');c.commit()
    for table,rows in before.items():assert [tuple(r) for r in c.execute('SELECT * FROM '+table)]==rows
    assert policy.recent(c,'a',uid('awearer1'))==recent
    assert len(policy.recent(c,'a',uid('awearer1')))==10;c.close()


def test_old_wearer_diversity_window_survives_account_pruning(database):
    c=connect(database)
    for n in range(10):insert(c,'a',n,profile=1)
    for n in range(10,111):insert(c,'a',n,profile=2)
    c.commit();old=policy.recent(c,'a',uid('awearer1'));c.execute('BEGIN IMMEDIATE');assert policy.enforce(c,'a')==11;c.commit()
    assert policy.recent(c,'a',uid('awearer1'))==old
    assert c.execute("SELECT COUNT(*) FROM nlp_chats WHERE profile_id=?",(uid('awearer1'),)).fetchone()[0]==0;c.close()


def test_retention_requires_transaction_and_can_be_disabled(database,monkeypatch):
    c=connect(database)
    with pytest.raises(RuntimeError):policy.enforce(c,'a')
    monkeypatch.setenv(policy.ENV,'disabled');assert policy.enforce(c,'a')==0
    monkeypatch.setenv(policy.ENV,'unknown')
    with pytest.raises(ValueError):policy.enforce(c,'a')
    c.close()


def test_inflight_visualisation_is_not_invalidated_and_completed_references_survive(database):
    c=connect(database);ids=[insert(c,'a',n) for n in range(101)]
    c.execute("INSERT INTO visualisations(id,user_id,profile_id,recommendation_id,source_type,person_image_id,status,created_at,updated_at) VALUES('visual','a',?,?,'recommendation','person','processing','now','now')",(uid('awearer1'),ids[0]))
    c.commit()
    with pytest.raises(RuntimeError,match='HistoryRetentionDeferredForActiveVisualisation'):
        with c:c.execute('BEGIN IMMEDIATE');policy.enforce(c,'a')
    assert count(c,'a')==101 and c.execute("SELECT status FROM visualisations WHERE id='visual'").fetchone()[0]=='processing'
    c.execute("UPDATE visualisations SET status='completed' WHERE id='visual'");c.commit()
    items=[tuple(r) for r in c.execute('SELECT * FROM recommendation_items WHERE recommendation_id=?',(ids[0],))]
    c.execute('BEGIN IMMEDIATE');assert policy.enforce(c,'a')==1;c.commit()
    assert [tuple(r) for r in c.execute('SELECT * FROM recommendation_items WHERE recommendation_id=?',(ids[0],))]==items
    assert c.execute("SELECT recommendation_id FROM visualisations WHERE id='visual'").fetchone()[0]==ids[0]
    assert count(c,'a')==100;c.close()


def test_retention_uses_the_original_signed_receipt_unicode_canonicalization():
    from app.development.mixed_wardrobe.core import encoded,digest
    value=dict(raw='Caf\u00e9 outfit',catalog=dict(name='\u84dd\u8272 shirt'))
    assert policy.encoded(value)==encoded(value) and policy.digest(value)==digest(value)
    with pytest.raises(ValueError):policy.encoded(dict(value=float('nan')))
