"""Versioned registered-wardrobe execution with source-bound MiniLM context fallback.

No fixture installation, fixed development owner or caller-supplied source is
accepted. Historical mixed records retain their original store and reader.
"""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime,timezone
import os,json,hashlib,hmac,uuid
from fastapi import HTTPException
from app.development.mixed_wardrobe.store import Store as HistoricalStore,SCHEMA,FixtureError
from app.development.mixed_wardrobe import core,context_selection,semantic_occasions as language
from .practical_evidence import PracticalEvidence
from .quality_policy import PROFILE,VERSION,POLICY_HASH,QualityFashion,QualityRanking,outfit_key

ENV='SMART_WARDROBE_RECOMMENDATION_PROFILE'
KEY='registered_wardrobe_selection'
TABLE='recommendation_selection_proofs'
FEEDBACK_TYPE='registered_outfit_feedback_v1'
VERSION='registered-wardrobe-quality-1.4.0'
from . import selection_assessment as assessment

def _guarded_cpu(function,*args):
    """Existing CPU models, serialized admission; no process or GPU worker."""
    import psutil
    from app.development.mixed_wardrobe import semantic_model as models
    def memory(required):
        if psutil.virtual_memory().available<required*2**30:
            raise FixtureError('SemanticResourceUnavailable',503)
    with models.LOCK:
        loaded=getattr(models.load,'cache_info',lambda:None)()
        memory(2 if loaded and loaded.currsize else 8)
        models.ready();_,_,model=models.load()
        if next(model.parameters()).device.type!='cpu':raise FixtureError('SemanticInterpreterUnavailable',503)
        memory(2)
        # Refuse at the next forward boundary rather than terminating the app.
        hook=model.register_forward_pre_hook(lambda *_:memory(2))
        try:
            value=function(*args);memory(2);return value
        finally:hook.remove()

def guarded_propose(raw):
    from .semantic_context_diagnostics import record
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    diagnostics={}
    try:value=_guarded_cpu(lambda:language.propose(raw,diagnostics=diagnostics))
    except AttributeRequestError as error:
        record(raw,diagnostics=diagnostics,stage='proposal',outcome='rejected',reason=error.reason)
        raise
    record(raw,value,stage='proposal',outcome='pending_typed_validation')
    return value

def guarded_document(raw,proposal):
    from .semantic_context_diagnostics import record
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    try:value=_guarded_cpu(language.document,raw,proposal)
    except AttributeRequestError as error:
        record(raw,proposal,stage='typed_validation',outcome='rejected',reason=error.reason)
        raise
    record(raw,proposal,stage='typed_validation',outcome='accepted')
    return value

def enabled():
    value=os.getenv(ENV,'disabled')
    if value not in ('disabled',PROFILE):raise ValueError('Unknown registered recommendation profile')
    return value==PROFILE

def resources():
    from .request_local_soft_workflow import resource_identities
    from . import quality_context,quality_policy,attribute_support,practical_evidence
    from app.shared_contracts.grammar_identity import canonical_bytes
    return {'shared':resource_identities(),'quality_policy_sha256':POLICY_HASH,
        'quality_implementation_sha256':hashlib.sha256(b''.join(canonical_bytes(Path(m.__file__).read_bytes()) for m in (quality_policy,quality_context,core,context_selection,assessment))+canonical_bytes(Path(__file__).read_bytes())+canonical_bytes(Path(__file__).with_name('registered_recommendations.py').read_bytes())).hexdigest(),
        'grammar_sha256':language.identity(),'model_identity':language.model_identity(),'attribute_contract':attribute_support.capabilities(),'practical_evidence_sha256':practical_evidence.identity()}

