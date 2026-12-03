"""Account FIFO history payload retention, within the completing write transaction.

Minimal submission tombstones preserve idempotency. Signed lineage capsules and
the existing ten-recommendation diversity window are independent information,
not hidden restorable history. No garment, image, outfit or preference is deleted.
"""
import hashlib,hmac,json,os
from app.application.chat_history.eligibility import COMPLETED_HISTORY_FROM

LIMIT=100
PROFILE='account_completed_100_v1'
ENV='SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION'
VERSION='recommendation-history-retention-1.0.0'
CAPSULE='retained-recommendation-lineage-1.0.0'
TABLES={'recommendation_selection_proofs':'registered_wardrobe_selection',
        'phase2nd_mixed_proofs':'phase2nd_mixed_selection','phase2nd_proofs':'phase2nd_fixture_selection'}
EXPIRED='history_expired'


def enabled():
    value=os.getenv(ENV,'disabled')
    if value not in ('disabled',PROFILE):raise ValueError('Unknown history retention policy')
    return value==PROFILE


def capabilities():
    return dict(version=VERSION,enabled=enabled(),maximum=LIMIT,scope='authenticated_account',
                entity='completed_recommendation_conversation',order='created_at_asc_id_asc',
                permanent=True,read_actions_renew_age=False)


def encoded(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf8')
def digest(value):return hashlib.sha256(encoded(value)).hexdigest()


def seal(value,purpose):
    from app.infrastructure.security import TOKEN_SECRET
    return hmac.new(TOKEN_SECRET.encode(),purpose.encode()+b'\0'+encoded(value),hashlib.sha256).hexdigest()


def schema(c):
    c.execute('CREATE INDEX IF NOT EXISTS history_account_fifo ON nlp_chats(user_id,status,created_at,id)')
    c.execute('CREATE INDEX IF NOT EXISTS history_rec_chat_owner ON recommendations(chat_id,user_id,status)')
    c.execute('''CREATE TABLE IF NOT EXISTS recommendation_recent_retention_v1(
        owner_id TEXT NOT NULL REFERENCES users(id),wearer_id TEXT NOT NULL REFERENCES wardrobe_profiles(id),
        recommendation_id TEXT NOT NULL,created_at TEXT NOT NULL,outfit_json TEXT NOT NULL,signature TEXT NOT NULL,
        PRIMARY KEY(owner_id,wearer_id,recommendation_id))''')


def table_exists(c,table):
    return bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone())


def expired(c,owner,identifier):
    return bool(c.execute('SELECT 1 FROM recommendations WHERE id=? AND user_id=? AND status=?',
                         (identifier,owner,EXPIRED)).fetchone())


def recent(c,owner,wearer):
    """Same ordering, exclusions, scope and ten-outfit window as before pruning."""
    entries={}
    if table_exists(c,'recommendation_recent_retention_v1'):
        for row in c.execute('SELECT * FROM recommendation_recent_retention_v1 WHERE owner_id=? AND wearer_id=?',(owner,wearer)):
            item=dict(id=row['recommendation_id'],outfit=json.loads(row['outfit_json']),created_at=row['created_at'])
            if not hmac.compare_digest(row['signature'],seal(dict(owner=owner,wearer=wearer,**item),'history-recent-v1')):
                raise ValueError('Changed retained diversity evidence')
            entries[item['id']]=item
    for row in c.execute("""SELECT r.id,r.created_at FROM recommendations r
        JOIN nlp_chats n ON r.chat_id=n.id AND n.user_id=r.user_id AND n.profile_id=r.profile_id
        WHERE r.user_id=? AND r.profile_id=? AND r.recommendation_type='assistant'
        AND r.status IN ('available','saved') AND n.status='completed'
        AND NOT EXISTS(SELECT 1 FROM recommendation_metadata m WHERE m.recommendation_id=r.id
          AND CASE WHEN json_valid(m.provenance_json) THEN json_type(m.provenance_json,'$.phase2nd_mixed_selection') IS NOT NULL
            OR json_type(m.provenance_json,'$.phase2nd_fixture_selection') IS NOT NULL ELSE 1 END)
        ORDER BY r.created_at DESC,r.id DESC LIMIT 10""",(owner,wearer)):
        key=[list(x) for x in c.execute('SELECT garment_role,garment_id FROM recommendation_items WHERE recommendation_id=? ORDER BY item_order',(row['id'],))]
        if tuple(x[0] for x in key) in (('upper','lower'),('upper','lower','outerwear'),('one_piece',),('one_piece','outerwear')):
            entries[row['id']]=dict(id=row['id'],outfit=key,created_at=row['created_at'])
    return sorted(entries.values(),key=lambda x:(x['created_at'],x['id']),reverse=True)[:10]


