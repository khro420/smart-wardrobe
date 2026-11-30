"""Optional Quick-only proposals, using the unchanged guarded production observer.

No wardrobe IO or independent model runner. Each immutable photo gets at most
one explicitly requested attempt; repeated HTTP requests recover that attempt.
AI observations and authenticated manual confirmations remain distinct records.
"""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
import re
from threading import Lock

from app.application.outfit_review.contract import ImageIdentity, digest, ROLE
from app.application.outfit_review.observation_v11 import parse_observation, issues
from .store import PilotFailure, enabled, engine

VERSION = 'quick-photo-analysis-e16a-0.1.0'
PARTIAL_VERSION = 'quick-photo-partial-proposals-e16b-0.1.0'
LOCK = Lock()
ACTIVE = set()


def available():
    return enabled() and os.getenv('SMART_WARDROBE_OUTFIT_REVIEW_ENABLED', 'false').lower() == 'true'


def observer():
    # Lazy import only after explicit authenticated permission. Instantiating the
    # observer does not load tensors; its unchanged guarded call owns execution.
    from app.application.outfit_review.runtime import QwenObserverNormalized
    return QwenObserverNormalized()


def identity(meta):
    return ImageIdentity(original_sha256=meta['original_sha256'],
        oriented_pixels_sha256=meta['pixels_sha256'], width=meta['width'], height=meta['height'])


def paths(app, owner, photo):
    return app.path(owner, 'photos', photo, 'analysis')


def packed(data):
    # Seal the value actually persisted by JSON, not Python-only key ordering
    # (e.g. integer PID keys become strings). Readers and old hashes stay strict.
    def unique_object(pairs):
        value = dict(pairs)
        if len(value) != len(pairs):
            raise ValueError('Source keys collide after JSON serialization')
        return value
    snapshot = json.loads(json.dumps(data, ensure_ascii=False, allow_nan=False), object_pairs_hook=unique_object)
    return dict(data=snapshot, sha256=engine().digest(snapshot))


def read(app, path):
    record = app.json(path)
    if record.get('sha256') != engine().digest(record.get('data')):
        raise PilotFailure('The saved AI source changed. Keep this record and use manual entry with a new photo.', 409)
    return record['data']


def status(app, owner, photo, request):
    with app.lock:
        return _status(app, owner, photo, request)


def _status(app, owner, photo, request):
    if not re.fullmatch('[0-9a-f]{32}', request):
        raise PilotFailure('Analysis not found', 404)
    meta = app.photo(owner, photo)
    folder = paths(app, owner, photo)
    if not (folder/'attempt.json').is_file():
        raise PilotFailure('Analysis not found', 404)
    attempt = read(app, folder/'attempt.json')
    binding = attempt['binding']
    if (binding['request_id'], binding['photo_id'], binding['owner_sha256'], binding['stored_png_sha256'], binding['original_sha256'], binding['pixels_sha256']) != (
            request, photo, sha256(owner.encode()).hexdigest(), meta['stored_png_sha256'], meta['original_sha256'], meta['pixels_sha256']):
        raise PilotFailure('Analysis belongs to another request or photograph', 409)
    if (folder/'result.json').is_file():
        result = read(app, folder/'result.json')
        if result['binding'] != binding:
            raise PilotFailure('Analysis source binding changed', 409)
        if result['state'] == 'completed':
            obs = parse_observation(json.dumps(result['observation']))
            if obs.image != identity(meta) or digest(obs) != result['observation_sha256']:
                raise PilotFailure('Stale observation source', 409)
            if result['proposals'] != proposals(obs):
                raise PilotFailure('AI proposals differ from their retained source', 409)
            # Additive, independently reconstructed display view. Do not rewrite
            # the saved E16A receipt or reinterpret its legacy usable decision.
            result['proposal_view'] = partial_proposals(obs)
        return result
    if (str(app.root), owner, photo, request) not in ACTIVE:
        return dict(version=VERSION, binding=binding, state='failed', error=dict(code='Interrupted',
            message='Analysis was interrupted or the backend restarted. Continue manually; this attempt will not restart.'))
    return dict(version=VERSION, binding=binding, state='analyzing')