def restore_rows(catalog,gender):
    from .request_local_selection_verifier import restore_sources
    from app.domain.value_objects.request_local_source_codec import unpack_sources
    from .attribute_evidence_policy import AttributeEvidencePolicy
    from .registered_archive_resources import accepts_resources
    if set(catalog)!={'version','fixture','original','available_ids','attribute_policy','resources'} or catalog['version']!='registered-wardrobe-scope-1.0.0' or not accepts_resources(catalog['resources'],resources(),VERSION):raise ValueError('Unregistered genuine wardrobe source')
    fixture=catalog['fixture'];original=catalog['original'];wearer=original['wearer']['profile_id']
    if fixture['garments'] or original['owner_id']!=fixture['owner_id'] or gender!=fixture['profiles'][wearer]['gender']:raise ValueError('Foreign or synthetic source')
    proof={**original,'sources':unpack_sources(original['source_table'])}
    profile=fixture['profiles'][wearer]
    if (profile['row']['id']!=wearer or profile['row']['user_id']!=original['owner_id']
            or original['eligibility']['gender_key']!=gender
            or original['wearer'].get('selection_origin') not in ('explicit','single_active_auto')
            or catalog['available_ids']!=sorted(s['snapshot']['garment_id'] for s in proof['sources'])):
        raise ValueError('Inconsistent complete wardrobe identity')
    rows=restore_sources(proof);policy=PracticalEvidence(core.encoded(catalog['attribute_policy']))
    if len({r.snapshot.garment_id for r in rows})!=len(rows) or any(r.snapshot.garment_id not in catalog['available_ids'] for r in rows):raise ValueError('Incomplete genuine source identity')
    return tuple(core.OriginalRow(r.snapshot,r.description.to_dict(),json.loads(core.encoded({
        'category':r.snapshot.category,'primary_colour':r.snapshot.primary_colour,'pattern':r.snapshot.pattern,
        'material':r.snapshot.material,'silhouette':r.snapshot.fit,'style':r.snapshot.style_tags})),policy) for r in rows)

def _valid_personal(data,owner,wearer):
    if set(data)!={'version','owner','wearer','policy_sha256','recent','feedback'} or data['version']!=PROFILE or data['owner']!=owner or data['wearer']!=wearer or data['policy_sha256']!=POLICY_HASH:raise ValueError('Invalid quality preference identity')
    if type(data['recent']) is not list or len(data['recent'])>10 or type(data['feedback']) is not list or len(data['feedback'])>20:raise ValueError('Unbounded quality history')
    for rows,fields in ((data['recent'],{'id','outfit','created_at'}),(data['feedback'],{'id','outfit','created_at','verdict'})):
        for row in rows:
            if set(row)!=fields or not all(isinstance(row[k],str) and 1<=len(row[k])<=100 for k in ('id','created_at')):raise ValueError('Invalid quality feedback record')
            key=outfit_key(row['outfit'])
            if tuple(x[0] for x in key) not in (('upper','lower'),('upper','lower','outerwear'),('one_piece',),('one_piece','outerwear')) or len({g for _,g in key})!=len(key) or any(not isinstance(g,str) or not g for _,g in key):raise ValueError('Invalid complete outfit identity')
            if 'verdict' in row and row['verdict'] not in ('like','dislike'):raise ValueError('Invalid explicit vote')
    if len({outfit_key(r['outfit']) for r in data['feedback']})!=len(data['feedback']):raise ValueError('Duplicate explicit votes')

