"""Source views and references, shared by the consolidated inactive reviewer.

No request interpretation, models, normalization/reparse or legacy fallback.
All token offsets remain in the original field; views never invent syntax.
"""
from . import review_request as language
from .contract import ROLE
from .observation_v11 import Category
from typing import get_args
CATEGORIES=frozenset(get_args(Category))-{'unknown'}
ROLES={**ROLE,'jersey':'upper','socks':'hosiery'}
WHOLE={'outfit','clothes','clothe','clothing','combination','piece','garment','item','look','appearance','ensemble'}


def optional_condition(tokens):
    """A feasibility hedge on a preference is not a hypothetical garment."""
    return any(t.lower_=='if' for t in tokens) and not any(t.lower_ in ('unless','except') for t in tokens) and any(t.lemma_=='prefer' for t in tokens) and all(
        t.lower_!='if' or t.head.lemma_=='possible' and all(c.pos_ in ('SCONJ','AUX','PUNCT') for c in t.head.children)
        for t in tokens)


def speech_hypothetical(tokens,improve):
    conditions=[t.head for t in tokens if t.lower_=='if']
    return bool(conditions) and not any(t.lower_ in ('unless','except') for t in tokens) and root(tokens).lemma_ in improve and all(
        t.lemma_ in improve and any(c.dep_=='nsubj' and c.lower_=='you' for c in t.children)
        and all(c.pos_ in ('DET','PRON','AUX','ADP','SCONJ','PART','PUNCT','SPACE') or c.lemma_ in WHOLE|improve for c in t.subtree)
        for t in conditions)


def appearance_witness(tokens,*,semantic_support=False):
    """Bounded session deixis + appearance predicate, never NLI-only authority."""
    lemmas={t.lemma_ for t in tokens};words={t.lower_ for t in tokens}
    referent=bool(lemmas & (WHOLE|CATEGORIES|{'wear','improve','improvement','suggest','suggestion','adjust','change','colour','color','style','pattern','layering'}) or words & {'this','these','it'})
    nouns=WHOLE|CATEGORIES|{'opinion','take','review','check','colour','color','style','pattern','print','layer','layering','sleeve','shirt','improvement','suggestion','advice','change','coordination','compatibility'}
    if not referent or any(t.pos_ in ('NOUN','PROPN') and t.lemma_ not in nouns for t in tokens):return False
    verbs=language.REVIEW|{'give','get','think','seem','come','wear','say','check','feel','take','go','make','adjust','refine','like','want','help','compare','confirm'}
    if any(t.pos_=='VERB' and t.lemma_ not in verbs for t in tokens):return False
    return bool(semantic_support or lemmas & (language.REVIEW|{'check','opinion','take','seem','adjust','help','refine','compare','say'}) or 'come' in lemmas and 'across' in words or 'go' in lemmas and 'together' in words)


def axis_reference(tokens,axes):
    """Current outfit's named appearance axis, with a relationship predicate.

    Surface inflection is bounded by the existing axes; arbitrary noun subjects,
    possessors and attribute-identification questions remain outside this frame.
    """
    named=[t for t in tokens if t.lower_.removesuffix('s') in axes]
    if not named or any(t.lower_ in ('what','which','whose') for t in tokens):return False
    if any(t.dep_=='poss' and t.lower_ not in ('my','our','its') for t in tokens):return False
    allowed=WHOLE|CATEGORIES|set(axes)|{'coordination','compatibility'}
    if any(t.pos_ in ('NOUN','PROPN') and t.lemma_ not in allowed and t not in named for t in tokens):return False
    return any(t.lemma_ in ('match','coordinate','work','compare') for t in tokens)

def ancestors(token):
    result=[]
    while token.head!=token and token.head not in result:result.append(token.head);token=token.head
    return result

def bounds(tokens):return min(t.idx for t in tokens),max(t.idx+len(t) for t in tokens)

def root(tokens):
    ids={t.i for t in tokens}
    return next((t for t in tokens if t.head==t or t.head.i not in ids),tokens[0])

def wearer(token):
    for node in [token,*ancestors(token)]:
        subjects=[c for c in node.children if c.dep_ in ('nsubj','nsubjpass')]
        if subjects:return all(c.lower_ in ('i','we') for c in subjects)
    return None

