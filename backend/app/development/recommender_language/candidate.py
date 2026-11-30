"""Inactive single-source candidate. The caller supplies syntax and NLI evidence.

No model-loading function, routes, worker, publication or live activation exists.
Independent future validation must execute the actual existing models first.
"""
import hashlib
from pathlib import Path
from app.development.mixed_wardrobe import semantic_dialogue as parent,semantic_structured as typed
from app.domain.value_objects.attribute_conditions import AttributeConditions,digest
from app.domain.value_objects.attribute_selection_evidence import AttributeIntent
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy
from . import source,binding,coverage,preferences,dialogue

VERSION='recommender-source-graph-candidate-0.1.0'

def identity():
    files=(Path(m.__file__).read_bytes() for m in (source,binding,coverage,preferences,dialogue))
    return hashlib.sha256(VERSION.encode()+bytes.fromhex(parent.identity())+Path(__file__).read_bytes()+b''.join(files)).hexdigest()

def interpret(raw,doc,*,nli_prediction=None):
    if nli_prediction not in (*typed.semantic_model.CONTEXTS,None):raise ValueError('Unregistered NLI context')
    analysis=source.analyze(raw,doc);preferences.check_modality(doc,analysis['optional'])
    context=analysis['context'];grammar=identity()
    proposal=dict(version=VERSION,source_text=raw,source_sha256=hashlib.sha256(raw.encode()).hexdigest(),identity=dict(compiler_sha256=grammar,models=typed.semantic_model.identity()),analysis=analysis,
        selection=dict(grounded_candidates=[context] if context!='none' else [],prediction=context,unrestricted_prediction=nli_prediction),slots=dict(context=context))
    value=typed.compile_graph(raw,analysis,proposal)
    value.update(version=VERSION,grammar_version=VERSION,grammar_sha256=grammar,research_only=True,publication='withheld')
    if analysis['hard']:
        value['hard_intent']=AttributeIntent.capture(analysis['normalization']['normalized_text'],None,AttributeConditions.from_dict(analysis['hard']),analysis['hard_spans'],grammar,AttributeEvidencePolicy.load().sha256).to_dict()
    value['semantic_metadata']['coverage_ledger']=analysis['coverage_ledger']
    value['semantic_metadata']['model_role']='NLI diagnostic; source-grounded routing retained pending independent validation'
    value.pop('revision',None);value['revision']=digest(value)
    return value