class RegisteredStore(HistoricalStore):
    proof_table=TABLE
    proof_schema=SCHEMA.replace('phase2nd_mixed_proofs',TABLE)
    metadata_key=KEY

    def __init__(self):
        from app.infrastructure.persistence import postgresql_repository as db
        from app.infrastructure.media import protected_media_store as media
        from app.infrastructure import security
        self.database=Path(db.DATABASE_PATH).resolve();self.media=Path(media.MEDIA_DIR).resolve()
        self.secret=hmac.new(security.TOKEN_SECRET.encode(),b'registered-wardrobe-key-v1',hashlib.sha256).digest()
        self.config={'profile':PROFILE if enabled() else 'disabled'}

    def sign(self,value):return hmac.new(self.secret,b'registered-wardrobe-proof-v1\0'+core.encoded(value),hashlib.sha256).hexdigest()

    def profile_on(self):
        if not enabled():raise FixtureError('RegisteredRecommendationDisabled',503)

    def require_owner(self,c,owner,wearer=None):
        user=c.execute("select 1 from users where id=? and account_status='active'",(owner,)).fetchone()
        if not user:raise FixtureError('InactiveAccount',403)
        if wearer is not None and not c.execute("select 1 from wardrobe_profiles where id=? and user_id=? and status='active'",(wearer,owner)).fetchone():raise FixtureError('ForeignWearer',404)

    def capture(self,c,owner,wearer):
        from .request_local_soft_workflow import InternalLocalPreferenceWorkflow
        from app.domain.value_objects.intended_wearer import IntendedWearer
        from app.domain.value_objects.request_local_source_codec import pack_sources,VERSION as CODEC
        from .attribute_evidence_policy import AttributeEvidencePolicy
        self.require_owner(c,owner,wearer)
        profile=dict(c.execute('select * from wardrobe_profiles where id=?',(wearer,)).fetchone())
        origin=getattr(self,'request_origin','explicit')
        bound=IntendedWearer(owner,wearer,profile['name'],origin,profile['created_at'])
        scope,sources,prefs=InternalLocalPreferenceWorkflow(source_codec=CODEC).capture(c,owner,bound,source_codec=CODEC,media_root=self.media)
        stored=[dict(r) for r in c.execute('select * from user_preferences where user_id=? and profile_id=? and is_active=1 order by id',(owner,wearer))]
        envelope={'owner_id':owner,'profiles':{wearer:{'gender':scope.eligibility.to_dict()['gender_key'],'row':profile,'preferences':stored}},'garments':[]}
        original={'owner_id':owner,'wearer':{'profile_id':wearer,'selection_origin':origin},'source_table':pack_sources(sources),'eligibility':scope.eligibility.to_dict(),'preferences':[asdict(x) for x in prefs]}
        catalog={'version':'registered-wardrobe-scope-1.0.0','fixture':envelope,'original':original,
            'available_ids':sorted(s['snapshot']['garment_id'] for s in sources),'attribute_policy':AttributeEvidencePolicy.load().snapshot(),'resources':resources()}
        return json.loads(core.encoded(catalog))

    def validate_catalog(self,proof,owner):
        if proof['version']!=VERSION or proof['catalog']['fixture']['owner_id']!=owner or proof['grammar_sha256']!=language.identity():raise FixtureError('UnregisteredWardrobeProof')
        rows=restore_rows(proof['catalog'],proof['catalog']['fixture']['profiles'][proof['wearer_id']]['gender'])
        if any(r.snapshot.user_id!=owner for r in rows):raise FixtureError('ForeignWardrobeProof')

    @staticmethod
    def semantic_version(version):return version==VERSION
    @staticmethod
    def personal_version(version):return version==VERSION
    @staticmethod
    def selection_version(raw):return VERSION
    @staticmethod
    def grammar_for(version):
        if version!=VERSION:raise ValueError('Unregistered wardrobe selection')
        return language.identity()
    @staticmethod
    def proposer(version):
        if version!=VERSION:raise ValueError('Unregistered wardrobe interpretation')
        return guarded_propose
    @staticmethod
    def base(decision):return decision['selected']['key']
    @staticmethod
    def r_value(decision):return '0'

    def read_feedback(self,c,owner,wearer):
        rows=c.execute('select * from user_preferences where user_id=? and profile_id=? and preference_type=?',(owner,wearer,FEEDBACK_TYPE)).fetchall()
        if not rows:return []
        if len(rows)!=1 or rows[0]['is_active'] or rows[0]['weight']!=0 or rows[0]['source']!=FEEDBACK_TYPE:raise ValueError('Invalid registered feedback storage')
        raw=rows[0]['preference_value_json']
        if len(raw.encode())>32768:raise ValueError('Oversized feedback')
        data=json.loads(raw)
        if set(data)!={'owner','wearer','entries','signature'} or data['owner']!=owner or data['wearer']!=wearer or not hmac.compare_digest(self.sign({k:v for k,v in data.items() if k!='signature'}),data['signature']):raise ValueError('Changed/foreign feedback')
        return data['entries']

    def capture_personal(self,c,owner,wearer,version,parent=None):
        if parent:return parent['personalization']
        recent=[]
        for row in c.execute("""select r.id,r.created_at from recommendations r
            join nlp_chats n on r.chat_id=n.id and n.user_id=r.user_id and n.profile_id=r.profile_id
            where r.user_id=? and r.profile_id=? and r.recommendation_type='assistant'
            and r.status in ('available','saved') and n.status='completed'
            and not exists (select 1 from recommendation_metadata m where m.recommendation_id=r.id
                and case when json_valid(m.provenance_json) then
                    json_type(m.provenance_json,'$.phase2nd_mixed_selection') is not null
                    or json_type(m.provenance_json,'$.phase2nd_fixture_selection') is not null
                else 1 end)
            order by r.created_at desc,r.id desc limit 10""",(owner,wearer)):
            key=[list(x) for x in c.execute('select garment_role,garment_id from recommendation_items where recommendation_id=? order by item_order',(row['id'],))]
            if tuple(x[0] for x in key) in (('upper','lower'),('upper','lower','outerwear'),('one_piece',),('one_piece','outerwear')):recent.append({'id':row['id'],'outfit':key,'created_at':row['created_at']})
        data={'version':PROFILE,'owner':owner,'wearer':wearer,'policy_sha256':POLICY_HASH,'recent':recent,'feedback':self.read_feedback(c,owner,wearer)}
        _valid_personal(data,owner,wearer);return data

    @staticmethod
    def select_version(version,catalog,raw,wearer,engine='reference',**options):
        if version!=VERSION:raise ValueError('Unknown registered selection')
        proposal=options.pop('_semantic_proposal',None);personal=options.pop('_personalization',None)
        if proposal is None or personal is None:raise ValueError('Missing server-owned semantic/personal sources')
        _valid_personal(personal,catalog['original']['owner_id'],wearer)
        # The historical reader independently re-parses source roles as well;
        # that CPU operation needs the same admission as initial interpretation.
        interpret=lambda text:guarded_document(text,proposal)
        choose=core.select if proposal['slots']['context']=='none' else context_selection.select
        rows=core.rows_from_catalog(catalog,catalog['fixture']['profiles'][wearer]['gender']) if proposal['analysis'].get('optional') else ()
        by_id={r.snapshot.garment_id:r for r in rows}
        optional_compare=(lambda key,opt:core.optional_value(key,opt,by_id,core.digest(catalog),bool(options.get('independent')))) if rows else None
        ranking=assessment.AssessmentRanking(personal,optional_compare)
        ranking.mapper_profile='registered_practical_style_aliases_v1'
        if proposal['slots']['context']!='none':
            from .practical_evidence import interview_objective
            options['_objective']=interview_objective
        decision=choose(catalog,raw,wearer,engine,_interpret=interpret,_fashion=QualityFashion,_quality=ranking,**options)
        decision['evidence_assessment']=assessment.assess(decision,ranking)
        return decision

    def action(self,record_id,proof):
        if not enabled() or proof['ordinal']>=9 or proof['decision']['intent']['optional']:return None
        return {'parent_id':record_id,'action_key':self.sign({'parent_id':record_id,'proof_sha256':core.digest(proof)}),'label':'Suggest another outfit'}

