"""Executable, source-bound MiniLM fallback; stable 1.4.5 remains untouched.

The model selects only an occasion. Garments, logic, roles and policy support
remain owned by the existing linguistic compiler. No model evidence qualifies a
wardrobe attribute. Call through the registered CPU admission wrapper.
"""
from copy import deepcopy
from pathlib import Path
import hashlib,hmac,json,math
from . import semantic_general as stable,semantic_active_source as source,semantic_active_actions as actions
from . import semantic_model as models,semantic_structured as typed
from .semantic_frames import refuse
from app.domain.value_objects.attribute_conditions import encode,digest,AttributeConditions
from app.domain.value_objects.attribute_selection_evidence import AttributeIntent
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy

GRAMMAR='hybrid-semantic-intent-1.5.0'
PROPOSAL='registered-active-minilm-proposal-1.0.0'
POLICY=Path(__file__).with_name('semantic_active_policy.json')
POLICY_VERSION='minilm-context-admission-1.0.0'


def policy():
    value=json.loads(POLICY.read_text(encoding='utf8'))
    if value['version']!=POLICY_VERSION or value['ontology_sha256']!=digest(models.CONTEXTS):
        raise ValueError('Unregistered semantic context policy')
    return value


def identity():
    from app.shared_contracts.grammar_identity import semantic_fingerprint
    return semantic_fingerprint((GRAMMAR.encode(),stable.identity().encode(),
        Path(__file__).read_bytes(),Path(source.__file__).read_bytes(),Path(actions.__file__).read_bytes(),POLICY.read_bytes()))


def model_identity():
    return {'models':models.identity(),'compiler_sha256':identity(),
        'selection':'source-bound-executable-minilm-context-1.0.0'}


def _signature(value):
    from app.infrastructure.security import TOKEN_SECRET
    key=hmac.new(TOKEN_SECRET.encode(),b'active-minilm-source-evidence-v1',hashlib.sha256).digest()
    return hmac.new(key,encode(value),hashlib.sha256).hexdigest()


def scene(doc,text,coverage):
    """Find a self-owned activity clause, not a bag of occasion keywords.

    A positive first-person activity or a for-activity adjunct of outfit advice
    can supply scope. Negation, hypothetical modality, quotation, competing
    event clauses and unbound garment descriptors never gain model authority.
    """
    from .semantic_requested_actions import ADVICE,GENERIC,subjects
    from .semantic_typed_source import descriptor_matches
    context_markers={'event_anchor','negated_event','negated_event_operator'}
    covered=lambda t:any(s['reason'] not in context_markers and s['start']<=t.idx and t.idx+len(t)<=s['end'] for s in coverage)
    if any(getattr(t,'is_quote',False) for t in doc):return None,'quoted_activity'
    roots=[]
    for sent in doc.sents:
        root=sent.root
        self_subject=subjects(root)
        own=len(self_subject)==1 and self_subject[0].lower_ in ('i','we')
        if own and root.pos_=='VERB' and root.lemma_ not in ADVICE|{'wear','look','appear','like','love','prefer','wish','know','wonder','think'}:
            roots.append(root)
        elif root.lemma_ in ADVICE|{'wear'}:
            for t in root.subtree:
                if t.dep_=='prep' and t.lemma_=='for' and (t.head==root or t.head.lemma_ in GENERIC and t.head.head==root):
                    if any(c.dep_=='pobj' and c.lemma_ not in models.GARMENTS|GENERIC for c in t.children):roots.append(t)
                if own and t.dep_ in ('xcomp','advcl') and t.pos_=='VERB' and t.lemma_ not in ADVICE|{'wear','look','appear'}:roots.append(t)
    # A nested purpose belongs to its activity, not a second independent event.
    roots=[r for r in roots if not any(other!=r and other in r.ancestors for other in roots)]
    if len(roots)!=1:return None,'no_activity_scope' if not roots else 'multiple_activity_scopes'
    root=roots[0];excluded=set()
    for t in root.subtree:
        if t!=root and t.dep_=='conj' and t.pos_=='VERB' and t.lemma_ in ADVICE:
            excluded.update(x.i for x in t.subtree)
    tokens=[t for t in root.subtree if t.i not in excluded and not covered(t)]
    if not tokens:return None,'no_activity_scope'
    if any(t.dep_=='neg' or t.lower_ in ('no','never','not','if','unless','maybe','perhaps','possibly','might','would','may') for t in tokens):
        return None,'nonasserted_activity'
    if root.tag_=='VBD' or any(c.lower_ in ('was','were','had') for c in root.children):return None,'past_activity'
    if any(t.lower_ in ('or','either') for t in tokens):return None,'alternative_activities'
    for t in tokens:
        if t!=root and t.dep_=='conj' and t.pos_=='VERB' and (subjects(t) or t.head==root and root.dep_=='ROOT'):
            return None,'multiple_activity_scopes'
        if t.lemma_ in models.GARMENTS or t.lemma_ in GENERIC:
            return None,'unbound_clothing_in_activity'
        if t.dep_=='conj' and t.pos_ in ('NOUN','PROPN') and t.head.dep_ in ('dobj','obj','pobj') and not (t.head.dep_=='pobj' and t.head.head.lemma_=='with'):
            return None,'multiple_activity_scopes'
    indices={t.i for t in tokens}
    if any(any(a<=t.idx and t.idx+len(t)<=b for t in tokens) for a,b,_,_ in descriptor_matches(text)):
        return None,'unbound_attribute_in_activity'
    # Source projection only: blank excluded spans without rewriting English.
    chars=[' ']*len(text)
    for t in tokens:chars[t.idx:t.idx+len(t)]=text[t.idx:t.idx+len(t)]
    premise=''.join(chars).strip()
    content=[t for t in tokens if t.pos_ in ('NOUN','PROPN','VERB')]
    if len(content)<2:return None,'insufficient_activity_content'
    return {'premise':premise,'token_indices':sorted(indices),
        'source_spans':[[t.idx,t.idx+len(t)] for t in tokens]},'positive_source_activity'


