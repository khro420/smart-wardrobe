"""Review-only extractive activity semantics. Never an Assistant context policy.

spaCy binds source predicates/actors; the existing pretrained CPU NLI model
classifies broad domains. No sport-name registry or generated garment facts.
"""
from hashlib import sha256
from pathlib import Path
import json
from typing import Literal
from pydantic import Field, model_validator
from .occasion import Occasion, OccasionUnavailable, interpret as interpret_legacy
from .contract import Frozen

VERSION='outfit-review-occasion-1.1.0'
HYPOTHESES={
    'athletic_activity':'The activity is sports or physical exercise.',
    'social_activity':'The activity is socializing or a social gathering.',
    'academic_activity':'The activity is studying or an educational event.',
    'professional_activity':'The activity is work or a business event.',
    'ceremonial_activity':'The activity is a wedding or ceremony.',
    'creative_activity':'The activity is arts, crafts, or a creative workshop.',
    'travel_activity':'The activity is travelling or sightseeing.',
    'general_activity':'The person is describing an understandable real-world activity or occasion.',
}
SPEECH={'review','evaluate','assess','rate','wear','dress','look','recommend','suggest','help'}
APP_REQUEST={'review','evaluate','assess','rate'}
PLANNING={'go','head','plan','intend','want','like','need'}
MODALITY={'need','require','prefer','want'}
WATCHING={'watch','observe','spectate'}
ROLES={'candidate','interviewer','presenter','attendee','guest','player','coach','referee','bride','groom'}


class SourceSpan(Frozen):
    start:int=Field(ge=0)
    end:int=Field(gt=0)
    text:str=Field(min_length=1,max_length=1600)


class ActivityOccasion(Occasion):
    version:Literal['outfit-review-occasion-1.1.0']=VERSION
    activity:SourceSpan
    activity_class:Literal['athletic_activity','social_activity','academic_activity','professional_activity','ceremonial_activity','creative_activity','travel_activity','general_activity']
    role_source:tuple[SourceSpan,...]=Field(max_length=8)
    excluded_activities:tuple[SourceSpan,...]=Field(max_length=8)
    qualifiers:tuple[SourceSpan,...]=Field(max_length=16)
    requirement_sources:tuple[SourceSpan,...]=Field(max_length=16)
    semantic_model:dict
    classification_logits:dict[str,tuple[float,...]]
    appearance_only:Literal[True]=True

    @model_validator(mode='after')
    def source_binding(self):
        for span in (self.activity,*self.role_source,*self.excluded_activities,*self.qualifiers,*self.requirement_sources):
            if not 0<=span.start<span.end<=len(self.original_text) or self.original_text[span.start:span.end]!=span.text:
                raise ValueError('Activity source span differs from the exact request')
        explicit={json.loads(x)['request'].get('formality') for x in self.requirements}
        explicit.discard(None)
        if len(explicit)>1 or self.formality!=next(iter(explicit),None):
            raise ValueError('Formality must come from a validated explicit requirement')
        if self.context!='review.'+self.activity_class or self.dress_code is not None:
            raise ValueError('A broad activity cannot invent a dress-code policy')
        if self.interpretation_sha256!=identity_hash(self.model_dump(mode='json',exclude={'interpretation_sha256'})):
            raise ValueError('Activity interpretation changed')
        return self