def owns(owner,identifier,*,receipt=False):
    if not identifier:return False
    store=RegisteredStore()
    with store.connection() as c:
        if not c.execute("select 1 from sqlite_master where name=?",(TABLE,)).fetchone():return False
        field='receipt' if receipt else 'id'
        return bool(c.execute(f'select 1 from {TABLE} where owner_id=? and {field}=?',(owner,identifier)).fetchone())

def record_from_conn(c,owner,identifier):
    from app.development.mixed_wardrobe.gateway import _record_from_verified
    store=RegisteredStore()
    row=c.execute(f'select * from {TABLE} where id=? and owner_id=?',(identifier,owner)).fetchone()
    if row is None:raise LookupError('Registered recommendation not found')
    return _record_from_verified(c,store,owner,row,store.verify_record(c,row,owner))

def present_record(c,store,owner,row,proof,result):
    """Separate genuine wardrobe presentation from historical development data."""
    from app.domain.value_objects.intended_wearer import IntendedWearer
    from app.domain.value_objects.request_local_source_codec import unpack_sources
    result['provenance']={KEY:proof}
    display=result.pop('mixed_wardrobe_display')
    display.update(scope='owned_confirmed_registered_only',contains_synthetic=False)
    result['registered_wardrobe_display']=display
    continuation=result.pop('development_continuation')
    continuation['version']='registered-wardrobe-continuation-1.0.0'
    result['registered_continuation']=continuation
    profile=proof['catalog']['fixture']['profiles'][proof['wearer_id']]['row']
    result['intended_wearer']=IntendedWearer(owner,proof['wearer_id'],profile['name'],proof['catalog']['original']['wearer']['selection_origin'],row['created_at']).evidence()
    result['wearer_association']['authority']='captured_registered_wardrobe_scope'
    # Save/try-on eligibility is about these current garments, not whether an
    # unrelated preference, display name or another garment changed later.
    valid=set()
    try:
        store.profile_on();current=store.capture(c,owner,proof['wearer_id'])
        before={x['snapshot']['garment_id']:x for x in unpack_sources(proof['catalog']['original']['source_table'])}
        now={x['snapshot']['garment_id']:x for x in unpack_sources(current['original']['source_table'])}
        eligible={r.snapshot.garment_id for r in restore_rows(current,current['fixture']['profiles'][proof['wearer_id']]['gender'])}
        valid={gid for gid in before if gid in eligible and now.get(gid)==before[gid]}
    except (OSError,ValueError):pass
    for item in result['items']:item['currently_eligible']=item['garment_id'] in valid
    return result