def score(premise):
    """Actual model label IDs; finite raw logit contrasts, not probabilities."""
    import torch
    with models.LOCK:
        models.ready();_,tokenizer,model=models.load()
        if next(model.parameters()).device.type!='cpu':raise models.ModelUnavailable('SemanticInterpreterUnavailable')
        labels={str(k).casefold():int(v) for k,v in model.config.label2id.items()}
        if set(labels)!={'entailment','contradiction','neutral'} or len(set(labels.values()))!=3:
            raise models.ModelUnavailable('SemanticLabelConfigurationMismatch')
        with torch.inference_mode():
            features=tokenizer([premise]*len(models.CONTEXTS),list(models.CONTEXTS.values()),
                padding=True,truncation=False,return_tensors='pt')
            if features['input_ids'].shape[1]>256:refuse('semantic_context_input_too_long')
            logits=model(**features).logits.tolist()
    result=[]
    for context,row in zip(models.CONTEXTS,logits):
        e,c,n=(float(row[labels[k]]) for k in ('entailment','contradiction','neutral'))
        if not all(math.isfinite(x) for x in (e,c,n)):raise models.ModelUnavailable('SemanticNonfiniteOutput')
        result.append({'context':context,'entailment':e,'contradiction':c,'neutral':n,
            'entailment_minus_neutral':e-n,'entailment_minus_contradiction':e-c})
    return {'labels':labels,'rows':result}


def decide(scores,thresholds):
    support=lambda r:min(r['entailment_minus_neutral'],r['entailment_minus_contradiction'])
    rows=sorted(scores['rows'],key=lambda r:(-support(r),r['context']))
    if len(rows)!=len(models.CONTEXTS) or {r['context'] for r in rows}!=set(models.CONTEXTS):
        raise ValueError('Incomplete semantic context evidence')
    first,second=rows[:2];separation=support(first)-support(second)
    accepted=(first['entailment_minus_neutral']>=thresholds['entailment_minus_neutral']
        and first['entailment_minus_contradiction']>=thresholds['entailment_minus_contradiction']
        and separation>=thresholds['context_separation'])
    return {'accepted':accepted,'context':first['context'] if accepted else 'none',
        'best_candidate':first['context'],'separation':separation,
        'reason':'strong_separated_entailment' if accepted else 'insufficient_or_ambiguous_semantic_evidence'}


