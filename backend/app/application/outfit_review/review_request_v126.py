"""Occasion scenarios retain their source and role, never clothing-rule authority."""
from copy import deepcopy
from . import review_request_v125 as parent,review_request_consolidated as assembler,review_source as source
VERSION='outfit-review-request-1.2.6'
digest=parent.digest


def wearer(token):
    for node in [token,*source.ancestors(token)]:
        subjects=[c for c in node.children if c.dep_ in ('nsubj','nsubjpass')]
        if subjects:
            # Informal first-person contraction in its progressive subject
            # position. No text replacement, new token or changed source span.
            return all(c.lower_ in ('i','we') or c.lower_=='im' and node.tag_=='VBG' for c in subjects)
    return None


def occasion_scope(raw,tokens,field,*,query_witness=None):
    if field!='goal':return None
    markers=[t for t in tokens if t.lower_=='if']
    if len(markers)!=1:return None
    words={t.lower_ for t in tokens};lemmas={t.lemma_.lower() for t in tokens}
    if words & {'unless','except','otherwise','then','either','or','without'} or lemmas & {'keep','retain'} or any(t.dep_=='neg' for t in tokens):return None
    if lemmas & (assembler.OBLIGATIONS|{'wear','forbid','prohibit','buy','purchase','order'}):return None
    marker=markers[0];event=marker.head
    if marker.dep_!='mark' or event.dep_ not in ('advcl','ccomp') or event.pos_ not in ('VERB','AUX') or wearer(event) is not True:return None
    branch=list(event.subtree)
    if any(t!=event and t.pos_ in ('VERB','AUX') and t.dep_=='conj' for t in branch):return None
    ids={t.i for t in branch};query=[t for t in tokens if t.i not in ids]
    if not query or source.root(tokens) in branch:return None
    # A conditional garment/attribute possibility is still unresolved, even
    # when the surrounding question is about appearance.
    if source.selectors(raw,branch) or any(t.lemma_ in source.WHOLE for t in branch):return None
    root=source.root(query);qwords={t.lower_ for t in query};qlemmas={t.lemma_.lower() for t in query}
    question=bool(qwords & {'how','what','would','could','can','does','do','is','are'} or any(t.text=='?' for t in query))
    referent=bool(qlemmas & (source.WHOLE|source.CATEGORIES|set(assembler.AXES)) or qwords & {'this','these','it'})
    appearance=source.appearance_witness(query) or root.lemma_=='be' and bool(qlemmas & {'suitable','appropriate','good','coordinated'})
    appearance=appearance or bool(query_witness and query_witness(query))
    if not(question and referent and appearance):return None
    event_tokens=[t for t in branch if t!=marker and not t.is_punct]
    if not event_tokens:return None
    return dict(tokens=event_tokens,bounds=source.bounds(branch))


def upgrade(value):
    if value['version']==VERSION:return validate(deepcopy(value),value['sources'])
    parent.validate(value,value['sources']);v=deepcopy(value);v['version']=VERSION
    v['parent_scenario_sha256']=value['identity_sha256'];v['identity_sha256']=digest({k:x for k,x in v.items() if k!='identity_sha256'})
    return validate(v,v['sources'])


def interpret(goal,occasion,requirements,**controls):
    if 'occasion_reader' not in controls:
        from .activity_occasion import interpret_for_review
        controls['occasion_reader']=lambda text:interpret_for_review(text,reviewer_query=True,informal_wearer=True).model_dump(mode='json')
    value=parent.interpret(goal,occasion,requirements,occasion_scope=occasion_scope,wearer_reader=wearer,**controls)
    return upgrade(value)


def replay_retained(value):
    # Retained interpretations are not reparsed or given invented model output.
    return upgrade(parent.replay_retained(value))


def validate(value,sources):
    assembler.validate(value,sources,expected_version=VERSION)
    for clause in value['clauses']:
        parent.review_conditions.validate(clause['document']) if clause['document']['grammar_version']==parent.review_conditions.VERSION else None
        if clause['document']['grammar_version']==parent.review_conditions.VERSION and clause['document']['revision']!=digest(dict(source=clause['source']['text'],document={k:v for k,v in clause['document'].items() if k!='revision'})):raise ValueError('Reviewer condition identity changed')
    return value
