"""Executable 22-context source-bound fallback; 1.5.1 remains selectable.

The model selects only an occasion. Garments, logic, roles and policy support
remain owned by the existing linguistic compiler. No model evidence qualifies a
wardrobe attribute. Call through the registered CPU admission wrapper.
"""
from copy import deepcopy
from pathlib import Path
import hashlib,hmac,json,math
from . import semantic_general as stable,semantic_formal_source as source,semantic_shopping_actions as actions
from . import semantic_shared_scope as scope,semantic_formal_garments as garments,semantic_sports_scope as activity_scope
from . import semantic_model as models,semantic_shared_compiler as typed
from app.application.nlp import consolidated_input, own_appearance_request
from .semantic_frames import refuse
from app.domain.value_objects.attribute_conditions import encode,digest,AttributeConditions,AttributeRequestError
from app.domain.value_objects.attribute_selection_evidence import AttributeIntent
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy

GRAMMAR='hybrid-semantic-intent-1.9.1'
PROPOSAL='registered-formal-corrections-proposal-1.0.0'
POLICY=Path(__file__).with_name('semantic_occasions_policy.json')
POLICY_VERSION='minilm-context-admission-2.0.0'
HYPOTHESES=Path(__file__).with_name('semantic_occasions_hypotheses.json')


def policy():
    value=json.loads(POLICY.read_text(encoding='utf8'))
    if value['version']!=POLICY_VERSION or value['ontology_sha256']!=digest(json.loads(HYPOTHESES.read_text())['contexts']) or value['hypotheses_sha256']!=digest(json.loads(HYPOTHESES.read_text())):
        raise ValueError('Unregistered semantic context policy')
    return value


def identity():
    from app.shared_contracts.grammar_identity import semantic_fingerprint
    from app.application.recommendation import shared_occasion_policy as knowledge
    from app.application.recommendation import occasion_garment_preferences as categories
    return semantic_fingerprint((Path(categories.__file__).read_bytes(),categories.HASH.encode(),GRAMMAR.encode(),stable.identity().encode(),previous.identity().encode(),
        Path(__file__).read_bytes(),Path(knowledge.__file__).read_bytes(),Path(source.__file__).read_bytes(),Path(typed.__file__).read_bytes(),Path(actions.__file__).read_bytes(),
        Path(consolidated_input.__file__).read_bytes(),Path(own_appearance_request.__file__).read_bytes(),Path(scope.__file__).read_bytes(),Path(garments.__file__).read_bytes(),Path(activity_scope.__file__).read_bytes(),POLICY.read_bytes(),HYPOTHESES.read_bytes()))


def model_identity():
    from app.shared_contracts.shared_occasion_resources import HASH
    return {'models':models.identity(),'compiler_sha256':identity(),'occasion_catalogue_sha256':HASH,
        'context_hypotheses_sha256':digest(json.loads(HYPOTHESES.read_text())),
        'context_score_policy':POLICY_VERSION,
        'selection':'shared-source-occasion-context-1.0.0'}


def _signature(value):
    from app.infrastructure.security import TOKEN_SECRET
    key=hmac.new(TOKEN_SECRET.encode(),b'active-minilm-source-evidence-v1',hashlib.sha256).digest()
    return hmac.new(key,encode(value),hashlib.sha256).hexdigest()


# Reuse the verified label mapping, score calculation and unchanged thresholds.
from . import semantic_active as previous
def decide(scores,thresholds):
    contexts=json.loads(HYPOTHESES.read_text())['contexts']
    rows=sorted(scores['rows'],key=lambda r:(-min(r['entailment_minus_neutral'],r['entailment_minus_contradiction']),r['context']))
    if len(rows)!=len(contexts) or {r['context'] for r in rows}!=set(contexts):raise ValueError('Incomplete semantic context evidence')
    first,second=rows[:2];support=lambda r:min(r['entailment_minus_neutral'],r['entailment_minus_contradiction'])
    separation=support(first)-support(second)
    accepted=first['entailment_minus_neutral']>=thresholds['entailment_minus_neutral'] and first['entailment_minus_contradiction']>=thresholds['entailment_minus_contradiction'] and separation>=thresholds['context_separation']
    return dict(accepted=accepted,context=first['context'] if accepted else 'none',best_candidate=first['context'],separation=separation,reason='strong_separated_entailment' if accepted else 'insufficient_or_ambiguous_semantic_evidence')


