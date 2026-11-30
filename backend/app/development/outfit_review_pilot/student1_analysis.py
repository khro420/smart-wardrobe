"""Authenticated Quick Preview extraction receipts and explicit wearer review."""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
import re

from PIL import Image
import numpy as np

from . import analysis
from .store import PilotFailure, enabled
from .student1_evidence import digest
from .student1_transfer import reconstruct
from .student1_worker import WEIGHTS_SHA

VERSION='quick-student1-extraction-e17b-0.1.0'
ACTIVE=set()


def available():
    from .student1_runtime import available as assets_available
    return enabled() and assets_available()


def extractor():
    from .student1_runtime import Student1Extractor
    return Student1Extractor()


def folder(app,owner,photo):
    return app.path(owner,'photos',photo,'student1-extraction')


def binding_for(owner,photo,meta):
    return dict(owner_sha256=sha256(owner.encode()).hexdigest(),photo_id=photo,
        stored_png_sha256=meta['stored_png_sha256'],pixels_sha256=meta['pixels_sha256'],model_sha256=WEIGHTS_SHA)


def check_source(app,owner,photo,binding,original):
    meta=app.photo(owner,photo)
    if binding_for(owner,photo,meta)!=binding or meta['original_sha256']!=original:
        raise PilotFailure('The photograph source changed; no extraction was confirmed',409)
    return meta


def status(app,owner,photo,request):
    if not re.fullmatch('[0-9a-f]{32}',request):raise PilotFailure('Extraction not found',404)
    with app.lock:
        meta=app.photo(owner,photo);path=folder(app,owner,photo)
        if not (path/'attempt.json').is_file():raise PilotFailure('Extraction not found',404)
        attempt=analysis.read(app,path/'attempt.json')
        if (attempt['request_id']!=request or attempt['binding']!=binding_for(owner,photo,meta)
                or attempt['original_photo_sha256']!=meta['original_sha256']):
            raise PilotFailure('Extraction source or owner changed',409)
        result=dict(version=VERSION,binding={**attempt['binding'], 'request_id':request,'original_sha256':meta['original_sha256']})
        if not (path/'result.json').is_file():
            key=(str(app.root),owner,photo,request)
            return dict(result,state=('extracting' if (path/'extracting.json').exists() else 'checking_resources') if key in ACTIVE else 'failed',
                error=None if key in ACTIVE else dict(message='Extraction was interrupted. Your manual details are preserved.'))
        saved=analysis.read(app,path/'result.json')
        if saved['binding']!=attempt['binding']:raise PilotFailure('Extraction binding changed',409)
        if saved['state']=='failed':return dict(result,state='failed',error=saved['error'])
        capture=saved['capture'];media=read_media(path,capture)
        projection=reconstruct(capture,app.photo_bytes(owner,photo),media,
            expected_binding=attempt['binding'],expected_capture_sha256=saved['capture_sha256'])
        if projection!=saved['projection']:raise PilotFailure('Extracted proposals changed',409)
        from app.application.outfit_review.colour_proposals import proposals as colour_proposals
        return dict(result,state='review_needed',capture_sha256=saved['capture_sha256'],editable_suggestions=colour_proposals(projection),
            proposals=projection,metrics=saved['metrics'],confirmed=False,
            note='Select the intended person’s distinct garments; all details remain unconfirmed.')


def latest(app,owner,photo):
    with app.lock:
        app.photo(owner,photo)
        path=folder(app,owner,photo)/'attempt.json'
        if not path.is_file():raise PilotFailure('No saved extraction for this photo',404)
        return status(app,owner,photo,analysis.read(app,path)['request_id'])


def cancel(app,owner,photo,request):
    if not re.fullmatch('[0-9a-f]{32}',photo) or not re.fullmatch('[0-9a-f]{32}',request):
        raise PilotFailure('Extraction not found',404)
    with app.lock:
        path=folder(app,owner,photo);record=path/'attempt.json'
        if not record.is_file():raise PilotFailure('Extraction not found',404)
        attempt=analysis.read(app,record)
        if (attempt['request_id']!=request or attempt['binding']['owner_sha256']!=sha256(owner.encode()).hexdigest()
                or attempt['binding']['photo_id']!=photo):raise PilotFailure('Extraction owner or source differs',409)
        if (path/'result.json').exists():return dict(state='finished',automatic_retry=False)
        if attempt.get('admission_profile')!='monitored_desktop_v1':raise PilotFailure('This extraction has no cancellable desktop scope',409)
        marker=path/'cancel-request.json'
        if not marker.exists():app.save(marker,analysis.packed(dict(request_id=request,requested_at=datetime.now(timezone.utc).isoformat())))
    from app.application.outfit_review.student1_review_execution import cancel as stop
    stop(path/'private-execution')
    return dict(state='cancelling',automatic_retry=False)