def _preserve_recent(c,owner,wearer):
    items=recent(c,owner,wearer)
    c.execute('DELETE FROM recommendation_recent_retention_v1 WHERE owner_id=? AND wearer_id=?',(owner,wearer))
    for item in items:
        c.execute('INSERT INTO recommendation_recent_retention_v1 VALUES(?,?,?,?,?,?)',
          (owner,wearer,item['id'],item['created_at'],encoded(item['outfit']).decode(),
           seal(dict(owner=owner,wearer=wearer,**item),'history-recent-v1')))


def make_boundary(c,row,namespace):
    from app.application.chat_history.saved_history import stored_receipt_signature
    proof=json.loads(row['proof_json'])
    if (digest(proof)!=row['proof_sha256'] or not hmac.compare_digest(stored_receipt_signature(c,row['owner_id'],namespace,proof),row['signature'])
            or proof['record_id']!=row['id'] or any(proof[k]!=row[k] for k in ('wearer_id','parent_id','ordinal','receipt','fingerprint'))):
        raise ValueError('Cannot preserve an unverified lineage boundary')
    registered=namespace=='registered_wardrobe_selection'
    base=proof['decision']['selected']['key']
    if not registered:base=[x for x in base if x[0]!='outerwear']
    if proof['ordinal']:floor=proof['floor']
    elif registered:floor='0'
    else:
        from app.application.recommendation.decision_score_codec import score_from_json
        floor=str(score_from_json(json.dumps(proof['decision']['selected']['score'])).request_match.contribution)
    return dict(version=CAPSULE,namespace=namespace,owner_id=row['owner_id'],record_id=row['id'],wearer_id=row['wearer_id'],
        source_proof_sha256=row['proof_sha256'],source_signature=row['signature'],original_version=proof['version'],
        raw_sha256=digest(proof['raw']),catalog_sha256=digest(proof['catalog']),personalization_sha256=digest(proof.get('personalization')),
        ordinal=proof['ordinal'],next_seen=proof['seen']+[base],next_floor=floor,
        optional=bool(proof['decision']['intent']['optional']),receipt=row['receipt'],fingerprint=row['fingerprint'])


def boundary(row):
    try:return json.loads(row['proof_json']).get('version')==CAPSULE
    except (ValueError,TypeError):return False


def verify_boundary(row,child,owner,namespace):
    value=json.loads(row['proof_json'])
    if (value.get('version')!=CAPSULE or value['namespace']!=namespace or value['owner_id']!=owner or row['owner_id']!=owner
            or value['record_id']!=row['id'] or value['wearer_id']!=row['wearer_id'] or value['ordinal']!=row['ordinal']
            or value['receipt']!=row['receipt'] or value['fingerprint']!=row['fingerprint'] or row['parent_id'] is not None
            or digest(value)!=row['proof_sha256'] or not hmac.compare_digest(seal(value,'history-lineage-v1'),row['signature'])
            or value['record_id']!=child['parent_id'] or value['wearer_id']!=child['wearer_id']
            or value['original_version']!=child['version'] or value['raw_sha256']!=digest(child['raw'])
            or value['catalog_sha256']!=digest(child['catalog']) or value['personalization_sha256']!=digest(child.get('personalization'))
            or value['optional'] or value['ordinal']+1!=child['ordinal'] or child['seen']!=value['next_seen'] or child['floor']!=value['next_floor']):
        raise ValueError('Changed or foreign retained lineage boundary')
    return value


