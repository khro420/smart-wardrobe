"""Versioned normal wardrobe dispatch; archived v1 proofs keep their reader."""
import json
from . import registered_recommendations_v1 as historical
from . import registered_recommendations_v2 as current
from . import registered_recommendations_v3 as practical
from . import registered_recommendations_v4 as general
from . import registered_recommendations_v5 as executable
from . import registered_recommendations_v6 as corrected
from . import registered_recommendations_v7 as occasions
from . import registered_recommendations_v8 as shared
from . import registered_recommendations_v9 as manual
from . import registered_recommendations_v10 as category
from . import registered_recommendations_v11 as attributes
from . import registered_recommendations_v12 as shopping
from . import registered_recommendations_v13 as consolidated
from . import registered_recommendations_v14 as formal
import os

PRACTICAL_ENV='SMART_WARDROBE_REGISTERED_PRACTICAL_ENABLED'
SEMANTIC_ENV='SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE'
def active():
    selected=os.getenv(SEMANTIC_ENV,'stable_source_v1')
    if selected not in ('stable_source_v1','active_minilm_v1','active_minilm_v2','occasion_expansion_v1','shared_occasion_v1','manual_corrections_v1','activity_category_v1','attribute_cleanup_v1','shopping_purpose_v1','consolidated_v1','formal_corrections_v1'):raise ValueError('Unknown Assistant semantic profile')
    if os.getenv(PRACTICAL_ENV,'false').casefold()!='true':return current
    if selected=='formal_corrections_v1':return formal
    if selected=='consolidated_v1':return consolidated
    return shopping if selected=='shopping_purpose_v1' else attributes if selected=='attribute_cleanup_v1' else category if selected=='activity_category_v1' else manual if selected=='manual_corrections_v1' else shared if selected=='shared_occasion_v1' else occasions if selected=='occasion_expansion_v1' else corrected if selected=='active_minilm_v2' else executable if selected=='active_minilm_v1' else general

def __getattr__(name):return getattr(active(),name)

# Old signed interpretations retain their source compiler even while the
# current default changes. New practical proofs call their own guarded reader.
def guarded_propose(raw):return current.guarded_propose(raw)
def guarded_document(raw,proposal):
    if isinstance(proposal,dict) and proposal.get('version')==formal.language.PROPOSAL:return formal.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==consolidated.language.PROPOSAL:return consolidated.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==shopping.language.PROPOSAL:return shopping.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==category.language.PROPOSAL:return category.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==manual.language.PROPOSAL:return manual.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==shared.language.PROPOSAL:return shared.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==occasions.language.PROPOSAL:return occasions.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==corrected.language.PROPOSAL:
        return corrected.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==executable.language.PROPOSAL:
        return executable.guarded_document(raw,proposal)
    reader=general if isinstance(proposal,dict) and proposal.get('version')==general.language.PROPOSAL else practical if isinstance(proposal,dict) and proposal.get('version')==practical.language.PROPOSAL else current
    return reader.guarded_document(raw,proposal)

def _reader(version):
    if version==formal.VERSION:return formal
    if version==consolidated.VERSION:return consolidated
    if version==shopping.VERSION:return shopping
    if version==attributes.VERSION:return attributes
    if version==category.VERSION:return category
    if version==historical.VERSION:return historical
    if version==current.VERSION:return current
    if version==practical.VERSION:return practical
    if version==general.VERSION:return general
    if version==executable.VERSION:return executable
    if version==corrected.VERSION:return corrected
    if version==occasions.VERSION:return occasions
    if version==shared.VERSION:return shared
    if version==manual.VERSION:return manual
    raise current.FixtureError('UnsupportedRecommendationVersion')

def _version(c,owner,identifier,field='id'):
    if field not in ('id','receipt'):raise ValueError('Invalid proof lookup')
    from app.infrastructure.persistence.history_retention import expired
    if field=='id' and expired(c,owner,identifier):raise current.FixtureError('RecommendationHistoryExpired',410)
    if field=='receipt':
        prior=c.execute("SELECT recommendation_id FROM recommendation_submissions WHERE user_id=? AND operation='assistant' AND submission_key=?",(owner,identifier)).fetchone()
        if prior and expired(c,owner,prior[0]):raise current.FixtureError('RecommendationHistoryExpired',410)
    if not c.execute('select 1 from sqlite_master where name=?',(current.TABLE,)).fetchone():return None
    row=c.execute(f'select proof_json from {current.TABLE} where owner_id=? and {field}=?',(owner,identifier)).fetchone()
    return json.loads(row[0])['version'] if row else None

