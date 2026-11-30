"""Post-validation development revision; never reported as fresh accuracy."""
import hashlib
from pathlib import Path
from app.development.mixed_wardrobe import semantic_structured as typed
from app.domain.value_objects.attribute_conditions import AttributeConditions,digest,AttributeRequestError
from app.domain.value_objects.attribute_selection_evidence import AttributeIntent
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy
from app.application.nlp.natural_input_v1 import original_span
from . import candidate as frozen,verified_source,semantic_intent,verified_semantics,next_binding,next_actions,framing,issues,soft_selection,coverage
from .issues import ImplementationLimit,GenuineAmbiguity,RequirementConflict

VERSION='recommender-model-assisted-development-0.3.1'

def prepare(raw,doc):
    from . import next_actions,next_binding
    from app.application.nlp.compositional_input_v1 import normalize
    if doc.text!=normalize(raw)['normalized_text']:raise ValueError('Changed semantic source')
    work=list(doc.text)
    for a,b in next_actions.analyze(doc,doc.text)['mask_spans']:
        for i in range(a,b):
            if work[i] not in ',;.!?':work[i]=' '
    return semantic_intent.plan(raw,doc,next_binding.garments(''.join(work),doc))

def identity():
    return hashlib.sha256(VERSION.encode()+bytes.fromhex(frozen.identity())+Path(__file__).read_bytes()+b''.join(Path(m.__file__).read_bytes() for m in (verified_source,semantic_intent,verified_semantics,next_binding,next_actions,framing,issues,soft_selection))).hexdigest()

def interpret(raw,doc,*,evidence=None,nli_prediction=None):
    if nli_prediction not in (*typed.semantic_model.CONTEXTS,None):raise ValueError('Unregistered NLI context')
    # Reuse the Reviewer's distinction between unverified properties and missing
    # occasion information; these are capabilities, not user ambiguity.
    from app.application.outfit_review.review_request_consolidated import UNSUPPORTED
    if any(t.lemma_ in UNSUPPORTED and t.head.lemma_ in ('keep','guarantee','ensure','feel') or t.lemma_=='tall' and t.head.lemma_=='look' for t in doc):raise ImplementationLimit('unverified_physical_property')
    if verified_semantics.own_wedding(doc):raise ImplementationLimit('non_guest_wedding_policy_unavailable')
    try:analysis=verified_source.analyze(raw,doc,evidence)
    except (ImplementationLimit,GenuineAmbiguity):raise
    except coverage.Clarification as e:
        error=ImplementationLimit('unimplemented_source_units');error.ledger=e.ledger;raise error from e
    except AttributeRequestError as e:
        if e.status=='AttributeConflict':raise RequirementConflict(e.reason) from e
        if e.reason in ('semantic_role_clarification','semantic_clarification_required'):
            raise GenuineAmbiguity(e.reason) from e
        raise ImplementationLimit(e.reason) from e
    return compile_analysis(raw,analysis,doc,nli_prediction=nli_prediction)

def compile_analysis(raw,analysis,doc,*,nli_prediction=None):
    grammar=identity();context=analysis['context']
    proposal=dict(version=VERSION,source_text=raw,source_sha256=hashlib.sha256(raw.encode()).hexdigest(),identity=dict(compiler_sha256=grammar,models=typed.semantic_model.identity()),analysis=analysis,
        selection=dict(grounded_candidates=[context] if context!='none' else [],prediction=context,unrestricted_prediction=nli_prediction),slots=dict(context=context))
    result=typed.compile_graph(raw,analysis,proposal)
    result.update(version=VERSION,grammar_version=VERSION,grammar_sha256=grammar,research_only=True,publication='withheld')
    if analysis['hard']:result['hard_intent']=AttributeIntent.capture(analysis['normalization']['normalized_text'],None,AttributeConditions.from_dict(analysis['hard']),analysis['hard_spans'],grammar,AttributeEvidencePolicy.load().sha256).to_dict()
    wishes=analysis['wishes']
    for wish in wishes:
        source=wish['source'];mapping=analysis['normalization']
        source['original_marker']=original_span(mapping,*source['marker_span'])
        source['original_garment']=original_span(mapping,*source['garment_span'])
        source['original_predicates']=[original_span(mapping,a,b) for p in wish['predicates'] for a,b in p['locations']]
    soft_selection.validate(wishes)
    result['model_context_resolution']=analysis['semantic_context_resolution']
    result['soft_wishes']=wishes;result['semantic_metadata']['coverage_ledger']=analysis['coverage_ledger']
    result['requires_parent_context']=any(t.lemma_=='instead' and t.dep_=='advmod' and t.head.lemma_ in ('prefer','love','wish') for t in doc) or bool(wishes) and any(t.lemma_=='also' for t in doc) and not any(t.pos_=='VERB' for t in doc)
    result.pop('revision',None);result['revision']=digest(result)
    return result