def score(premise,*,purpose=False):
    import torch
    from app.shared_contracts.shared_occasion_resources import data
    contexts=data()['purpose_hypotheses' if purpose else 'contexts']
    if len(contexts)!=22 or not set(models.CONTEXTS)<=set(contexts):raise models.ModelUnavailable('SemanticOntologyMismatch')
    with models.LOCK:
        models.ready();_,tokenizer,model=models.load()
        if next(model.parameters()).device.type!='cpu':raise models.ModelUnavailable('SemanticInterpreterUnavailable')
        labels={str(k).casefold():int(v) for k,v in model.config.label2id.items()}
        if set(labels)!={'entailment','contradiction','neutral'} or len(set(labels.values()))!=3:raise models.ModelUnavailable('SemanticLabelConfigurationMismatch')
        with torch.inference_mode():
            features=tokenizer([premise]*len(contexts),list(contexts.values()),padding=True,truncation=False,return_tensors='pt')
            if features['input_ids'].shape[1]>256:refuse('semantic_context_input_too_long')
            logits=model(**features).logits.tolist()
    rows=[]
    for context,row in zip(contexts,logits):
        e,c,n=(float(row[labels[k]]) for k in ('entailment','contradiction','neutral'))
        if not all(math.isfinite(v) for v in (e,c,n)):raise models.ModelUnavailable('SemanticNonfiniteOutput')
        rows.append(dict(context=context,entailment=e,contradiction=c,neutral=n,entailment_minus_neutral=e-n,entailment_minus_contradiction=e-c))
    return {'labels':labels,'rows':rows}


def score_purpose(premise):
    return score(premise,purpose=True)


def choose(observed,thresholds,*,require_companion_activity=False):
    """Agreeing source projections, not an unrestricted best-of-prompts guess."""
    if observed and observed[0]['frame']['kind']=='complete_reviewer_query':
        contexts={v['decision']['context'] for v in observed if v['decision']['accepted']}
        if len(contexts)>1:return {'accepted':False,'context':'none','reason':'competing_source_projections'}
    if observed and observed[0]['decision']['accepted']:
        # Removing participants changes a group activity's meaning. A strong
        # complete statement has priority over an incomplete counterfactual.
        accepted=[(0,observed[0])]
    else:accepted=[(i,v) for i,v in enumerate(observed) if v['decision']['accepted']]
    contexts={v['decision']['context'] for _,v in accepted}
    if len(contexts)!=1:return {'accepted':False,'context':'none','reason':'insufficient_or_ambiguous_semantic_evidence'}
    context=next(iter(contexts));primary=observed[0]
    if primary['decision']['best_candidate']!=context:return {'accepted':False,'context':'none','reason':'competing_source_projections'}
    primary_row=next(r for r in primary['scores']['rows'] if r['context']==context)
    if primary_row['entailment_minus_contradiction']<thresholds['entailment_minus_contradiction']:
        return {'accepted':False,'context':'none','reason':'source_activity_not_supported'}
    for view in observed:
        if not require_companion_activity or view['frame']['kind']!='activity_without_companion':continue
        row=next(r for r in view['scores']['rows'] if r['context']==context)
        # Removing participants can legitimately reduce entailment (group
        # study depends on classmates). Retain agreement and contradiction
        # protection; one COMPLETE accepted view still has to pass every
        # unchanged absolute threshold and the calibrated separation.
        if view['decision']['best_candidate']!=context or row['entailment_minus_contradiction']<thresholds['entailment_minus_contradiction']:
            return {'accepted':False,'context':'none','reason':'companion_cannot_establish_activity'}
    index=next(i for i,v in accepted if v['decision']['context']==context)
    return {'accepted':True,'context':context,'selected_view':index,'reason':'strong_consistent_source_entailment'}