def identity_hash(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def _classify(text, models):
    import torch
    syntax,tokenizer,model=models.load()
    names=list(HYPOTHESES)
    with models.LOCK,torch.inference_mode():
        inputs=tokenizer([text]*len(names),list(HYPOTHESES.values()),padding=True,truncation=False,return_tensors='pt')
        if inputs['input_ids'].shape[1]>256:
            raise ValueError('Describe a shorter activity; source meaning must not be truncated')
        logits=model(**inputs).logits.tolist()
    # Use the pinned model's learned entailment decision, not invented accuracy
    # confidence or a minimum score presented as calibration.
    labels={str(v).lower():int(k) for k,v in model.config.id2label.items()}
    entail=labels['entailment']
    candidates=[n for n,row in enumerate(logits) if names[n]!='general_activity' and max(range(len(row)),key=row.__getitem__)==entail]
    if not candidates:
        fallback=names.index('general_activity')
        if max(range(len(logits[fallback])),key=logits[fallback].__getitem__)!=entail:
            raise ValueError('The activity cannot be classified confidently enough for review')
        index=fallback
    else:index=max(candidates,key=lambda n:logits[n][entail]-max(v for k,v in enumerate(logits[n]) if k!=entail))
    return names[index],{name:tuple(round(float(x),7) for x in row) for name,row in zip(names,logits)}


def _broad(raw,*,reviewer_query=False,informal_wearer=False):
    from app.development.mixed_wardrobe import semantic_model as models,semantic_appearance
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    from app.application.nlp.compositional_input_v1 import normalize
    from app.application.nlp.natural_input_v1 import original_span
    if type(raw) is not str or not raw.strip() or len(raw)>500:
        raise ValueError('Describe one activity in at most500 characters')
    normalization=normalize(raw)
    with models.LOCK:
        models.ready();syntax,_,_=models.load();doc=syntax(normalization['normalized_text'])
    if any(t.lower_ in {'if','unless','whether','maybe','perhaps','might','either'} for t in doc):
        raise ValueError('Clarify one activity and role; conditional or alternative occasions are unresolved')
    def span(tokens):
        tokens=list(tokens)
        a=min(t.idx for t in tokens);b=max(t.idx+len(t) for t in tokens)
        return SourceSpan(**original_span(normalization,a,b))
    def actor(t):
        for node in (t,*t.ancestors):
            if node!=t and node.lemma_ in APP_REQUEST and t.dep_ in ('pcomp','xcomp','advcl'):
                return None  # The wearer purpose, not an action by the reviewer.
            subjects=[x for x in node.children if x.dep_ in ('nsubj','nsubjpass')]
            if subjects:
                if reviewer_query and node.lemma_ in ('work','match','suit','look','be') and all(x.lemma_ in ('outfit','clothes','clothing','combination') for x in subjects):return None
                return all(x.lower_ in ('i','we') or x.lower_=='im' and node.tag_=='VBG' for x in subjects) if informal_wearer else any(x.lower_ in ('i','we') for x in subjects)
        return None
    def negative(t):
        chain=[t,*[p for p in t.ancestors if p.lemma_ in PLANNING]]
        return any(x.dep_=='neg' or x.lower_ in ('no','never') for node in chain for x in node.children)
    def requirement(t):
        return (t.lemma_ in MODALITY or any(c.tag_=='MD' and c.lemma_ in ('must','shall') for c in t.children)) and not any(c.dep_ in ('xcomp','ccomp') and c.pos_=='VERB' for c in t.children)
    roots=[s.root for s in doc.sents]
    for t in roots:
        if reviewer_query and t.lemma_ in ('work','match','suit','look','be') and actor(t) is None:continue
        if t.lemma_ in APP_REQUEST:continue
        if actor(t) is False or actor(t) is None and t.lemma_ not in SPEECH and t.tag_!='VBG':
            raise ValueError('State the wearer activity, rather than asking the assistant to perform an action')
    predicates=[t for t in doc if t.pos_ in ('VERB','AUX') and t.dep_ in ('ROOT','xcomp','ccomp','advcl','conj','pcomp')]
    if any(actor(t) is False and t.lemma_ not in SPEECH and
           (any(c.lower_=='you' for c in t.children) or any(p.lemma_ in MODALITY for p in t.ancestors)) for t in predicates):
        raise ValueError('An instruction for another actor is not a wearer activity')
    requirements=[t for t in predicates if requirement(t)]
    if len(requirements)>1:
        raise ValueError('Combine or clarify the explicit requirements in one clause')
    if any(t.lower_=='or' and not any(r in t.ancestors for r in requirements) for t in doc):
        raise ValueError('Clarify one activity and participant role rather than alternatives')
    events=[t for t in predicates if not requirement(t) and t.lemma_ not in SPEECH and actor(t) is not False]
    # Control verbs describe a plan for their child event, not a second occasion.
    events=[t for t in events if not(t.lemma_ in PLANNING and any(x in events for x in t.children))]
    # Embedded third-person actions stay inside their controlling observation.
    events=[t for t in events if not any(p in events and p.lemma_ in WATCHING for p in t.ancestors)]
    positive=[t for t in events if not negative(t)]
    excluded=[t for t in events if negative(t)]
    if len(positive)!=1:
        raise ValueError('State one clear activity; independent or conflicting occasions need clarification')
    event=positive[0]
    if any(t.lemma_==event.lemma_ for t in excluded):
        raise ValueError('The activity is both requested and negated')
    event_tokens=[t for t in event.subtree if t.pos_ not in ('PUNCT','CCONJ') and not any(r==t or r in t.ancestors for r in requirements)]
    if not any(t.pos_ in ('NOUN','PROPN','VERB') and t.lemma_ not in PLANNING|SPEECH|{'event','occasion','thing','something','activity','outfit','clothes','clothing'} for t in event_tokens):
        raise ValueError('Name the activity or event')
    activity=span(event_tokens)
    requirement_sources=[];requirements_json=[]
    for r in requirements:
        source=span(r.subtree)
        try:
            document=semantic_appearance.document(source.text,semantic_appearance.propose(source.text))
        except (ValueError,AttributeRequestError) as exc:
            if isinstance(exc,models.ModelUnavailable):raise
            raise ValueError('The explicit requirement cannot be interpreted safely') from exc
        requirement_sources.append(source)
        requirements_json.append(json.dumps({'source':source.model_dump(),'request':document['request'],
            'hard_intent':document.get('hard_intent'),'optional':document.get('optional')},sort_keys=True))
    # Sartorial modifiers attached to activity nouns cannot acquire authority
    # merely by falling inside a broad event span. Retain only independently
    # understood garment clauses; refuse unrepresented embedded descriptions.
    for chunk in doc.noun_chunks:
        if chunk.root.lemma_ in models.GARMENTS and chunk.root.lemma_ not in {'outfit','clothes','clothing'}:
            if not any(r==chunk.root or r in chunk.root.ancestors for r in requirements):
                raise ValueError('Separate the garment requirement from the activity so its scope is clear')
    category,logits=_classify(activity.text,models)
    role_tokens=[t for t in doc if t.lower_ in ROLES and
        (t.dep_=='pobj' and t.head.lower_=='as' or t.dep_=='attr' and actor(t) is True)]
    role_values={t.lower_ for t in role_tokens}
    if len(role_values)>1:raise ValueError('Conflicting participant roles')
    if any(t.lemma_=='interview' for t in doc) and not role_values & {'candidate','interviewer'}:
        raise ValueError('Specify candidate or interviewer role')
    role=next(iter(role_values),'unspecified')
    if event.lemma_ in WATCHING:role='spectator';role_tokens=[event]
    elif role=='unspecified' and category=='athletic_activity':
        if event.lemma_ in PLANNING|{'attend','have','be','visit'}:
            # A purpose complement is active participation; attendance at a
            # sporting event alone does not establish player vs spectator.
            if not any(t.dep_=='pobj' and t.head.lemma_=='for' for t in event.subtree):
                raise ValueError('Clarify whether you will participate or watch')
        role='participant';role_tokens=[event]
    covered={t.i for t in event_tokens}
    for r in (*requirements,*excluded):covered.update(t.i for t in r.subtree)
    covered.update(t.i for t in role_tokens)
    for t in doc:
        if t.i in covered or t.is_punct or t.is_space:continue
        if t.pos_ in ('DET','PRON','AUX','ADP','CCONJ','SCONJ','PART'):continue
        if t.lemma_ in SPEECH|PLANNING|{'outfit','clothes','clothing','please','hey','be'} or reviewer_query and t in roots and t.lemma_ in ('work','match','suit'):continue
        raise ValueError('Meaning outside the activity or explicit requirement remains unresolved')
    qualifiers=[span(t.subtree) for t in event_tokens if t.dep_ in ('prep','advmod')]
    model_identity=models.identity()
    model_identity.update(ontology_sha256=identity_hash(HYPOTHESES),adapter=VERSION,
        activity_adapter_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),normalization=normalization['version'])
    explicit={json.loads(x)['request'].get('formality') for x in requirements_json};explicit.discard(None)
    if len(explicit)>1:raise ValueError('Conflicting explicit formality requirements')
    value=dict(version=VERSION,original_text=raw,context='review.'+category,role=role,dress_code=None,formality=next(iter(explicit),None),
        grammar='review-activity-semantics-1.0.0',requirements=tuple(requirements_json),inferred_dress_code=False,
        activity=activity.model_dump(),activity_class=category,role_source=tuple(span([t]).model_dump() for t in role_tokens),
        excluded_activities=tuple(span(t.subtree).model_dump() for t in excluded),
        qualifiers=tuple(x.model_dump() for x in qualifiers),requirement_sources=tuple(x.model_dump() for x in requirement_sources),
        semantic_model=model_identity,classification_logits=logits,appearance_only=True)
    return ActivityOccasion(**value,interpretation_sha256=identity_hash(value))


def interpret_for_review(raw,*,reviewer_query=False,informal_wearer=False):
    """Keep accepted legacy meanings exact; broaden only this review adapter."""
    try:return interpret_legacy(raw)
    except OccasionUnavailable:raise
    except ValueError:pass
    from app.development.mixed_wardrobe.semantic_model import ModelUnavailable
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    try:return _broad(raw,reviewer_query=reviewer_query,informal_wearer=True) if informal_wearer else _broad(raw,reviewer_query=True) if reviewer_query else _broad(raw)
    except ModelUnavailable:
        raise OccasionUnavailable('The existing local semantic models are unavailable') from None
    except AttributeRequestError:
        raise ValueError('The activity or an explicit requirement remains unresolved') from None