def capabilities():
    GRAMMAR=language.GRAMMAR
    from .attribute_support import capabilities as attributes
    return {'enabled':enabled(),'profile':PROFILE,'source':'owned_confirmed_registered_only','grammar_version':GRAMMAR,
        'semantic_context_profile':'occasion_expansion_v1','semantic_context_policy':language.POLICY_VERSION,
        'supported_occasions':[{'id':s.identifier,'label':s.label} for s in language.source.resources()[1].situations],
        'context_resolution':'deterministic_first_guarded_minilm_fallback','model_roles':'context_only_not_garment_or_role_authority',
        'score_profile':'wardrobe_quality_scoring_v1','policy_sha256':POLICY_HASH,
        'selection_version':VERSION,'evidence_assessment_version':assessment.VERSION,'models_loaded_by_capability':False,'context_count':22,'max_results':10,'feedback_scope':'exact_complete_outfit','attribute_support':attributes()}

def submit(owner,body,header):
    from app.development.mixed_wardrobe.gateway import mirror,_record_from_verified
    from .wearer_identity import resolve_wearer
    from .request_local_selection_engine import LocalSelectionUnavailable
    wearer=resolve_wearer(owner,body.wearer_profile_id,header);store=RegisteredStore()
    store.request_origin=wearer.selection_origin
    if not body.submission_key or any(getattr(body,k) is not None for k in ('attribute_conditions','preference_profile','compatibility_profile')):raise FixtureError('UnsupportedRegisteredProfile',422)
    parent=action_key=None
    with store.connection() as c:
        store.require_owner(c,owner,wearer.profile_id)
        prior=c.execute("select recommendation_id from recommendation_submissions where user_id=? and operation='assistant' and submission_key=?",(owner,body.submission_key)).fetchone()
        if prior and not store.lookup(c,owner,body.submission_key):raise FixtureError('IdempotencyConflict')
        if body.refinement and body.refinement.kind=='initial' and body.refinement.excluded_categories:raise FixtureError('UnsupportedRegisteredRefinement',422)
        if body.refinement and body.refinement.kind!='initial':
            if body.refinement.kind!='alternative':raise FixtureError('UnsupportedRegisteredRefinement',422)
            parent=body.refinement.parent_recommendation_id
            row=c.execute(f'select * from {TABLE} where id=? and owner_id=?',(parent,owner)).fetchone() if c.execute('select 1 from sqlite_master where name=?',(TABLE,)).fetchone() else None
            if row is None:raise FixtureError('RecommendationNotFound',404)
            proof=store.verify_record(c,row,owner);action=store.action(parent,proof)
            if not action:raise FixtureError('RefinementUnavailable',422)
            store.request_origin=proof['catalog']['original']['wearer']['selection_origin']
            action_key=action['action_key']
            if body.submission_key!=action_key:raise FixtureError('InvalidContinuationBinding')
    def export(c,wire):
        row=store.lookup(c,owner,body.submission_key)
        if not c.in_transaction or row is None or row['proof_json'].encode()!=wire:raise ValueError('Unverified registered write')
        proof=json.loads(wire);mirror(c,store,row)
        if store.capture(c,owner,wearer.profile_id)!=proof['catalog']:raise ValueError('Source changed during registered write')
        _record_from_verified(c,store,owner,row,proof)
    try:answer=store.recommend(owner,wearer.profile_id,body.request_text,body.submission_key,'reference',parent,action_key,after_insert=export)
    except LocalSelectionUnavailable as e:return {'status':e.status,'outcome':e.status,'complete':True},200
    if not answer.get('id'):return {'status':answer['decision']['status'],'outcome':answer['decision']['status'],'evidence_assessment':answer['decision'].get('evidence_assessment'),'complete':True},200
    with store.connection() as c:record=record_from_conn(c,owner,answer['id'])
    return {**record,'status':'Selected','outcome':'Selected','recommendation_status':record['status'],'recommendation':record,'complete':True,'replayed':answer['replayed']},200 if answer['replayed'] else 201