def resolver(*,evidence=None,diagnostics=None,verify_known=False,feature='assistant',query_source=None):
    def resolve(raw,doc,mapping,context,anchors,coverage,spans,hard,optional,coarse):
        frames,frame_reason=scope.views(doc,mapping['normalized_text'],coverage,feature=feature,query_source=query_source)
        if context!='none' and not verify_known:
            value={'context':context,'provenance':'deterministic','fallback_invoked':False,
                'reason':'grounded_context_preserved','event_token_indices':[],
                'covered_token_indices':[]}
        elif not frames:
            value={'context':context,'provenance':'deterministic' if context!='none' else 'none',
                'fallback_invoked':False,'reason':frame_reason,'event_token_indices':[],'covered_token_indices':[]}
        else:
            pin=policy()
            if pin.get('status')!='calibrated':refuse('semantic_context_policy_unavailable')
            binding={'feature':feature,'query_source':query_source,'raw_sha256':hashlib.sha256(raw.encode()).hexdigest(),'frames':frames,'rule_context':context,
                'model_identity':models.identity(),'policy_sha256':digest(pin),'compiler_sha256':identity()}
            if evidence is None:
                observed=[]
                for frame in frames:
                    scores=score_purpose(frame['premise']) if frame['kind']=='reviewer_source_purpose' else score(frame['premise']);observed.append({'frame':frame,'scores':scores,'decision':decide(scores,pin['thresholds'])})
                decision=choose(observed,pin['thresholds'],require_companion_activity=context!='none')
                payload={**binding,'observations':observed,'decision':decision}
                record={**payload,'signature':_signature(payload)}
            else:
                record=deepcopy(evidence);payload={k:v for k,v in record.items() if k!='signature'}
                if any(record.get(k)!=v for k,v in binding.items()) or not hmac.compare_digest(record.get('signature',''),_signature(payload)):refuse('semantic_source_grounding')
                observed=record['observations']
                if len(observed)!=len(frames) or any(v['frame']!=f or decide(v['scores'],pin['thresholds'])!=v['decision'] for v,f in zip(observed,frames)):refuse('semantic_source_grounding')
                decision=choose(observed,pin['thresholds'],require_companion_activity=context!='none')
                if decision!=record['decision']:refuse('semantic_source_grounding')
            value={'context':decision['context'],'rule_context':context,
                'provenance':'deterministic_semantically_verified' if context!='none' else 'semantic_fallback',
                'fallback_invoked':True,'scope_verified':verify_known,'reason':decision['reason'],'evidence':record,
                'event_token_indices':frames[0]['token_indices'],'covered_token_indices':frames[0]['token_indices']}
            if diagnostics is not None:diagnostics.update(deepcopy(value))
            if decision['accepted'] and not activity_scope.semantic_scope(doc,decision['context']):refuse('semantic_context_clarification')
            if not decision['accepted']:
                if context=='leisure.cinema_outing':refuse('semantic_cinema_venue_clarification')
                refuse('semantic_context_clarification')
            if context!='none' and decision['context']!=context:refuse('semantic_context_collision')
        if diagnostics is not None:diagnostics.update(deepcopy(value))
        return value
    return resolve