def proposals(obs):
    p = obs.prediction
    # A multi-person/identity ambiguity is retained, not silently selected or
    # merged. The full manual path remains available for a fresh declaration.
    blocking = issues(p)
    usable = p.scene == 'single_person' and len(p.people) == 1 and p.target_person_id == p.people[0].id and not (
        'duplicate_id' in blocking or 'person_count_conflict' in blocking or 'no_person_inventory_conflict' in blocking)
    rows = []
    for n, item in enumerate(p.items, 1):
        rows.append(dict(id=f'ai{n}', source_item_id=item.id, person_id=item.person_id,
            category=item.category, role=item.role,
            **{field: getattr(item, field).model_dump(mode='json') if hasattr(item, field) else dict(state='unknown', values=[])
               for field in ('colours', 'pattern', 'style')},
            region=item.region.model_dump(mode='json'), category_alternatives=list(item.category_alternatives),
            visibility=item.visibility, unit=item.unit))
    mapping = {item.id: f'ai{n}' for n, item in enumerate(p.items, 1)}
    layers = [dict(over=mapping[layer.over], under=mapping[layer.under], wearer_confirmed=False, ai_state=layer.state)
              for layer in p.layering if layer.over in mapping and layer.under in mapping]
    # Complex unresolved identity/scene/visibility is never turned into a
    # clean inventory by dropping the issues. Users can enter details manually.
    usable = usable and not any('wrong_person' in issue or 'region_outside_person' in issue or
        'unresolved_identity' in issue or 'identity' in issue or 'not_an_observed_item' in issue or
        'grouping_required' in issue or 'invalid_pair' in issue or 'footwear_visibility_conflict' in issue or
        'feet_observation_conflict' in issue or 'category_role_conflict' in issue for issue in blocking)
    return dict(usable=bool(usable and rows), garments=rows, layers=layers, issues=list(blocking),
        footwear_visibility=p.footwear_visibility, confirmed=False,
        note='AI predictions only. Unknown and alternatives remain unconfirmed; check every retained item and attribute.')


def partial_proposals(obs):
    """Editable type proposals, never relaxed observation/confirmation validity.

    A preferred category plus a different same-role alternative is a type choice,
    not evidence of two physical garments. Whitelist only its two exact issue
    codes for display; retain the raw issue list and require explicit resolution.
    Person, pair, visibility, region and physical-identity issues stay blocking.
    """
    p = obs.prediction
    view = deepcopy(proposals(obs))
    view['version'] = PARTIAL_VERSION
    allowed = set()
    roles = {**ROLE, 'jersey': 'upper', 'socks': 'hosiery'}
    for item, row in zip(p.items, view['garments']):
        alternatives = list(item.category_alternatives)
        candidates = list(dict.fromkeys(([item.category] if item.category != 'unknown' else []) + alternatives))
        same_role = len({roles.get(c) for c in candidates}) == 1 and all(roles.get(c) == item.role for c in candidates)
        type_choice = bool(alternatives and len(candidates) >= 2 and len(set(alternatives)) == len(alternatives)
            and 'unknown' not in alternatives and item.category not in alternatives and same_role
            and item.unit != 'unresolved')
        row['category_candidates'] = candidates
        row['category_review_required'] = type_choice
        if type_choice:
            allowed.update((item.id+':unresolved_identity', item.id+':invalid_category_alternatives'))
    remaining = [issue for issue in view['issues'] if issue not in allowed]
    single_person = p.scene == 'single_person' and len(p.people) == 1 and p.target_person_id == p.people[0].id
    view['usable'] = bool(view['garments'] and (view['usable'] or (single_person and not p.identity_questions and not remaining)))
    view['blocking_issues'] = remaining if not view['usable'] else []
    return view