def feedback(owner,wearer,rid,verdict=None,*,write=False):
    store=RegisteredStore();store.profile_on()
    with store.connection() as c:
        c.execute('BEGIN IMMEDIATE' if write else 'BEGIN');store.require_owner(c,owner,wearer)
        row=c.execute(f'select * from {TABLE} where id=? and owner_id=? and wearer_id=?',(rid,owner,wearer)).fetchone()
        if row is None:raise HTTPException(404,'Completed outfit not found')
        proof=store.verify_record(c,row,owner);record_from_conn(c,owner,rid)
        key=proof['decision']['selected']['key'];entries=store.read_feedback(c,owner,wearer)
        _valid_personal({'version':PROFILE,'owner':owner,'wearer':wearer,'policy_sha256':POLICY_HASH,'recent':[],'feedback':entries},owner,wearer)
        current=next((r['verdict'] for r in entries if r['outfit']==key),None)
        if not write:return {'verdict':current,'scope':'exact_complete_outfit'}
        if verdict not in ('like','dislike','clear'):raise ValueError('Invalid feedback action')
        entries=[r for r in entries if r['outfit']!=key]
        now=datetime.now(timezone.utc).isoformat()
        if verdict!='clear':entries.insert(0,{'id':rid,'outfit':key,'verdict':verdict,'created_at':now})
        payload={'owner':owner,'wearer':wearer,'entries':entries[:20]};payload['signature']=store.sign(payload)
        existing=c.execute('select id from user_preferences where user_id=? and profile_id=? and preference_type=?',(owner,wearer,FEEDBACK_TYPE)).fetchone()
        if existing:c.execute('update user_preferences set preference_value_json=?,updated_at=? where id=?',(core.encoded(payload).decode(),now,existing['id']))
        else:c.execute('insert into user_preferences (id,user_id,profile_id,preference_type,preference_value_json,weight,source,is_active,created_at,updated_at) values (?,?,?,?,?,0,?,0,?,?)',(str(uuid.uuid4()),owner,wearer,FEEDBACK_TYPE,core.encoded(payload).decode(),FEEDBACK_TYPE,now,now))
        return {'verdict':None if verdict=='clear' else verdict,'scope':'exact_complete_outfit'}