def units(raw,doc):
    # Independent finite or imperative clauses only. Never noun/attribute OR.
    result=[]
    for sentence in doc.sents:
        tokens=list(sentence);a,b=bounds(tokens)
        protected=any(t.text in ('"','\u201c','\u201d') or t.lower_ in ('if','unless') for t in tokens)
        if protected:result.append(tokens);continue
        cuts={t.idx+len(t) for t in tokens if t.text==';'}
        for t in tokens:
            qualifier=(t.lemma_=='require' and any(c.dep_=='neg' for c in t.children) or t.lemma_=='be' and any(c.lemma_=='optional' for c in t.children)) and any(c.lemma_ in ('it','that') for c in t.children)
            qualifier=qualifier or t.lemma_=='be' and any(c.lemma_=='optional' for c in t.children) and not any(c.dep_ in ('nsubj','nsubjpass') for c in t.children)
            if t.dep_=='conj' and t.pos_ in ('VERB','AUX') and not qualifier:
                branch=list(t.subtree)
                if any(c.dep_ in ('nsubj','csubj') for c in t.children) or t.tag_ in ('VB','VBP'):cuts.add(min(c.idx for c in branch))
            # A nominally tagged finite conjunct may still have its own
            # subject and auxiliary. Preserve this independent clause too.
            elif t.dep_=='conj' and any(c.dep_=='nsubj' for c in t.children) and any(c.pos_=='AUX' for c in t.children):cuts.add(min(c.idx for c in t.subtree))
        points=[a,*sorted(p for p in cuts if a<p<b),b]
        for left,right in zip(points,points[1:]):
            part=[t for t in tokens if left<=t.idx<right]
            while part and (part[0].is_punct or part[0].lower_ in ('and','but')):part.pop(0)
            while part and (part[-1].text in (',',';') or part[-1].lower_ in ('and','but')):part.pop()
            if part:result.append(part)
    return result

def selectors(raw,doc):
    from typing import get_args
    from .observation_v11 import Category
    from app.application.nlp.compositional_request_v1 import NOUNS
    categories=CATEGORIES
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    descriptors=descriptor_matches(raw)
    rows=[]
    import re
    ranges=[]
    for category in sorted(categories):
        if '_' not in category:continue
        pattern=r'(?<!\w)'+r'[- ]+'.join(re.escape(s) for s in category.split('_'))+r'(s)?(?!\w)'
        for match in re.finditer(pattern,raw,re.I):
            if not doc or not bounds(doc)[0]<=match.start()<match.end()<=bounds(doc)[1]:continue
            rows.append(dict(role=ROLES.get(category,'unknown'),category=category,start=match.start(),end=match.end(),text=match.group(),plural=bool(match.group(1)),reference_attributes=[]));ranges.append(match.span())
    for t in doc:
        if any(a<=t.idx<t.idx+len(t)<=b for a,b in ranges):continue
        if t.pos_ not in ('NOUN','PROPN') or t.lower_ in WHOLE:continue
        name=t.lower_;lemma=t.lemma_.lower()
        if name in ('top','tops','bottom','bottoms'):
            selector=dict(role='upper' if name.startswith('top') else 'lower',category=None)
        elif name in categories or lemma in categories:
            category=name if name in categories else lemma
            selector=dict(role=ROLES.get(category,'unknown'),category=category)
        elif name in NOUNS:
            role,category=NOUNS[name]
            if category not in categories:continue  # No speculative taxonomy bridge.
            selector=dict(role=role,category=category)
        else:continue
        selector.update(start=t.idx,end=t.idx+len(t),text=t.text,plural=t.tag_=='NNS')
        modifier_indices={c.i for c in t.children if c.dep_ in ('amod','compound')}
        selector['reference_attributes']=[dict(attribute=f,value=v.replace(' ','_') if isinstance(v,str) else v,start=a,end=b,text=raw[a:b]) for a,b,f,v in descriptors if any(c.i in modifier_indices and a<=c.idx<c.idx+len(c)<=b for c in doc)]
        rows.append(selector)
    return rows


def targets(raw,doc):
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    rows=[];tokens=list(doc)
    styles=[(a,b,v.replace(' ','_')) for a,b,f,v in descriptor_matches(raw) if f=='style']
    for t in tokens:
        direction=next((c.lower_ for c in t.children if c.lower_ in ('more','less')),None)
        if direction is None and t.tag_=='JJR':direction='more'
        if direction is None:continue
        found=next(((a,b,v) for a,b,v in styles if a<=t.idx<t.idx+len(t)<=b),None)
        if found:value=found[2];kind='style'
        elif len(language.style_descriptors(t.lemma_))==1:value=language.style_descriptors(t.lemma_)[0][2];kind='style'
        elif t.lemma_ in ('coordinated','coordinate','cohesive','busy','professional','relaxed','consistent','put_together'):
            value=t.lower_;kind='pattern' if value=='busy' else 'professional' if value=='professional' else 'coordination' if value in ('coordinated','coordinate','cohesive','consistent','put_together') else 'relative_description'
        else:continue
        markers=[c.idx for c in t.children if c.lower_ in ('more','less')]
        rows.append(dict(style=value if kind=='style' else None,value=value,direction=direction,kind=kind,mandatory=False,start=min([found[0] if found else t.idx,*markers]),end=found[1] if found else t.idx+len(t)))
    return rows