def read_media(path,capture):
    rows=capture['output']['results']
    if len(rows)>24:raise PilotFailure('Oversized capture',409)
    result=[];total=0
    for index in range(len(rows)):
        files={}
        for kind in ('mask_png','crop_png'):
            file=path/f'{index}-{kind}.png'
            size=file.stat().st_size;total+=size
            if size>20*1024**2 or total>64*1024**2:raise PilotFailure('Oversized extraction media',409)
            files[kind]=file.read_bytes()
        result.append(files)
    return result


def extract(app,owner,photo,body,*,availability=None):
    if body.get('mode')!='quick':raise PilotFailure('Clothes extraction is Quick Preview only')
    if not (availability or available)():raise PilotFailure('Clothes extraction is unavailable. Manual entry is still available.',503)
    if any(body.get(key) is not True for key in ('execution_permitted','games_closed','jobs_idle','real_photo_confirmed')):
        raise PilotFailure('Confirm this real photo, close games, leave processing/try-on idle and permit extraction.')
    from app.application.outfit_review.student1_review_execution import enabled as desktop_enabled
    desktop=body.get('desktop_activity_permitted') is True
    if desktop and (not desktop_enabled() or not getattr(app,'active_student1_review',False)):
        raise PilotFailure('Monitored desktop extraction is not enabled for this reviewer',409)
    request=body['request_id']
    if not re.fullmatch('[0-9a-f]{32}',request):raise PilotFailure('Invalid extraction request')
    key=(str(app.root),owner,photo,request)
    with app.lock:
        meta=app.photo(owner,photo);path=folder(app,owner,photo)
        if (path/'attempt.json').exists():
            attempt=analysis.read(app,path/'attempt.json')
            if attempt['request_id']!=request:raise PilotFailure('This photo already has an extraction attempt. Recover its saved result; no retry was started.',409)
            return status(app,owner,photo,request)
        seen=app.exposure(owner,meta)
        if seen and seen['mode']!='quick':raise PilotFailure('A blind Formal E4 photo cannot be extracted',409)
        sheets=json.loads(analysis.engine().e3.sources()['files']['CASE_FACT_SHEETS.json']['raw_utf8'])
        if meta['original_sha256'] in {s['image_sha256'] for s in sheets['cases']}:
            raise PilotFailure('Synthetic practice images cannot enter real extraction')
        if not analysis.LOCK.acquire(blocking=False):raise PilotFailure('Another outfit analysis is pending',409)
        try:
            binding=binding_for(owner,photo,meta)
            app.save(path/'attempt.json',analysis.packed(dict(request_id=request,binding=binding,
                original_photo_sha256=meta['original_sha256'],
                accepted_at=datetime.now(timezone.utc).isoformat(),permission='explicit_single_extraction_no_retry',device_policy='student1_as_configured',
                admission_profile='monitored_desktop_v1' if desktop else 'strict_quiet_v1',
                initial_draft=body.get('initial_draft',[]),initial_layers=body.get('initial_layers',[]))))
            app.mark(owner,meta,'quick');ACTIVE.add(key)
        except BaseException:
            analysis.LOCK.release();raise
    try:
        def progress(stage):
            if stage=='extracting':
                with app.lock:app.save(path/'extracting.json',analysis.packed(dict(stage=stage)))
        try:
            if (path/'cancel-request.json').exists():raise RuntimeError('User cancelled review extraction')
            if desktop:
                from .student1_runtime import Student1Extractor
                runner=Student1Extractor(review_evidence=path/'private-execution')
            else:runner=extractor()
            runtime=runner(app.photo_bytes(owner,photo),binding,progress)
            capture=runtime['capture'];media=runtime['media']
            projection=reconstruct(capture,app.photo_bytes(owner,photo),media,
                expected_binding=binding,expected_capture_sha256=digest(capture))
            if not capture['provenance'].get('device'):raise ValueError('Missing extraction device provenance')
            result=dict(binding=binding,state='completed',capture=capture,capture_sha256=digest(capture),
                projection=projection,metrics=runtime['metrics'])
            with app.lock:
                check_source(app,owner,photo,binding,meta['original_sha256'])
                for index,files in enumerate(media):
                    for kind in ('mask_png','crop_png'):
                        data=files[kind]
                        with (path/f'{index}-{kind}.png').open('xb') as stream:stream.write(data)
        except Exception as error:
            result=dict(binding=binding,state='failed',error=dict(message='Clothes extraction could not complete. Your manual details are preserved.',
                reason=str(error)[:1200]),diagnostics=getattr(error,'extraction_diagnostics',None),raw_capture=locals().get('capture'))
        with app.lock:
            try:check_source(app,owner,photo,binding,meta['original_sha256'])
            except PilotFailure:
                app.save(path/'rejected-result.json',analysis.packed(result));raise
            app.save(path/'result.json',analysis.packed(result))
        return status(app,owner,photo,request)
    finally:
        ACTIVE.discard(key);analysis.LOCK.release()


