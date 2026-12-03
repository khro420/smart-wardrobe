"""Restore signed, saved outcomes without reinterpreting or reselecting outfits.

Historical authenticity comes from the original signed receipt and its database
mirrors, not from executing today's language models/policies on yesterday's data.
This reader grants no continuation, save, rating or visualisation authority.
"""
import hashlib
import hmac
import json
import os
from pathlib import Path


def stored_receipt_signature(conn, owner, namespace, proof):
    from app.application.recommendation.registered_recommendations import _reader
    from app.development.mixed_wardrobe.core import encoded
    if namespace == 'registered_wardrobe_selection':
        return _reader(proof['version']).RegisteredStore().sign(proof)
    # Original development records retain their distinct signing authority.
    # Read its metadata only; do not instantiate a fixture engine or enable it.
    from app.infrastructure.config import DATABASE_PATH, MEDIA_DIR
    path = Path(os.getenv('SMART_WARDROBE_MAIN_FIXTURE_CONFIG', DATABASE_PATH.resolve().parent/'phase2nd/runtime.private.json'))
    config = json.loads(path.read_text(encoding='utf8'))
    if (Path(config['database']).resolve() != DATABASE_PATH.resolve()
            or Path(config['media']).resolve() != MEDIA_DIR.resolve()
            or len(config['proof_secret']) < 32):
        raise ValueError('Foreign saved development authority.')
    authority = conn.execute('SELECT * FROM phase2nd_instance').fetchall()
    if len(authority) != 1 or authority[0]['catalog_sha256'] != config['catalog_sha256']:
        raise ValueError('Changed saved development authority.')
    return hmac.new(config['proof_secret'].encode(), b'phase2n-proof-v1\0'+encoded(proof), hashlib.sha256).hexdigest()



