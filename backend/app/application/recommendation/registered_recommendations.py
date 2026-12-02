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
import os

PRACTICAL_ENV='SMART_WARDROBE_REGISTERED_PRACTICAL_ENABLED'
SEMANTIC_ENV='SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE'
def active():
    selected=os.getenv(SEMANTIC_ENV,'stable_source_v1')
    if selected not in ('stable_source_v1','active_minilm_v1','active_minilm_v2','occasion_expansion_v1','shared_occasion_v1'):raise ValueError('Unknown Assistant semantic profile')
    if os.getenv(PRACTICAL_ENV,'false').casefold()!='true':return current
    return shared if selected=='shared_occasion_v1' else occasions if selected=='occasion_expansion_v1' else corrected if selected=='active_minilm_v2' else executable if selected=='active_minilm_v1' else general

def __getattr__(name):return getattr(active(),name)

# Old signed interpretations retain their source compiler even while the
# current default changes. New practical proofs call their own guarded reader.
def guarded_propose(raw):return current.guarded_propose(raw)
def guarded_document(raw,proposal):
    if isinstance(proposal,dict) and proposal.get('version')==shared.language.PROPOSAL:return shared.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==occasions.language.PROPOSAL:return occasions.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==corrected.language.PROPOSAL:
        return corrected.guarded_document(raw,proposal)
    if isinstance(proposal,dict) and proposal.get('version')==executable.language.PROPOSAL:
        return executable.guarded_document(raw,proposal)
    reader=general if isinstance(proposal,dict) and proposal.get('version')==general.language.PROPOSAL else practical if isinstance(proposal,dict) and proposal.get('version')==practical.language.PROPOSAL else current
    return reader.guarded_document(raw,proposal)

def _reader(version):
    if version==historical.VERSION:return historical
    if version==current.VERSION:return current
    if version==practical.VERSION:return practical
    if version==general.VERSION:return general
    if version==executable.VERSION:return executable
    if version==corrected.VERSION:return corrected
    if version==occasions.VERSION:return occasions
    if version==shared.VERSION:return shared
    raise current.FixtureError('UnsupportedRecommendationVersion')

def _version(c,owner,identifier,field='id'):
    if field not in ('id','receipt'):raise ValueError('Invalid proof lookup')
    if not c.execute('select 1 from sqlite_master where name=?',(current.TABLE,)).fetchone():return None
    row=c.execute(f'select proof_json from {current.TABLE} where owner_id=? and {field}=?',(owner,identifier)).fetchone()
    return json.loads(row[0])['version'] if row else None

def restore_rows(catalog,gender):
    if catalog.get('resources')==shared.resources():return shared.restore_rows(catalog,gender)
    if catalog.get('resources')==occasions.resources():return occasions.restore_rows(catalog,gender)
    if catalog.get('resources')==corrected.resources():return corrected.restore_rows(catalog,gender)
    if catalog.get('resources')==executable.resources():return executable.restore_rows(catalog,gender)
    from .attribute_support import accepts_resources
    if accepts_resources(catalog.get('resources'),historical.resources(),historical.VERSION):return historical.restore_rows(catalog,gender)
    if catalog.get('resources')==practical.resources():return practical.restore_rows(catalog,gender)
    if catalog.get('resources')==general.resources():return general.restore_rows(catalog,gender)
    from .registered_archive_resources import accepts_resources as archive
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
        parent=_version(c,owner,body.refinement.parent_recommendation_id) if body.refinement and body.refinement.kind=='alternative' else None
        receipt=_version(c,owner,body.submission_key,'receipt') if body.submission_key else None
        if parent and receipt and parent!=receipt:raise current.FixtureError('IdempotencyConflict')
    return _reader(parent or receipt or active().VERSION).submit(owner,body,header)

def feedback(owner,wearer,rid,verdict=None,*,write=False):
    with current.RegisteredStore().connection() as c:version=_version(c,owner,rid)
    if version is None:raise current.FixtureError('RecommendationNotFound',404)
    result=_reader(version).feedback(owner,wearer,rid,verdict,write=write)
    # Bind rating responses to the authenticated requested record and wearer.
    # Votes are still looked up by the exact complete garment combination.
    return {**result,'recommendation_id':rid,'wearer_profile_id':wearer}