def asset(app,owner,photo,request,item,kind):
    if kind not in ('crop','overlay'):raise PilotFailure('Extraction image not found',404)
    with app.lock:
        view=status(app,owner,photo,request)
        if view['state']!='review_needed':raise PilotFailure('Extraction image unavailable',409)
        ids=[g['id'] for g in view['proposals']['garments']]
        if item not in ids:raise PilotFailure('Extraction garment not found',404)
        index=ids.index(item);path=folder(app,owner,photo)
        support=view['proposals']['supporting'][index]
        if kind=='crop':
            payload=(path/f'{index}-crop_png.png').read_bytes()
            if sha256(payload).hexdigest()!=support['crop_sha256']:raise PilotFailure('Crop source changed',409)
            return payload
        # Display the original full photograph with its actual segmentation,
        # never an invented box mask or an assertion of person identity.
        png=app.photo_bytes(owner,photo)
        payload=(path/f'{index}-mask_png.png').read_bytes()
        if sha256(png).hexdigest()!=view['binding']['stored_png_sha256'] or sha256(payload).hexdigest()!=support['mask_sha256']:
            raise PilotFailure('Overlay source changed',409)
        with Image.open(BytesIO(png)) as image:
            rgb=np.array(image.convert('RGB'))
        with Image.open(BytesIO(payload)) as mask:foreground=np.array(mask)>0
        rgb[foreground]=(rgb[foreground]*.65+np.array([0,255,80])*.35).astype(np.uint8)
        stream=BytesIO();Image.fromarray(rgb).save(stream,format='PNG');return stream.getvalue()


def confirmation(app,owner,photo,body):
    reference=body.get('student1_source');path=folder(app,owner,photo)
    if reference is None:
        if body.get('analysis_source'):return None  # Explicit separate Qwen source; never merged.
        if (path/'attempt.json').exists():
            attempt=analysis.read(app,path/'attempt.json');view=status(app,owner,photo,attempt['request_id'])
            if view['state']!='failed':raise PilotFailure('Review the clothes extraction source before confirming the inventory')
        return None
    if body['mode']!='quick' or body.get('analysis_source') or reference.get('reviewed') is not True or body.get('manual_confirmed') is not True:
        raise PilotFailure('Select one garment source and explicitly confirm the reviewed inventory')
    view=status(app,owner,photo,reference['request_id'])
    if view['state']!='review_needed' or reference['capture_sha256']!=view['capture_sha256']:
        raise PilotFailure('Extraction source is stale or incomplete',409)
    source={g['id']:g for g in view['proposals']['garments']};reviews=reference['garment_reviews']
    if len(reviews)!=len({r['id'] for r in reviews}) or {r['id'] for r in reviews}!=set(source):
        raise PilotFailure('Review every detected item: keep a distinct garment or reject it')
    final={g['id']:g for g in body['garments']}
    if len(final)!=len(body['garments']):raise PilotFailure('Duplicate confirmed garment identity')
    kept={r['id'] for r in reviews if r['decision']=='keep'}
    if kept!=set(final)&set(source):raise PilotFailure('Garment selection changed; review the intended person and duplicate fragments again')
    from app.application.outfit_review import observation_v11 as values
    for g in body['garments']:
        for field,allowed in [('sleeve_length',values.old.SLEEVES),('sleeve_state',values.old.ROLL)]:
            if field not in g:continue
            value=values.old.Fact.model_validate_json(json.dumps(g[field]))
            if not set(value.values)<=allowed or (g['role'] not in ('upper','outerwear','one_piece') and value.state!='unknown'):
                raise PilotFailure('Check supported sleeve details and garment applicability; keep unavailable values Unknown')
    masks=[g['mask_sha256'] for g in view['proposals']['supporting'] if g['source_item_id'] in kept]
    if len(masks)!=len(set(masks)):raise PilotFailure('The same segmentation cannot confirm two garments. Reject the duplicate; add genuinely missing clothing manually.')
    if any(g['id'].startswith('student1-') and g['id'] not in source for g in body['garments']):
        raise PilotFailure('Garment source identity does not belong to this extraction')
    return dict(version=VERSION,source='Student 1 extraction',capture_sha256=view['capture_sha256'],binding=view['binding'],
        garment_reviews=deepcopy(reviews),manual_additions=[id for id in final if id not in source],
        original_proposals=deepcopy(view['proposals']['garments']),confirmed_inventory=deepcopy(body['garments']),
        field_provenance={f'{g["id"]}.{f}':('unknown_or_uncertain' if (isinstance(g[f],dict) and g[f]['state']!='observed') or g[f]=='unknown' else 'authenticated_user_declaration_not_model_verified')
            for g in body['garments'] for f in ('category','role','colours','pattern','style','sleeve_length','sleeve_state') if f in g},
        person_association='authenticated_user_assertion_not_detector_verification',
        physical_identity='user_reviewed_distinct_garments_no_automatic_merging')