def read_signed_history(conn, owner, identifier, namespace):
    from app.application.recommendation.registered_recommendations import _reader
    from app.application.recommendation.decision_score_codec import score_from_json
    from app.development.mixed_wardrobe.core import encoded
    from app.development.mixed_wardrobe.store import MAX_PROOF

    tables = {'registered_wardrobe_selection': 'recommendation_selection_proofs',
              'phase2nd_mixed_selection': 'phase2nd_mixed_proofs', 'phase2nd_fixture_selection': 'phase2nd_proofs'}
    table = tables[namespace]

    def signature(proof):return stored_receipt_signature(conn,owner,namespace,proof)

    def receipt(rid, depth=0):
        if depth >= 10:
            raise ValueError('Invalid saved recommendation lineage.')
        row = conn.execute(f'SELECT * FROM {table} WHERE id=? AND owner_id=?', (rid, owner)).fetchone()
        if row is None or len(row['proof_json'].encode()) > MAX_PROOF:
            raise ValueError('Missing or oversized saved recommendation receipt.')
        proof = json.loads(row['proof_json'])
        if (hashlib.sha256(encoded(proof)).hexdigest() != row['proof_sha256']
                or not hmac.compare_digest(signature(proof), row['signature'])):
            raise ValueError('Saved recommendation receipt integrity failed.')
        if proof['record_id'] != rid or any(proof[key] != row[key] for key in ('wearer_id', 'parent_id', 'ordinal', 'receipt', 'fingerprint')):
            raise ValueError('Saved recommendation receipt binding failed.')
        catalog = proof['catalog']
        source = catalog.get('fixture', catalog)
        if source['owner_id'] != owner or catalog.get('original',source)['owner_id'] != owner:
            raise ValueError('Foreign saved recommendation source.')
        profile = source['profiles'][proof['wearer_id']]['row']
        if profile['id'] != proof['wearer_id'] or profile['user_id'] != owner:
            raise ValueError('Foreign saved recommendation wearer.')
        if proof['decision']['status'] != 'Selected' or not 0 <= proof['ordinal'] <= 9:
            raise ValueError('Invalid saved recommendation outcome.')
        if proof['parent_id']:
            from app.infrastructure.persistence.history_retention import boundary,verify_boundary
            parent_row=conn.execute(f'SELECT * FROM {table} WHERE id=? AND owner_id=?',(proof['parent_id'],owner)).fetchone()
            if parent_row is not None and boundary(parent_row):
                verify_boundary(parent_row,proof,owner,namespace)
            else:
                _, parent = receipt(proof['parent_id'], depth + 1)
                if (parent['wearer_id'] != proof['wearer_id'] or parent['raw'] != proof['raw']
                        or parent['version'] != proof['version'] or parent['catalog'] != catalog
                        or parent['ordinal'] + 1 != proof['ordinal']):
                    raise ValueError('Changed saved recommendation lineage.')
        elif proof['ordinal'] != 0:
            raise ValueError('Missing saved recommendation parent.')
        return row, proof

    row, proof = receipt(identifier)
    decision = proof['decision']
    record = conn.execute('SELECT * FROM recommendations WHERE id=? AND user_id=?', (identifier, owner)).fetchone()
    chat = conn.execute('SELECT * FROM nlp_chats WHERE id=? AND user_id=?', (identifier, owner)).fetchone()
    metadata = conn.execute('SELECT * FROM recommendation_metadata WHERE recommendation_id=?', (identifier,)).fetchone()
    submission = conn.execute("SELECT * FROM recommendation_submissions WHERE user_id=? AND operation='assistant' AND submission_key=?", (owner, proof['receipt'])).fetchone()
    if not all((record, chat, metadata, submission)):
        raise ValueError('Incomplete saved recommendation.')
    if (record['chat_id'] != identifier or record['profile_id'] != proof['wearer_id']
            or chat['profile_id'] != proof['wearer_id'] or chat['request_text'] != proof['raw']
            or chat['status'] != 'completed' or record['created_at'] != row['created_at']
            or submission['recommendation_id'] != identifier or submission['fingerprint'] != proof['fingerprint']
            or json.loads(chat['extracted_entities_json']) != decision['intent']['request']
            or json.loads(metadata['provenance_json']) != {namespace: proof}
            or json.loads(metadata['score_json']) != decision['selected']['score']):
        raise ValueError('Changed saved recommendation association or evidence.')
    score = score_from_json(metadata['score_json'])
    expected = [float(x.contribution) if namespace == 'registered_wardrobe_selection' else None if x.summary.value is None else float(x.summary.value)
                for x in (score.request_match, score.compatibility, score.preference)] + [float(score.total)]
    if [record[k] for k in ('request_match_score', 'compatibility_score', 'preference_score', 'total_score')] != expected:
        raise ValueError('Changed saved recommendation scores.')
    stored = conn.execute('SELECT i.*,s.display_json FROM recommendation_items i LEFT JOIN recommendation_item_snapshots s USING(recommendation_id,garment_id) WHERE i.recommendation_id=? ORDER BY i.item_order', (identifier,)).fetchall()
    if len(stored) != len(decision['items']):
        raise ValueError('Incomplete saved garment snapshots.')
    items = []
    for index, (actual, wanted) in enumerate(zip(stored, decision['items']), 1):
        display = dict(name=wanted['name'], category=wanted['attributes']['category'], preferred_media_id=wanted['media_id'])
        if (actual['garment_id'] != wanted['garment_id'] or actual['garment_role'] != wanted['role']
                or actual['item_order'] != index or json.loads(actual['display_json']) != display):
            raise ValueError('Changed saved garment snapshot.')
        items.append(dict(garment_id=wanted['garment_id'], garment_role=wanted['role'], item_order=index,
                          **display, snapshot_available=True, currently_eligible=False))
    profile = proof['catalog'].get('fixture',proof['catalog'])['profiles'][proof['wearer_id']]['row']
    registered = namespace == 'registered_wardrobe_selection'
    result = dict(record, request_text=proof['raw'], items=items,
                provenance={namespace: proof}, score_metadata=decision['selected']['score'],
                wearer_association=dict(profile_id=proof['wearer_id'], name=profile['name'], authority='captured_registered_wardrobe_scope' if registered else 'captured_development_scope'),
                wearer_archived=not bool(conn.execute("SELECT 1 FROM wardrobe_profiles WHERE id=? AND user_id=? AND status='active'", (proof['wearer_id'], owner)).fetchone()),
                **{('registered_wardrobe_display' if registered else 'mixed_wardrobe_display'):dict(version=proof['version'],
                    scope='owned_confirmed_registered_only' if registered else 'historical_development',
                    contains_synthetic=any(x.get('source')=='synthetic_fixture_declaration' for x in decision['items']),
                    items=[dict(garment_id=x['garment_id'],source=x.get('source')) for x in decision['items']],decision=decision)},
                history_restoration='signed_saved_outcome', read_only=True)
    if registered:
        from app.domain.value_objects.intended_wearer import IntendedWearer
        origin = proof['catalog']['original']['wearer']['selection_origin']
        result['intended_wearer'] = IntendedWearer(owner,proof['wearer_id'],profile['name'],origin,row['created_at']).evidence()
    return result