def propose(raw,*,diagnostics=None,feature='assistant',parsed_doc=None,query_source=None):
    if feature not in ('assistant','reviewer'):refuse('semantic_invalid_output')
    trace=diagnostics if diagnostics is not None else {}
    try:analysis=source.analyze(raw,resolver=resolver(diagnostics=trace,feature=feature,query_source=query_source),feature=feature,parsed_doc=parsed_doc,query_source=query_source)
    except AttributeRequestError as error:
        # Only an otherwise unconsumed known activity can request semantic
        # scope completion; attributes/operators retain their original refusal.
        if error.reason!='semantic_unaccounted_meaning' or trace.get('context','none')=='none' or trace.get('fallback_invoked'):raise
        analysis=source.analyze(raw,resolver=resolver(diagnostics=trace,verify_known=True,feature=feature,query_source=query_source),feature=feature,parsed_doc=parsed_doc,query_source=query_source)
    analysis['feature']=feature
    if any(unit['kind']=='vague_appearance' for unit in analysis['units']):
        raise garments.RequestClarification('GarmentWordingClarification','semantic_vague_appearance',
            'What kind of look would you prefer, such as casual, smart casual, formal or sporty?',
            established_conditions=analysis['hard'],context=analysis['context'])
    context=analysis['context']
    return {'version':PROPOSAL,'source_text':raw,'source_sha256':hashlib.sha256(raw.encode()).hexdigest(),
        'identity':model_identity(),'analysis':analysis,'selection':{'grounded_candidates':[context] if context!='none' else [],
        'prediction':context,'unrestricted_prediction':None},'slots':{'context':context}}


def checked_analysis(raw,proposal,*,feature='assistant',parsed_doc=None,query_source=None):
    if proposal.get('analysis',{}).get('feature')!=feature:refuse('semantic_source_grounding')
    if type(proposal) is not dict or set(proposal)!=typed.FIELDS or len(encode(proposal))>98304:refuse('semantic_invalid_output')
    if proposal['version']!=PROPOSAL or proposal['source_text']!=raw or proposal['source_sha256']!=hashlib.sha256(raw.encode()).hexdigest() or proposal['identity']!=model_identity():refuse('semantic_source_grounding')
    resolution=proposal['analysis'].get('context_resolution',{})
    analysis=source.analyze(raw,resolver=resolver(evidence=resolution.get('evidence'),verify_known=resolution.get('scope_verified',False),feature=feature,query_source=query_source),feature=feature,parsed_doc=parsed_doc,query_source=query_source)
    analysis['feature']=feature
    if analysis!=proposal['analysis']:refuse('semantic_source_grounding')
    context=analysis['context']
    if proposal['selection']!={'grounded_candidates':[context] if context!='none' else [],'prediction':context,'unrestricted_prediction':None} or proposal['slots']!={'context':context}:refuse('semantic_source_grounding')
    return analysis


def document(raw,proposal):
    analysis=checked_analysis(raw,proposal);resolution=analysis['context_resolution'];context=analysis['context']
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
        compilation='source-projected-executable-minilm-1.1.0',context_provenance=resolution['provenance'],
        fallback_invoked=resolution['fallback_invoked'],context_resolution_reason=resolution['reason'])
    if any(d.get('kind')=='provisional_interview_convention' for d in analysis.get('context_details',[])) and value.get('interview_default'):
        value['interview_default']['message']='The interview type and actual dress code are unspecified. Smart casual is a provisional convention for an ordinary interview, not a verified employer or organiser requirement.'
    if any(u.get('kind')=='conditional_occasion' for u in analysis['units']):value['semantic_metadata']['context_relation']='conditional_requested_occasion'
    from app.application.recommendation import occasion_garment_preferences as categories
    normal=value['normalization'];doc=models.load()[0](normal['normalized_text'])
    excluded=[(u['start'],u['end']) for u in analysis['units'] if u['kind'] in ('hard','optional')]
    value['semantic_metadata']['activity_context']=categories.activity(normal['normalized_text'],doc,proposal['slots']['context'],excluded=excluded,normalization=normal)
    value.pop('revision',None);value['revision']=digest(value)
    return value