def analyze(app, owner, photo, body):
    if body.get('mode') != 'quick':
        raise PilotFailure('Analysis is available only in unblinded Quick Preview')
    if not available():
        raise PilotFailure("AI analysis isn't available right now. You can enter the clothing details manually.", 503)
    if any(body.get(flag) is not True for flag in ('gpu_available', 'games_closed', 'real_photo_confirmed')):
        raise PilotFailure('Confirm this genuine photo, close games and explicitly permit GPU use before analysis.')
    request = body['request_id']
    if not re.fullmatch('[0-9a-f]{32}', request):
        raise PilotFailure('Invalid analysis request identity')
    key = (str(app.root), owner, photo, request)
    with app.lock:
        meta = app.photo(owner, photo)
        folder = paths(app, owner, photo)
        if (folder/'attempt.json').exists():
            return status(app, owner, photo, request)
        seen = app.exposure(owner, meta)
        if seen and seen['mode'] != 'quick':
            raise PilotFailure('A blind formal example cannot receive AI proposals. Use a different genuine photo.', 409)
        e = engine()
        sheets = json.loads(e.e3.sources()['files']['CASE_FACT_SHEETS.json']['raw_utf8'])
        if meta['original_sha256'] in {s['image_sha256'] for s in sheets['cases']}:
            raise PilotFailure('Synthetic practice images cannot enter genuine AI intake')
        if not LOCK.acquire(blocking=False):
            raise PilotFailure('Another AI analysis is pending. Manual Quick Preview is still available.', 409)
        try:
            binding = dict(photo_id=photo, request_id=request, owner_sha256=sha256(owner.encode()).hexdigest(),
                **{field: meta[field] for field in ('original_sha256', 'pixels_sha256', 'stored_png_sha256')})
            app.save(folder/'attempt.json', packed(dict(version=VERSION, binding=binding,
                accepted_at=datetime.now(timezone.utc).isoformat(), permission='explicit_single_attempt_no_retry',
                initial_draft=dict(garments=body.get('initial_draft', []), layers=body.get('initial_layers', [])))))
            app.mark(owner, meta, 'quick')  # Recognition exposure cannot become blind Formal E4.
            ACTIVE.add(key)
        except Exception:
            LOCK.release()
            raise
    worker = None
    try:
        worker = observer()
        png = app.photo_bytes(owner, photo)
        obs = parse_observation(worker(identity(meta), png).model_dump_json())
        if obs.image != identity(meta) or obs.run.model != 'Qwen3-VL-4B-Instruct-Q4_K_M':
            raise ValueError('Observation image or candidate differs from this request')
        result = dict(version=VERSION, state='completed', binding=binding,
            observation=obs.model_dump(mode='json'), observation_sha256=digest(obs), proposals=proposals(obs),
            metrics=getattr(worker, 'last_metrics', None), publication='proposals_only_not_confirmed')
    except Exception as exc:
        result = dict(version=VERSION, state='failed', binding=binding,
            error=dict(code=getattr(exc, 'code', 'AnalysisFailed'),
                message="AI analysis isn't available right now. You can enter the clothing details manually.",
                reason=getattr(exc, 'message', 'The model response could not be validated.')),
            raw_response=getattr(exc, 'raw_response', getattr(locals().get('obs'), 'raw_response', None)), model_run=getattr(exc, 'model_run', None),
            metrics=getattr(worker, 'last_metrics', None), exception_type=type(exc).__name__)
    except BaseException:
        ACTIVE.discard(key)
        LOCK.release()
        raise
    try:
        with app.lock:
            try:app.photo(owner, photo)  # Locked, fresh image identity before saving.
            except PilotFailure:
                app.save(folder/'rejected-result.json', packed(result))
                raise
            app.save(folder/'result.json', packed(result))
        return status(app, owner, photo, request)
    finally:
        ACTIVE.discard(key)
        LOCK.release()