def enforce(c,owner,*,force=False):
    if not force and not enabled():return 0
    if not c.in_transaction:raise RuntimeError('History retention requires the completing write transaction')
    count=c.execute('SELECT COUNT(*) '+COMPLETED_HISTORY_FROM,(owner,)).fetchone()[0]
    excess=max(0,count-LIMIT)
    if not excess:return 0
    schema(c)
    c.execute('CREATE TEMP TABLE IF NOT EXISTS history_prune_ids(chat_id TEXT PRIMARY KEY,recommendation_id TEXT UNIQUE)')
    c.execute('DELETE FROM history_prune_ids')
    c.execute('INSERT INTO history_prune_ids SELECT c.id,r.id '+COMPLETED_HISTORY_FROM+
              ' ORDER BY c.created_at ASC,c.id ASC LIMIT ?',(owner,excess))
    # An in-flight visualisation still independently revalidates its source.
    # Do not invalidate that operation or exempt its chat from the FIFO limit:
    # fail this completing transaction atomically until the operation finishes.
    if c.execute("SELECT 1 FROM visualisations v JOIN history_prune_ids p ON p.recommendation_id=v.recommendation_id WHERE v.status IN ('queued','processing') LIMIT 1").fetchone():
        raise RuntimeError('HistoryRetentionDeferredForActiveVisualisation')
    for row in c.execute('SELECT DISTINCT c.profile_id FROM nlp_chats c JOIN history_prune_ids p ON p.chat_id=c.id WHERE c.user_id=?',(owner,)).fetchall():
        if row[0] is not None:_preserve_recent(c,owner,row[0])
    # Keep only minimal, independently authenticated direct-parent boundaries.
    # Retained receipts and their signatures are never rewritten.
    for table,namespace in TABLES.items():
        if not table_exists(c,table):continue
        for row in c.execute(f'SELECT * FROM {table} WHERE owner_id=? AND id IN(SELECT recommendation_id FROM history_prune_ids)',(owner,)):
            children=c.execute(f'SELECT owner_id FROM {table} WHERE parent_id=? AND id NOT IN(SELECT recommendation_id FROM history_prune_ids)',(row['id'],)).fetchall()
            if any(r['owner_id']!=owner for r in children):raise ValueError('Foreign history lineage')
            if children:
                value=make_boundary(c,row,namespace)
                c.execute(f'UPDATE {table} SET parent_id=NULL,proof_json=?,proof_sha256=?,signature=? WHERE id=? AND owner_id=?',
                          (encoded(value).decode(),digest(value),seal(value,'history-lineage-v1'),row['id'],owner))
            else:c.execute(f'UPDATE {table} SET parent_id=NULL WHERE id=? AND owner_id=?',(row['id'],owner))
        c.execute(f'DELETE FROM {table} WHERE owner_id=? AND id IN(SELECT recommendation_id FROM history_prune_ids) AND NOT EXISTS(SELECT 1 FROM {table} child WHERE child.parent_id={table}.id)',(owner,))
        c.execute(f"DELETE FROM {table} WHERE owner_id=? AND CASE WHEN json_valid(proof_json) THEN json_extract(proof_json,'$.version') END=? AND NOT EXISTS(SELECT 1 FROM {table} child WHERE child.parent_id={table}.id)", (owner,CAPSULE))
    # Independent idempotency receipts, visualisation references and saved
    # outfits keep their IDs; the request, full receipt and snapshot payload go.
    for table in ('recommendation_item_snapshots','recommendation_metadata'):
        c.execute(f'DELETE FROM {table} WHERE recommendation_id IN(SELECT recommendation_id FROM history_prune_ids)')
    c.execute('''DELETE FROM recommendation_items WHERE recommendation_id IN(SELECT recommendation_id FROM history_prune_ids)
                 AND NOT EXISTS(SELECT 1 FROM visualisations v WHERE v.recommendation_id=recommendation_items.recommendation_id)''')
    c.execute('''UPDATE recommendations SET status=?,chat_id=NULL,request_match_score=NULL,compatibility_score=NULL,preference_score=NULL,total_score=NULL
                 WHERE user_id=? AND id IN(SELECT recommendation_id FROM history_prune_ids)''',(EXPIRED,owner))
    c.execute('DELETE FROM nlp_chats WHERE user_id=? AND id IN(SELECT chat_id FROM history_prune_ids)',(owner,))
    c.execute('DELETE FROM history_prune_ids')
    return excess


def reconcile(c):
    """Explicit activation/startup reconciliation, idempotent and account-scoped."""
    if not enabled():return {}
    if not c.in_transaction:raise RuntimeError('Reconciliation requires BEGIN IMMEDIATE')
    result={}
    for row in c.execute("SELECT DISTINCT user_id FROM nlp_chats WHERE status='completed'").fetchall():
        removed=enforce(c,row[0])
        if removed:result[row[0]]=removed
    return result
