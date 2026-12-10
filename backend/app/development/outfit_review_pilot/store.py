"""Private E3/E4 adapter; optional guarded proposals stay separate from facts."""
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import threading
import uuid
from .quick_feedback import VERSION as QUICK_VERSION,feedback

MAX_IMAGE=10*1024*1024
ENV='SMART_WARDROBE_OUTFIT_REVIEW_PILOT_ENABLED'


def enabled():
    return os.getenv('SMART_WARDROBE_ENVIRONMENT','').lower()=='development' and os.getenv(ENV,'false').lower()=='true'


class PilotFailure(ValueError):
    def __init__(self,message,status=422):super().__init__(message);self.status=status


@lru_cache(maxsize=1)
def engine():
    # No model/runtime imports. Original scripts and their entry points are unchanged.
    scripts=Path(__file__).resolve().parents[3]/'scripts'
    if str(scripts) not in sys.path:sys.path.insert(0,str(scripts))
    import outfit_review_real_pilot
    return outfit_review_real_pilot


class LocalPilot:
    def __init__(self,root):
        self.root=Path(root).resolve();self.lock=threading.RLock()
        if self.root.is_relative_to(Path(__file__).resolve().parents[4]):raise ValueError('Private pilot storage must be outside the repository')
        self.root.mkdir(parents=True,exist_ok=True)

    def path(self,owner,*parts):
        account=self.root/sha256(owner.encode()).hexdigest();target=account.joinpath(*parts).resolve()
        if not target.is_relative_to(account) or not account.resolve().is_relative_to(self.root):raise PilotFailure('Unsafe pilot path')
        return target
    def json(self,path):return json.loads(path.read_text(encoding='utf-8'))
    def save(self,path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
    def photo(self,owner,id):
        if not re.fullmatch('[0-9a-f]{32}',id):raise PilotFailure('Private photograph not found',404)
        path=self.path(owner,'photos',id,'source.json')
        if not path.is_file():raise PilotFailure('Private photograph not found',404)
        meta=self.json(path)
        if sha256(self.path(owner,'photos',id,'image.png').read_bytes()).hexdigest()!=meta['stored_png_sha256']:
            raise PilotFailure('The stored photograph changed; preserve this record and upload a new source',409)
        return meta
    def upload(self,owner,payload,mime,permission):
        if not permission:raise PilotFailure('Confirm permission before uploading')
        if not 0<len(payload)<=MAX_IMAGE:raise PilotFailure('Use a JPEG/PNG no larger than 10 MiB')
        if mime not in ('image/png','image/jpeg') or (mime=='image/png')!=payload.startswith(b'\x89PNG\r\n\x1a\n') or mime=='image/jpeg' and not payload.startswith(b'\xff\xd8'):
            raise PilotFailure('JPEG/PNG content must match the declared format',415)
        from app.application.outfit_review.images import prepare_image
        try:identity,png=prepare_image(payload)
        except Exception:raise PilotFailure('The photograph could not be decoded safely; use a valid JPEG/PNG') from None
        from .occasion_view import reject_demo_as_real
        reject_demo_as_real(payload,identity)
        with self.lock:
            photos=self.path(owner,'photos')
            if photos.exists() and len(list(photos.iterdir()))>=40:raise PilotFailure('Local pilot photo quota reached; preserve/export records before a new study')
            id=uuid.uuid4().hex;meta=dict(id=id,permission_declared=True,original_sha256=identity.original_sha256,
                pixels_sha256=identity.oriented_pixels_sha256,stored_png_sha256=sha256(png).hexdigest(),width=identity.width,height=identity.height)
            self.save(self.path(owner,'photos',id,'source.json'),meta)
            self.path(owner,'photos',id,'image.png').write_bytes(png)
            return dict(id=id,width=identity.width,height=identity.height,privacy='Private development storage; no wardrobe registration')
    def photo_bytes(self,owner,id):
        self.photo(owner,id);return self.path(owner,'photos',id,'image.png').read_bytes()
    def formal(self,owner):
        root=self.path(owner,'formal')
        if not root.exists():return engine().Pilot.create(root,Path(__file__).with_name('E2_REVIEWER_FORM.txt'))
        return engine().Pilot(root)
    def exposure(self,owner,meta):
        path=self.root/'exposure'/(meta['pixels_sha256']+'.json')
        return self.json(path) if path.exists() else None
    def mark(self,owner,meta,mode,case_id=None):
        path=self.root/'exposure'/(meta['pixels_sha256']+'.json')
        if not path.exists():self.save(path,dict(mode=mode,case_id=case_id,owner_sha256=sha256(owner.encode()).hexdigest(),human_validation_credit=0))

    def check_request_capacity(self,owner,photo):
        requests=self.path(owner,'requests')
        if requests.exists() and len(list(requests.glob('*/*')))>=60:raise PilotFailure('Local evaluation quota reached')

    def evaluate(self,owner,id,body):
        with self.lock:
            meta=self.photo(owner,id);e=engine();data=dict(body)
            manual_source=meta.get('source_kind')=='manual' and getattr(self,'active_student1_review',False)
            if manual_source and (data.get('mode')!='quick' or data.get('analysis_source') or data.get('student1_source')):
                raise PilotFailure('Manual sessions cannot use photo extraction sources')
            data['garments']=[{k:v for k,v in g.items() if v is not None} for g in data['garments']]
            if data.get('preview_options') is None:data.pop('preview_options',None)
            if data.get('occasion_review') is None:data.pop('occasion_review',None)
            if data.get('analysis_source') is None:data.pop('analysis_source',None)
            elif data['analysis_source']:
                for field in ('projection_version','category_reviews'):
                    if data['analysis_source'].get(field) is None:data['analysis_source'].pop(field,None)
            if data.get('student1_source') is None:data.pop('student1_source',None)
            if data.get('review_request_version') is None:data.pop('review_request_version',None)
            elif not getattr(self,'active_student1_review',False):raise PilotFailure('Structured review requests are active-review only')
            from .occasion_view import validate_confirmation,real_feedback,VERSION as OCCASION_VERSION
            occasion_builder=getattr(self,'occasion_feedback_builder',real_feedback)
            occasion_version=getattr(self,'occasion_feedback_version',OCCASION_VERSION)
            if data.get('review_request_version'):
                if data['mode']!='quick' or 'occasion_review' not in data:raise PilotFailure('Structured review requires a confirmed current request')
                from app.application.outfit_review.review_dispatch import resolve
                occasion_builder,occasion_version=resolve(data['review_request_version'])
            validate_confirmation(data)  # Fail before any request/history writes.
            if data['mode']=='formal' and 'preview_options' in data:raise PilotFailure('E5 annotations are Quick Preview only; formal E4 intake is unchanged')
            for flag in (('manual_confirmed','goal_confirmed') if manual_source else ('manual_confirmed','goal_confirmed','real_photo_confirmed')):
                if data.get(flag) is not True:raise PilotFailure('Confirm the real photo, complete garment inventory and full goal annotation')
            from .analysis import confirmation as analysis_confirmation
            from .student1_analysis import confirmation as extraction_confirmation
            extraction_proof=extraction_confirmation(self,owner,id,data)
            ai_confirmation=analysis_confirmation(self,owner,id,data) if extraction_proof is None else extraction_proof
            mode=data['mode'];seen=None if manual_source else self.exposure(owner,meta)
            if seen and (seen['mode']!=mode or mode=='formal' and (seen['case_id']!=data['case_id'] or seen['owner_sha256']!=sha256(owner.encode()).hexdigest())):
                raise PilotFailure('This photograph has already entered another mode/case. Exposed previews cannot become blind formal examples.',409)
            if mode=='formal' and not data['not_previously_exposed']:raise PilotFailure('Formal intake requires a truthful declaration of no prior system-output exposure')
            sheets=json.loads(e.e3.sources()['files']['CASE_FACT_SHEETS.json']['raw_utf8'])
            if not manual_source and meta['original_sha256'] in {s['image_sha256'] for s in sheets['cases']}:raise PilotFailure('Known synthetic practice images are not real pilot examples')
            # Additive Quick-only namespace: never rewrite an E4A result or alter
            # formal request hashes, sources, output versions or blinding.
            request_hash=e.digest(dict(quick_version=QUICK_VERSION,request=data,**({'occasion_version':occasion_version} if 'occasion_review' in data else {}))) if mode=='quick' else e.digest(data)
            request_root=self.path(owner,'requests',id,request_hash)
            if not request_root.exists():
                self.check_request_capacity(owner,id)
                request_root.mkdir(parents=True)
            result_path=request_root/'result.json'
            if result_path.exists():return self.json(result_path)
            # Store the actual authenticated user's declarations, not model predictions.
            statement=request_root/'wearer-statement.txt'
            if not statement.exists():statement.write_text(data['goal']+'\n\nSigned-in user explicitly confirmed this inventory and annotation.\n'+json.dumps(data,ensure_ascii=False),encoding='utf-8')
            case_id=data['case_id'] if mode=='formal' else 'REAL-DEV-01'
            case=e.blank_example(case_id)
            case.update(operator_checked_real_source=True,wearer_ref='LOCAL_WEARER',
                source=dict(kind='manual_garment_declaration' if manual_source else 'real_photo',file=str(statement if manual_source else self.path(owner,'photos',id,'image.png')),consent_granted=True,
                    permission_reference='Authenticated manual garment declaration' if manual_source else 'Authenticated upload permission and explicit manual confirmation'),
                wearer_statement_file=str(statement),human_confirmation_reference='Authenticated manual inventory confirmation',
                wearer_confirmed_goal_annotations=True,actual_goal_text=data['goal'] or None,occasion_text=data['occasion'] or None,
                known_requirements=[s.strip() for s in data['requirements'].splitlines() if s.strip()],
                garments=[{k:g[k] for k in ('id','category','role','colours','pattern','style')} for g in data['garments']],
                layers=[dict(l,source_reference='Explicit authenticated wearer layer confirmation') for l in data['layers']])
            scopes=[g['id'] for g in data['garments']]
            for criterion,choice in [('palette_goal_cohesion',data['palette_goal']),('style_goal_relationship',data['style_goal'])]:
                if choice!='not_requested':case['goals'].append(dict(criterion=criterion,direction=choice,scope=scopes,source_text=data['goal'],
                    source_ref='Authenticated wearer goal in this development request',origin='wearer_explicit_offline_declaration'))
            if mode=='quick':
                # Explicitly authorized unblinded mode. Never call formal release.
                check_root=request_root/'quick-validation'
                pilot=e.Pilot(check_root) if check_root.exists() else e.Pilot.create(check_root,Path(__file__).with_name('E2_REVIEWER_FORM.txt'))
                record=pilot.example(case,allow_manual=True) if manual_source else pilot.example(case)
                baseline,candidate=e.assess_real(record['data'])
                result=dict(mode='quick',exposure='Informal unblinded development preview; never human validation',
                    baseline=baseline,candidate=candidate,feedback=feedback(record['data'],candidate,data.get('preview_options')),
                    human_validation_credit=0,production_activation=False)
                if ai_confirmation is not None:result['analysis_provenance']=ai_confirmation
                if any({'sleeve_length','sleeve_state'} & set(g) for g in data['garments']):
                    result['confirmed_garment_details']=data['garments']
                    result['additional_attribute_scope']='Recorded user-confirmed details; unchanged E3/E14C/E15 criteria do not score sleeve properties'
                if 'occasion_review' in data and (not getattr(self,'active_student1_review',False) or data['goal'].strip() or data['occasion'].strip() or data['requirements'].strip()):
                    source_hash=sha256(statement.read_bytes()).hexdigest() if manual_source else meta['stored_png_sha256']
                    result['occasion_feedback']=occasion_builder(record,candidate,result['feedback'],data,source_hash)
                if getattr(self,'active_student1_review',False):result['source_kind']='manual' if manual_source else 'photo'
                if not manual_source:self.mark(owner,meta,'quick')
            else:
                pilot=self.formal(owner);pilot.example(case);self.mark(owner,meta,'formal',case_id)
                link=pilot.root/'photo-links'/(case_id+'.json')
                if not link.exists():self.save(link,dict(photo_id=id))
                result=dict(mode='formal',case_id=case_id,status=self.summary(pilot),human_validation_credit=0)
            if ai_confirmation is not None:
                proof_path=request_root/'analysis-confirmation.json'
                if not proof_path.exists():self.save(proof_path,ai_confirmation)
                elif self.json(proof_path)!=ai_confirmation:raise PilotFailure('AI confirmation source changed',409)
            self.save(result_path,result);return result

    def summary(self,pilot):
        status=pilot.status()
        # Do not expose either person's Part A answers or operator order mapping.
        status.pop('comparisons',None)
        status['reviewers']=[dict(reviewer_id=r['data']['reviewer_id'],person_ref=r['data']['person_ref']) for r in pilot._records('reviewers')]
        status['cases']=[c['data']['example_id'] for c in pilot._records('examples')]
        return status
    def status(self,owner):
        with self.lock:return self.summary(self.formal(owner))
    def reviewer(self,owner,body):
        with self.lock:
            pilot=self.formal(owner);pilot.reviewer(body);return self.summary(pilot)
    def intake(self,owner,case):
        with self.lock:
            pilot=self.formal(owner);data=pilot._example(case)['data']
            return {**{k:data[k] for k in ('example_id','actual_goal_text','occasion_text','known_requirements','garments','layers')},
                'photo_id':self.json(pilot.root/'photo-links'/(engine().ident(case)+'.json'))['photo_id']}
    def submit(self,owner,case,reviewer,phase,answers,authorship,seen_outputs):
        with self.lock:
            pilot=self.formal(owner);form=pilot.form(case,reviewer,phase)
            form.update(independently_completed=True,authorship_statement=authorship,answers=answers)
            if phase=='A':form['seen_system_outputs']=seen_outputs
            pilot.submit(phase,form);return self.summary(pilot)
    def release(self,owner,case):
        with self.lock:
            pilot=self.formal(owner);pilot.release(case);return self.summary(pilot)
    def packet(self,owner,case,reviewer):
        with self.lock:
            pilot=self.formal(owner);pilot._get('reviewers',reviewer);pilot.release(case)
            return dict(text=(pilot.root/'reviewer_packets'/(engine().ident(case)+'--'+engine().ident(reviewer)+'.txt')).read_text(encoding='utf-8'))


@lru_cache(maxsize=1)
def instance():
    base=Path(os.getenv('LOCALAPPDATA',str(Path.home()/'.local/share')))
    return LocalPilot(base/'SmartWardrobe/local-outfit-evaluation-pilot-v1')