def confirmation(app, owner, photo, body):
    reference = body.get('analysis_source')
    folder = paths(app, owner, photo)
    if reference is None:
        if (folder/'result.json').exists() and read(app, folder/'result.json')['state'] == 'completed':
            raise PilotFailure('Review the AI proposal source and confirm the current inventory before feedback.')
        if (folder/'attempt.json').exists() and not (folder/'result.json').exists():
            attempt = read(app, folder/'attempt.json')
            if status(app, owner, photo, attempt['binding']['request_id'])['state'] == 'analyzing':
                raise PilotFailure('Wait until analysis has conclusively finished before confirming.', 409)
        return None
    if body['mode'] != 'quick' or reference.get('reviewed') is not True or body.get('manual_confirmed') is not True:
        raise PilotFailure('AI proposals are Quick Preview only and require explicit manual inventory confirmation.')
    result = status(app, owner, photo, reference['request_id'])
    if result['state'] != 'completed' or reference['observation_sha256'] != result['observation_sha256']:
        raise PilotFailure('The AI source is stale or incomplete; reload its current details.', 409)
    version = reference.get('projection_version')
    if version not in (None, PARTIAL_VERSION):
        raise PilotFailure('Unsupported AI proposal view',409)
    view = result['proposal_view'] if version == PARTIAL_VERSION else result['proposals']
    source = {g['id']: g for g in view['garments']} if view['usable'] else {}
    final = {g['id']: g for g in body['garments']}
    resolutions = []
    reviews = reference.get('category_reviews') or []
    required = {id for id, garment in source.items() if garment.get('category_review_required') and id in final}
    if len(reviews) != len({r['id'] for r in reviews}) or {r['id'] for r in reviews} != required:
        raise PilotFailure('Check each uncertain clothing type, including the AI alternatives, before confirming.')
    for review in reviews:
        id = review['id']
        if review['category'] != final[id]['category']:
            raise PilotFailure('The clothing type changed; review its alternatives again.',409)
        resolutions.append(dict(id=id,source_item_id=source[id]['source_item_id'],
            selected_category=review['category'],source_candidates=source[id]['category_candidates'],
            basis='explicit_user_type_review_not_model_verified'))
    roles = {**ROLE, 'jersey': 'upper', 'socks': 'hosiery'}
    if any(g['category'] in roles and g['role'] != roles[g['category']] for g in final.values()):
        raise PilotFailure('Check the garment category and wearing role again before confirming AI proposals.')
    fields = ('category', 'role', 'colours', 'pattern', 'style')
    attribution = {}
    for id, garment in final.items():
        for field in fields:
            value = garment[field]
            uncertain = isinstance(value, dict) and value['state'] != 'observed'
            attribution[f'{id}.{field}'] = ('uncertain_or_unknown_not_authoritative' if uncertain or value == 'unknown' else
                'ai_prediction_explicitly_user_reviewed_not_model_verified' if id in source and value == source[id][field] else
                'authenticated_user_declaration_not_model_verified')
            if field == 'category' and id in required and value != 'unknown':
                attribution[f'{id}.{field}'] = 'authenticated_user_category_resolution_not_model_verified'
    proof = dict(version=VERSION, binding=deepcopy(result['binding']), observation_sha256=result['observation_sha256'],
        confirmed_by=sha256(owner.encode()).hexdigest(), basis='explicit_manual_inventory_review_not_vision_accuracy',
        original_ai_issues=result['proposals']['issues'], ai_scene_adopted=view['usable'],
        original_observation_path='photos/'+photo+'/analysis/result.json', field_provenance=attribution,
        removed_proposal_ids=sorted(set(source)-set(final)), added_manual_ids=sorted(set(final)-set(source)),
        corrected_fields={id:[f for f in fields if final[id][f] != source[id][f]] for id in source.keys() & final.keys()},
        confirmed_inventory=deepcopy(body['garments']), confirmed_layers=deepcopy(body['layers']))
    if version is not None:proof.update(source_projection_version=version,category_resolutions=resolutions)
    return proof
