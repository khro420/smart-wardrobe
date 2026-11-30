"""Grammar 1.4.3: source-bound conjunction, discourse and occasion relations."""
import copy,hashlib
from pathlib import Path
from . import semantic_conversation as historical,semantic_structured as typed
from . import semantic_dialogue_source as source,semantic_dialogue_relations as relations
from .semantic_dialogue_contract import GRAMMAR
from .semantic_frames import refuse
from app.domain.value_objects.attribute_conditions import AttributeConditions,encode,digest
from app.domain.value_objects.attribute_selection_evidence import AttributeIntent
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy

PROPOSAL='unified-dialogue-goal-proposal-1.0.0'

def fingerprint():
    from app.shared_contracts.grammar_identity import semantic_fingerprint
    return semantic_fingerprint((GRAMMAR.encode(),bytes.fromhex(historical.identity()),
        Path(source.__file__).read_bytes(),Path(relations.__file__).read_bytes(),Path(__file__).read_bytes()))

def identity():
    from .semantic_dialogue_contract import GRAMMAR_SHA256
    actual=fingerprint()
    if actual!=GRAMMAR_SHA256:raise ValueError('Unregistered conversational compiler.')
    return actual

def model_identity():return {'models':typed.semantic_model.identity(),'compiler_sha256':identity(),'selection':'dialogue-dependency-bindings-1.0.0'}

def propose(raw):
    analysis=source.analyze(raw)
    return {'version':PROPOSAL,'source_text':raw,'source_sha256':hashlib.sha256(raw.encode()).hexdigest(),
        'identity':model_identity(),'analysis':analysis,'selection':typed.select(analysis),'slots':{'context':analysis['context']}}

def document(raw,proposal):
    if type(proposal) is not dict or set(proposal)!=typed.FIELDS or len(encode(proposal))>98304:refuse('semantic_invalid_output')
    if proposal['version']!=PROPOSAL or proposal['source_text']!=raw or proposal['source_sha256']!=hashlib.sha256(raw.encode()).hexdigest() or proposal['identity']!=model_identity():refuse('semantic_source_grounding')
    analysis=source.analyze(raw)
    if analysis!=proposal['analysis']:refuse('semantic_source_grounding')
    context=analysis['context'];selection=proposal['selection']
    if type(selection) is not dict or set(selection)!={'grounded_candidates','prediction','unrestricted_prediction'} or selection['prediction']!=context or selection['grounded_candidates']!=([context] if context!='none' else []) or selection['unrestricted_prediction'] not in (*typed.semantic_model.CONTEXTS,None) or proposal['slots']!={'context':context}:refuse('semantic_source_grounding')
    value=typed.compile_graph(raw,analysis,copy.deepcopy(proposal));grammar=identity()
    value.update(version=GRAMMAR,grammar_version=GRAMMAR,grammar_sha256=grammar)
    if analysis['hard']:
        value['hard_intent']=AttributeIntent.capture(analysis['normalization']['normalized_text'],None,AttributeConditions.from_dict(analysis['hard']),analysis['hard_spans'],grammar,AttributeEvidencePolicy.load().sha256).to_dict()
    style=any(c['attribute']=='style' for g in (analysis['hard'] or {}).get('groups',[]) for c in g['conditions'])
    clothing=bool(analysis['hard'] or analysis['optional'] or analysis['coarse_categories'])
    style_only=style and not analysis['optional'] and all(g['role']=='all_selected' and g['quantifier']=='all_present' and all(c['attribute']=='style' for c in g['conditions']) for g in analysis['hard']['groups'])
    value['semantic_metadata']['source_details']=analysis.get('context_details',[])
    value['semantic_metadata'].update(intent_route='combined' if context!='none' and clothing else 'context_only' if context!='none' else 'style_only' if style_only else 'clothing_only' if clothing else 'neutral_outfit',compilation='unified-typed-context-clothing-style-1.2.0')
    if any(u.get('kind')=='conditional_occasion' for u in analysis['units']):value['semantic_metadata']['context_relation']='conditional_requested_occasion'
    value.pop('revision',None);value['revision']=digest(value)
    return value