def resolver(*,evidence=None,diagnostics=None):
    def resolve(raw,doc,mapping,context,anchors,coverage,spans,hard,optional,coarse):
        frame,frame_reason=scene(doc,mapping['normalized_text'],coverage)
        if context!='none':
            # Keep the complete old coverage contract. A known weak event cue
            # (e.g. friends) cannot license an unrelated unsupported activity.
            value={'context':context,'provenance':'deterministic','fallback_invoked':False,
                'reason':'grounded_context_preserved','event_token_indices':[],
                'covered_token_indices':[]}
        elif frame is None:
            value={'context':'none','provenance':'none','fallback_invoked':False,'reason':frame_reason,
                'event_token_indices':[],'covered_token_indices':[]}
        else:
            pin=policy()
            if pin.get('status')!='calibrated':refuse('semantic_context_policy_unavailable')
            binding={'raw_sha256':hashlib.sha256(raw.encode()).hexdigest(),'frame':frame,
                'model_identity':models.identity(),'policy_sha256':digest(pin),'compiler_sha256':identity()}
            if evidence is None:
                observed=score(frame['premise']);decision=decide(observed,pin['thresholds'])
                payload={**binding,'scores':observed,'decision':decision}
                record={**payload,'signature':_signature(payload)}
            else:
                record=deepcopy(evidence)
                payload={k:v for k,v in record.items() if k!='signature'}
                if any(record.get(k)!=v for k,v in binding.items()) or not hmac.compare_digest(record.get('signature',''),_signature(payload)):
                    refuse('semantic_source_grounding')
                decision=decide(record['scores'],pin['thresholds'])
                if decision!=record['decision']:refuse('semantic_source_grounding')
            value={'context':decision['context'],'provenance':'semantic_fallback','fallback_invoked':True,
                'reason':decision['reason'],'evidence':record,'event_token_indices':frame['token_indices'],
                'covered_token_indices':frame['token_indices']}
            if diagnostics is not None:diagnostics.update(deepcopy(value))
            if not decision['accepted']:refuse('semantic_context_clarification')
        if diagnostics is not None:diagnostics.update(deepcopy(value))
        return value
    return resolve


def propose(raw,*,diagnostics=None):
    analysis=source.analyze(raw,resolver=resolver(diagnostics=diagnostics))
    context=analysis['context']
    return {'version':PROPOSAL,'source_text':raw,'source_sha256':hashlib.sha256(raw.encode()).hexdigest(),
        'identity':model_identity(),'analysis':analysis,'selection':{'grounded_candidates':[context] if context!='none' else [],
        'prediction':context,'unrestricted_prediction':None},'slots':{'context':context}}


def document(raw,proposal):
    if type(proposal) is not dict or set(proposal)!=typed.FIELDS or len(encode(proposal))>98304:refuse('semantic_invalid_output')
    if proposal['version']!=PROPOSAL or proposal['source_text']!=raw or proposal['source_sha256']!=hashlib.sha256(raw.encode()).hexdigest() or proposal['identity']!=model_identity():refuse('semantic_source_grounding')
    resolution=proposal['analysis'].get('context_resolution',{})
    analysis=source.analyze(raw,resolver=resolver(evidence=resolution.get('evidence')))
    if analysis!=proposal['analysis']:refuse('semantic_source_grounding')
    context=analysis['context']
    if proposal['selection']!={'grounded_candidates':[context] if context!='none' else [],'prediction':context,'unrestricted_prediction':None} or proposal['slots']!={'context':context}:refuse('semantic_source_grounding')
    value=typed.compile_graph(raw,analysis,deepcopy(proposal));grammar=identity()
    value.update(version=GRAMMAR,grammar_version=GRAMMAR,grammar_sha256=grammar)
    if analysis['hard']:
        value['hard_intent']=AttributeIntent.capture(analysis['normalization']['normalized_text'],None,
            AttributeConditions.from_dict(analysis['hard']),analysis['hard_spans'],grammar,AttributeEvidencePolicy.load().sha256).to_dict()
    # Same registered routing meanings as 1.4.5, with separate context provenance.
    style=any(c['attribute']=='style' for g in (analysis['hard'] or {}).get('groups',[]) for c in g['conditions'])
    clothing=bool(analysis['hard'] or analysis['optional'] or analysis['coarse_categories'])
    style_only=style and not analysis['optional'] and all(g['role']=='all_selected' and g['quantifier']=='all_present' and all(c['attribute']=='style' for c in g['conditions']) for g in analysis['hard']['groups'])
    value['semantic_metadata'].update(source_details=analysis.get('context_details',[]),descriptive_observations=analysis.get('descriptive_observations',[]),
        intent_route='combined' if context!='none' and clothing else 'context_only' if context!='none' else 'style_only' if style_only else 'clothing_only' if clothing else 'neutral_outfit',
        compilation='source-bound-executable-minilm-1.0.0',context_provenance=resolution['provenance'],
        fallback_invoked=resolution['fallback_invoked'],context_resolution_reason=resolution['reason'])
    if any(u.get('kind')=='conditional_occasion' for u in analysis['units']):value['semantic_metadata']['context_relation']='conditional_requested_occasion'
    value.pop('revision',None);value['revision']=digest(value)
    return value