def restore_rows(catalog,gender):
    from .registered_archive_resources import checkpoint_reader_version
    archived=checkpoint_reader_version(catalog.get('resources'))
    if archived is not None:return _reader(archived).restore_rows(catalog,gender)
    if catalog.get('resources')==formal.resources():return formal.restore_rows(catalog,gender)
    if catalog.get('resources')==consolidated.resources():return consolidated.restore_rows(catalog,gender)
    if catalog.get('resources')==shopping.resources():return shopping.restore_rows(catalog,gender)
    if catalog.get('resources')==attributes.resources():return attributes.restore_rows(catalog,gender)
    if catalog.get('resources')==category.resources():return category.restore_rows(catalog,gender)
    if catalog.get('resources')==manual.resources():return manual.restore_rows(catalog,gender)
    if catalog.get('resources')==shared.resources():return shared.restore_rows(catalog,gender)
    if catalog.get('resources')==occasions.resources():return occasions.restore_rows(catalog,gender)
    if catalog.get('resources')==corrected.resources():return corrected.restore_rows(catalog,gender)
    if catalog.get('resources')==executable.resources():return executable.restore_rows(catalog,gender)
    from .attribute_support import accepts_resources
    if accepts_resources(catalog.get('resources'),historical.resources(),historical.VERSION):return historical.restore_rows(catalog,gender)
    if catalog.get('resources')==practical.resources():return practical.restore_rows(catalog,gender)
    if catalog.get('resources')==general.resources():return general.restore_rows(catalog,gender)
    from .registered_archive_resources import accepts_resources as archive
    if archive(catalog.get('resources'),shopping.resources(),shopping.VERSION):return shopping.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),attributes.resources(),attributes.VERSION):return attributes.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),category.resources(),category.VERSION):return category.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),manual.resources(),manual.VERSION):return manual.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),historical.resources(),historical.VERSION):return historical.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),current.resources(),current.VERSION):return current.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),shared.resources(),shared.VERSION):return shared.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),occasions.resources(),occasions.VERSION):return occasions.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),corrected.resources(),corrected.VERSION):return corrected.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),executable.resources(),executable.VERSION):return executable.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),general.resources(),general.VERSION):return general.restore_rows(catalog,gender)
    if archive(catalog.get('resources'),practical.resources(),practical.VERSION):return practical.restore_rows(catalog,gender)
    return current.restore_rows(catalog,gender)

def record_from_conn(c,owner,identifier):
    version=_version(c,owner,identifier)
    if version is None:raise LookupError('Recommendation not found')
    return _reader(version).record_from_conn(c,owner,identifier)

def present_record(c,store,owner,row,proof,result):
    return _reader(proof['version']).present_record(c,store,owner,row,proof,result)

def submit(owner,body,header):
    with current.RegisteredStore().connection() as c:
        receipt=_version(c,owner,body.submission_key,'receipt') if body.submission_key else None
        if receipt:
            # Replay the completed child first: retention may have replaced its
            # parent with a signed boundary. This grants no new selection and
            # still verifies the original full request/owner/wearer fingerprint.
            from .wearer_identity import resolve_wearer
            from app.development.mixed_wardrobe.core import digest
            import hmac
            reader=_reader(receipt);store=reader.RegisteredStore()
            wearer=resolve_wearer(owner,body.wearer_profile_id,header)
            store.require_owner(c,owner,wearer.profile_id)
            if any(getattr(body,k) is not None for k in ('attribute_conditions','preference_profile','compatibility_profile')):
                raise current.FixtureError('IdempotencyConflict')
            action=body.refinement
            if action and (action.kind not in ('initial','alternative') or getattr(action,'excluded_categories',())):
                raise current.FixtureError('IdempotencyConflict')
            parent_id=action.parent_recommendation_id if action and action.kind=='alternative' else None
            row=store.lookup(c,owner,body.submission_key)
            expected=digest(dict(owner=owner,wearer=wearer.profile_id,raw=body.request_text,engine='reference',
                                 parent_id=parent_id,action_key=body.submission_key if parent_id else None))
            if row is None or not hmac.compare_digest(row['fingerprint'],expected):raise current.FixtureError('IdempotencyConflict')
            record=reader.record_from_conn(c,owner,row['id'])
            return {**record,'status':'Selected','outcome':'Selected','recommendation_status':record['status'],
                    'recommendation':record,'complete':True,'replayed':True},200
        parent=_version(c,owner,body.refinement.parent_recommendation_id) if body.refinement and body.refinement.kind=='alternative' else None
        if parent and receipt and parent!=receipt:raise current.FixtureError('IdempotencyConflict')
    return _reader(parent or receipt or active().VERSION).submit(owner,body,header)

def feedback(owner,wearer,rid,verdict=None,*,write=False):
    with current.RegisteredStore().connection() as c:version=_version(c,owner,rid)
    if version is None:raise current.FixtureError('RecommendationNotFound',404)
    result=_reader(version).feedback(owner,wearer,rid,verdict,write=write)
    # Bind rating responses to the authenticated requested record and wearer.
    # Votes are still looked up by the exact complete garment combination.
    return {**result,'recommendation_id':rid,'wearer_profile_id':wearer}
