"""Future normal reviews only: absolute privacy expiry, bounded private cache.

The old active/research namespace is never opened or migrated. Cleanup is limited
to hash-registered files created in this store; changed/unregistered files remain
untouched. Formal E4 continues using LocalPilot and its original quotas.
"""
from hashlib import sha256
from pathlib import Path
from collections import deque
import json,threading,re,time
from .active_store import ActiveStore
from app.development.outfit_review_pilot.store import PilotFailure

VERSION='temporary-review-storage-2.0.0'


class TemporaryStore(ActiveStore):
    MAX_CACHED=16
    RATE=12
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.admission=threading.Lock();self.recent={}

    def renew(self,owner,photo):
        # Asking another question never extends the original 900-second photo
        # retention. Existing ActiveStore historical behavior stays unchanged.
        self.photo(owner,photo)

    def photo(self,owner,photo):
        _,lease=self._lease(owner,photo)
        if self.clock()>=lease['expires_at']:
            self._expire(owner,photo,lease)
            raise PilotFailure('This temporary review expired. Upload a new photo to continue; the clothing edits still shown in your browser are not deleted.',410)
        return super().photo(owner,photo)

    def _manifest(self,owner,photo):return self.path(owner,'lifecycle',photo+'.json')

    def _register(self,owner,photo):
        _,lease=self._lease(owner,photo);account=self.path(owner)
        files={}
        for tree in (self.path(owner,'photos',photo),self.path(owner,'requests',photo)):
            if not tree.exists():continue
            for f in tree.rglob('*'):
                if f.is_symlink() or not f.resolve().is_relative_to(account):raise PilotFailure('Temporary review storage identity could not be verified',409)
                if f.is_file():files[str(f.relative_to(account))]=sha256(f.read_bytes()).hexdigest()
        manifest=dict(version=VERSION,owner=lease['owner_sha256'],photo=photo,expires_at=lease['expires_at'],files=files)
        target=self._manifest(owner,photo);target.parent.mkdir(parents=True,exist_ok=True);pending=target.with_suffix('.pending');pending.write_text(json.dumps(manifest),encoding='utf8');pending.replace(target)

    def upload(self,owner,*args):
        self.prune();value=super().upload(owner,*args);self._register(owner,value['id']);return value

    def create_manual(self,owner):
        self.prune();value=super().create_manual(owner);self._register(owner,value['id']);return value

    def extract(self,owner,photo,body):
        if not self.admission.acquire(blocking=False):raise PilotFailure('Another outfit operation is running. Wait for it to finish.',409)
        try:return super().extract(owner,photo,body)
        finally:
            try:
                if self.path(owner,'photos',photo,'session.json').exists():self._register(owner,photo)
            finally:self.admission.release()

    def check_request_capacity(self,owner,photo):return None  # Rolling cache + rate/concurrency limits below.

    def evaluate(self,owner,photo,body):
        from . import review_dispatch
        # Old versions remain readers, never a new normal submission path.
        if body.get('review_request_version')!=review_dispatch.selected():raise PilotFailure('The reviewer was updated. Refresh its version, check your details again, and submit when ready. Your outfit edits are preserved.',409)
        if not self.admission.acquire(blocking=False):raise PilotFailure('Another outfit review is running. Wait for its result before submitting again.',409)
        try:
            self.photo(owner,photo);key=(sha256(owner.encode()).hexdigest(),photo)
            now=self.clock();recent=self.recent.setdefault(key,deque())
            while recent and now-recent[0]>=60:recent.popleft()
            if len(recent)>=self.RATE:raise PilotFailure('Several questions were submitted recently. Wait up to a minute before trying again; your outfit details are kept.',429)
            recent.append(now)
            try:return super().evaluate(owner,photo,body)
            finally:
                self._register(owner,photo)
                requests=self.path(owner,'requests',photo)
                folders=sorted((d for d in requests.iterdir() if d.is_dir()),key=lambda d:d.stat().st_mtime,reverse=True) if requests.exists() else []
                for folder in folders[self.MAX_CACHED:]:self._remove_registered(owner,photo,only=folder)
                self._register(owner,photo)
        finally:self.admission.release()

    def _remove_registered(self,owner,photo,only=None):
        f=self._manifest(owner,photo)
        if f.exists():self._erase_manifest(self.json(f),f,only=only)

    def _erase_manifest(self,m,manifest,only=None):
        account=manifest.parent.parent;expected=self.root/m['owner'];photo=m['photo']
        if account.resolve()!=expected.resolve() or m['version']!=VERSION or not re.fullmatch('[0-9a-f]{32}',photo):return
        roots=[account/'photos'/photo,account/'requests'/photo]
        if only is not None and not only.resolve().is_relative_to(roots[1].resolve()):return
        for relative,checksum in m['files'].items():
            path=account/relative
            if only is not None and not path.resolve().is_relative_to(only.resolve()):continue
            if path.is_symlink() or not any(path.resolve().is_relative_to(r.resolve()) for r in roots):continue
            if path.is_file() and sha256(path.read_bytes()).hexdigest()==checksum:path.unlink()
        for r in ([only] if only else roots):
            if not r.exists():continue
            for d in sorted((d for d in r.rglob('*') if d.is_dir() and not d.is_symlink()),key=lambda d:len(d.parts),reverse=True):
                if d.resolve().is_relative_to(r.resolve()) and not any(d.iterdir()):d.rmdir()
            if r.is_dir() and not any(r.iterdir()):r.rmdir()
        if only is None and not any(r.exists() for r in roots):manifest.unlink()

    def _expire(self,owner,photo,lease):self._remove_registered(owner,photo)

    def prune(self):
        # No cleanup while a worker/review operation is using the store.
        if not self.admission.acquire(blocking=False):return
        try:
            with self.lock:
                for path in self.root.glob('*/lifecycle/*.json'):
                    try:
                        m=self.json(path)
                        if self.clock()>=m['expires_at']:self._erase_manifest(m,path);self.recent.pop((m['owner'],m['photo']),None)
                    except (OSError,ValueError,KeyError,TypeError):continue
        finally:self.admission.release()
