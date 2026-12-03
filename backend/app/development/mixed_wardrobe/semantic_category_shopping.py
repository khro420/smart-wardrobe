"""Versioned shared interpretation plus lexical source-bound activity detail."""
from copy import deepcopy
from pathlib import Path
from . import semantic_shopping as parent
from app.application.recommendation import occasion_garment_preferences as categories
from app.shared_contracts.grammar_identity import semantic_fingerprint
from app.domain.value_objects.attribute_conditions import digest

GRAMMAR='hybrid-semantic-intent-1.8.1'
PROPOSAL='registered-shared-occasion-proposal-1.1.1'
POLICY_VERSION=parent.POLICY_VERSION
source=parent.source

def identity():return semantic_fingerprint((parent.identity().encode(),Path(__file__).read_bytes(),Path(categories.__file__).read_bytes(),categories.HASH.encode()))
def model_identity():return dict(parent.model_identity(),compiler_sha256=identity(),activity_policy_sha256=categories.HASH)

def old_proposal(value):
    old=deepcopy(value);old.update(version=parent.PROPOSAL,identity=parent.model_identity());return old

def propose(raw,**controls):
    value=parent.propose(raw,**controls);value.update(version=PROPOSAL,identity=model_identity());return value

def checked_analysis(raw,proposal,**controls):
    if proposal.get('version')!=PROPOSAL or proposal.get('identity')!=model_identity():raise ValueError('Changed category interpretation identity')
    return parent.checked_analysis(raw,old_proposal(proposal),**controls)

def document(raw,proposal):
    checked_analysis(raw,proposal)
    value=parent.document(raw,old_proposal(proposal));normal=value['normalization']
    from .semantic_model import load
    doc=load()[0](normal['normalized_text'])
    units=proposal['analysis']['units'];excluded=[(u['start'],u['end']) for u in units if u['kind'] in ('hard','optional')]
    observed=categories.activity(normal['normalized_text'],doc,proposal['slots']['context'],excluded=excluded,normalization=normal)
    value.update(version=GRAMMAR,grammar_version=GRAMMAR,grammar_sha256=identity())
    value['semantic_proposal']=deepcopy(proposal)
    if proposal['analysis']['hard']:
        from app.domain.value_objects.attribute_selection_evidence import AttributeIntent
        from app.domain.value_objects.attribute_conditions import AttributeConditions
        from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy
        a=proposal['analysis']
        value['hard_intent']=AttributeIntent.capture(normal['normalized_text'],None,AttributeConditions.from_dict(a['hard']),a['hard_spans'],identity(),AttributeEvidencePolicy.load().sha256).to_dict()
    value['semantic_metadata']['activity_context']=observed
    value.pop('revision',None);value['revision']=digest(value)
    return value
