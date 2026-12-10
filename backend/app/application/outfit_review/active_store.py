"""Owner-scoped temporary Student 1 intake, reusing existing review evaluation.

New namespace only. Expiry removes only hash-matching media created here; facts,
receipts and completed feedback remain immutable. Wardrobe/legacy media is never
registered here or deleted. Reads and polling do not renew the lease.
"""
from hashlib import sha256
import json
from pathlib import Path
import threading
import time
import uuid

from app.development.outfit_review_pilot.store import LocalPilot,PilotFailure
from app.development.outfit_review_pilot import student1_analysis as source,analysis
from .partial_appearance import real_feedback, VERSION as APPEARANCE_VERSION

VERSION='active-student1-review-e18-0.1.0'


class ActiveStore(LocalPilot):
    TTL=900
    active_student1_review=True
    occasion_feedback_builder=staticmethod(real_feedback)
    occasion_feedback_version=APPEARANCE_VERSION

    def __init__(self,root,shared,*,clock=time.time,cleanup=True):
        super().__init__(root)
        self.shared=shared;self.lock=shared.lock;self.clock=clock
        self.timer=None;self.cleanup=cleanup;self.decode_lock=threading.Lock();self.closed=False

    def exposure(self,owner,meta):return self.shared.exposure(owner,meta)
    def mark(self,owner,meta,mode,case_id=None):
        if mode!='quick':raise PilotFailure('The active reviewer is not a Formal E4 intake')
        return self.shared.mark(owner,meta,mode,case_id)

    def _lease(self,owner,photo):
        path=self.path(owner,'photos',photo,'session.json')
        if not path.is_file():raise PilotFailure('Review unavailable or expired',404)
        lease=self.json(path)
        if lease.get('version')!=VERSION or lease.get('owner_sha256')!=sha256(owner.encode()).hexdigest() or lease.get('photo_id')!=photo:
            raise PilotFailure('Invalid review ownership',409)
        return path,lease

    def photo(self,owner,photo):
        _,lease=self._lease(owner,photo)
        if self.clock()>=lease['expires_at']:
            self._expire(owner,photo,lease)
            raise PilotFailure('Review photo expired. Saved feedback is retained; upload a new photo to continue.',410)
        if lease.get('source_kind')=='manual':
            source=self.path(owner,'photos',photo,'source.json')
            if not source.is_file() or sha256(source.read_bytes()).hexdigest()!=lease.get('source_sha256'):
                raise PilotFailure('The manual review source changed',409)
            meta=self.json(source)
            if meta.get('id')!=photo or meta.get('source_kind')!='manual':raise PilotFailure('Invalid manual review source',409)
            return meta
        return super().photo(owner,photo)

    def photo_bytes(self,owner,photo):
        if self.photo(owner,photo).get('source_kind')=='manual':raise PilotFailure('No photo exists for this manual review',404)
        return super().photo_bytes(owner,photo)

    def renew(self,owner,photo):
        path,lease=self._lease(owner,photo)
        self.photo(owner,photo)  # Never resurrect an expired session.
        lease['expires_at']=self.clock()+self.TTL
        temporary=path.with_suffix('.pending')
        temporary.write_text(json.dumps(lease));temporary.replace(path)

    def with_expiry(self,owner,photo,value):
        _,lease=self._lease(owner,photo)
        return {**value,'expires_in_seconds':max(0,lease['expires_at']-self.clock()),'session_version':VERSION}

    def upload(self,owner,payload,mime,permission):
        if not self.decode_lock.acquire(blocking=False):raise PilotFailure('Another photo is being decoded; try again shortly',409)
        try:
            with self.lock:
                value=super().upload(owner,payload,mime,permission)
                photo=value['id'];image=self.path(owner,'photos',photo,'image.png')
                self.save(self.path(owner,'photos',photo,'session.json'),dict(version=VERSION,photo_id=photo,
                    owner_sha256=sha256(owner.encode()).hexdigest(),expires_at=self.clock()+self.TTL,
                    original_png_sha256=sha256(image.read_bytes()).hexdigest()))
                self._schedule()
                return self.with_expiry(owner,photo,value)
        finally:self.decode_lock.release()

    def create_manual(self,owner):
        with self.lock:
            photos=self.path(owner,'photos')
            if photos.exists() and len(list(photos.iterdir()))>=40:raise PilotFailure('Review session limit reached; wait for older sessions to expire',429)
            photo=uuid.uuid4().hex
            meta=dict(id=photo,source_kind='manual')
            source_path=self.path(owner,'photos',photo,'source.json')
            self.save(source_path,meta)
            self.save(self.path(owner,'photos',photo,'session.json'),dict(version=VERSION,photo_id=photo,
                owner_sha256=sha256(owner.encode()).hexdigest(),expires_at=self.clock()+self.TTL,
                source_kind='manual',source_sha256=sha256(source_path.read_bytes()).hexdigest()))
            self._schedule()
            return self.with_expiry(owner,photo,dict(id=photo,source_kind='manual'))

    def extract(self,owner,photo,body):
        if self.photo(owner,photo).get('source_kind')=='manual':raise PilotFailure('Manual reviews do not have a photo to extract',422)
        if body.get('mode')!='quick' or any(body.get(k) is not True for k in ('execution_permitted','games_closed','jobs_idle','real_photo_confirmed')):
            raise PilotFailure('Confirm permission, this photo and idle games/processing before extraction')
        with self.lock:self.renew(owner,photo)
        from app.development.outfit_review_pilot.student1_runtime import available
        value=source.extract(self,owner,photo,body,availability=available)
        with self.lock:
            self.renew(owner,photo)
            return self.with_expiry(owner,photo,value)

    def evaluate(self,owner,photo,body):
        if body.get('mode')!='quick' or body.get('analysis_source'):
            raise PilotFailure('The active reviewer uses confirmed Student 1/manual facts, not Qwen recognition or Formal E4')
        with self.lock:
            self.photo(owner,photo)
            result=super().evaluate(owner,photo,body)
            self.renew(owner,photo)
            return self.with_expiry(owner,photo,result)

    def _expire(self,owner,photo,lease):
        root=self.path(owner,'photos',photo)
        self._expire_files(root,lease)

    def _expire_files(self,root,lease):
        if not root.resolve().is_relative_to(self.root):return
        candidates=[(root/'image.png',lease['original_png_sha256'])] if lease.get('source_kind')!='manual' else []
        result=root/'student1-extraction/result.json'
        private=root/'student1-extraction/private-execution'
        manifest=private/'unverified-media.json'
        if manifest.is_file():
            try:
                import re
                data=analysis.read(self,manifest)
                if data['version']=='unverified-worker-media-1.0.0':
                    for row in data['files']:
                        if re.fullmatch(r'(?:[0-9]|1[0-9]|2[0-3])-(?:mask_png|crop_png)\.png',row['name']):
                            candidates.append((private/row['name'],row['sha256']))
            except (ValueError,KeyError,TypeError,OSError):pass
        if result.is_file():
            try:
                data=analysis.read(self,result)
                if data['state']=='completed':
                    for i,row in enumerate(data['capture']['output']['results']):
                        for kind in ('mask_png','crop_png'):
                            candidates.append((root/f'student1-extraction/{i}-{kind}.png',row[kind+'_sha256']))
            except (ValueError,KeyError,OSError):pass  # Preserve unverifiable files; never guess removal targets.
        for path,expected in candidates:
            if path.is_file() and path.resolve().is_relative_to(root.resolve()) and sha256(path.read_bytes()).hexdigest()==expected:
                path.unlink()

    def prune(self):
        with self.lock:
            for path in self.root.glob('*/photos/*/session.json'):
                try:
                    lease=self.json(path)
                    if lease.get('version')!=VERSION or self.clock()<lease['expires_at']:continue
                    # Bucket identity is a digest, not an invented raw account ID.
                    root=path.parent
                    if lease['owner_sha256']!=root.parents[1].name or lease['photo_id']!=root.name:continue
                    self._expire_files(root,lease)
                except (ValueError,KeyError,OSError):continue

    def _schedule(self):
        if not self.cleanup or self.timer is not None or self.closed:return
        def tick():
            self.prune()
            with self.lock:self.timer=None;self._schedule()
        self.timer=threading.Timer(30,tick);self.timer.daemon=True;self.timer.start()

    def close(self):
        self.closed=True
        if self.timer:self.timer.cancel()

    def check_request_capacity(self,owner,photo):
        # The research pilot's lifetime account quota is not an interactive
        # review-session limit. Retain the same bounded 60-question capacity
        # for this photo without deleting or reclassifying historical records.
        requests=self.path(owner,'requests',photo)
        if requests.exists() and len(list(requests.iterdir()))>=60:
            raise PilotFailure('This photo has reached its 60-question review limit. Existing feedback and edits are preserved. Start another review when ready.',429)

    def history(self,owner):
        values=[]
        for path in self.path(owner,'requests').glob('*/*/result.json'):
            value=self.json(path)
            values.append(dict(photo_id=path.parents[1].name,result=value))
        return dict(items=values,recognition_source='Student 1 or manual',history_is_saved_feedback_not_a_new_source_verification=True)
