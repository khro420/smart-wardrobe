"""Source-covered review intents; existing typed compiler owns clothing clauses.

Lazy reuse of installed spaCy/MiniLM. No model, ontology or Assistant changes.
Review questions are observations requested, never garment evidence or dress codes.
"""
from hashlib import sha256
from pathlib import Path
import json

VERSION='outfit-review-request-1.0.0'
REVIEW={'review','assess','evaluate','rate','suit','look','work','match','coordinate','improve','change','suggest'}
REFERENTS={'outfit','clothes','clothing','combination','piece','colour','color','style','look','improvement','change','appearance'}
SCAFFOLD=REFERENTS|{'appropriate','suitable','coordinated','together','well','good','better','overall','please','wear','wearing','current'}
FUNCTION={'DET','PRON','AUX','ADP','CCONJ','SCONJ','PART','PUNCT','SPACE'}


def digest(value):return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def validate(value,sources):
    if value['version']!=VERSION or value['sources']!=sources:
        raise ValueError('Review interpretation belongs to another request')
    expected=digest({k:v for k,v in value.items() if k!='identity_sha256'})
    if value['identity_sha256']!=expected:raise ValueError('Review interpretation identity changed')
    for group in ('intents','clauses','occasions','unresolved'):
        for entry in value[group]:
            source=entry['source'];raw=sources[source['field']];a=source['start'];b=source['end']
            if type(a) is not int or type(b) is not int or not 0<=a<=b<=len(raw) or raw[a:b]!=source['text']:
                raise ValueError('Review interpretation has a changed source span')
    if value['fully_interpreted']!= (not value['unresolved']):raise ValueError('Review coverage differs from unresolved source details')
    return value


def parse(text):
    from app.development.mixed_wardrobe import semantic_model as models
    with models.LOCK:
        models.ready();syntax,_,_=models.load();return syntax(text)


def compile_clause(text):
    from app.development.mixed_wardrobe import semantic_appearance as semantic
    return semantic.document(text,semantic.propose(text))


def activity(text):
    from .activity_occasion import interpret_for_review
    return interpret_for_review(text).model_dump(mode='json')


def style_descriptors(text):
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    return [(a,b,value.replace(' ','_')) for a,b,field,value in descriptor_matches(text) if field=='style']


def appearance_clause(raw,tokens,root):
    """Own explicit whole-outfit style preference when the generation compiler
    cannot represent review preference wording. No garment-level broadening."""
    if root.lemma_ not in ('prefer','want','need','require','like'):return None
    subjects=[t for t in root.children if t.dep_=='nsubj']
    if len(subjects)!=1 or subjects[0].lower_ not in ('i','we'):return None
    if any(t.dep_=='neg' or t.lower_ in ('if','unless','either') for t in tokens):return None
    a=min(t.idx for t in tokens);b=max(t.idx+len(t) for t in tokens)
    try:styles=[(start,end,value) for start,end,value in style_descriptors(raw) if a<=start<end<=b]
    except (OSError,ValueError):return None
    if not styles:return None
    indices={t.i for t in tokens if any(start<=t.idx<t.idx+len(t)<=end for start,end,_ in styles)}
    for token in (t for t in tokens if t.i in indices):
        node=token;seen=set()
        while node!=root:
            if node.i in seen or node.dep_ not in ('amod','compound','conj','acomp','attr','dobj','obj','xcomp'):
                return None
            seen.add(node.i);node=node.head
            if node!=root and node.pos_=='VERB' and node.lemma_!='look':return None
    # Only an outfit/look/style object or its appearance complement binds the
    # preference to the whole outfit. Shirt/shorts etc stay with the compiler.
    if not any(t.lemma_ in ('outfit','look','style','appearance') for t in tokens):return None
    if any(t.pos_ in ('NOUN','PROPN') and t.lemma_ not in ('outfit','look','style','appearance') for t in tokens):return None
    allowed={root.lemma_,'look','outfit','style','appearance','please'}
    if any(t.i not in indices and t.pos_ not in FUNCTION and t.lemma_ not in allowed for t in tokens):return None
    if len(styles)>1 and not any(t.lower_=='or' for t in tokens):return None
    if any(t.lower_=='and' for t in tokens):return None
    if root.lemma_=='like' and not any(t.lemma_=='would' for t in root.children):return None
    predicate=dict(attribute='style',operator='contains_any',values=list(dict.fromkeys(value for _,_,value in styles)))
    optional=root.lemma_ in ('prefer','like')
    slot=dict(role='all_selected',quantifier='all_present')
    document=dict(request={},grammar_version='review-appearance-slot-1.0.0',hard_intent=None,
        optional={**slot,'predicates':[predicate]} if optional else None)
    if not optional:document['hard_intent']=dict(conditions=dict(groups=[{**slot,'conditions':[predicate]}]))
    document['revision']=digest(dict(source=raw[a:b],styles=styles,document=document))
    return document


def interpret(goal,occasion,requirements,*,parser=None,compiler=None,occasion_reader=None):
    supplied_parser=parser is not None
    parser=parser or parse;compiler=compiler or compile_clause;occasion_reader=occasion_reader or activity
    sources=dict(goal=goal,occasion=occasion,requirements=requirements)
    if supplied_parser:syntax_identity=dict(test_dependency_parser=True)
    else:
        from app.development.mixed_wardrobe.semantic_model import identity
        try:syntax_identity=identity()  # Existing static manifest, not a model load.
        except (OSError,ValueError):syntax_identity=dict(unavailable=True)
    result=dict(version=VERSION,sources=sources,intents=[],clauses=[],occasions=[],unresolved=[],fully_interpreted=False,
        syntax_identity=syntax_identity,adapter_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    def span(field,a,b):return dict(field=field,start=a,end=b,text=sources[field][a:b])
    def unresolved(field,a,b,reason):result['unresolved'].append(dict(source=span(field,a,b),reason=reason))
    if syntax_identity.get('unavailable'):
        for field,raw in sources.items():
            if raw.strip():unresolved(field,0,len(raw),'Local language model information is unavailable; interpretation was not attempted')
        result['identity_sha256']=digest(result);return result
    def compiled(field,a,b,optional=False):
        try:doc=compiler(sources[field][a:b])
        except ValueError:return False
        result['clauses'].append(dict(source=span(field,a,b),document=doc,optional=optional))
        hard=doc.get('hard_intent') or {}
        predicates=[p for group in (hard.get('conditions') or {}).get('groups',[]) for p in group.get('conditions',[])]
        result['intents'].append(dict(kind='desired_appearance' if any(p.get('attribute')=='style' for p in predicates) else 'clothing_requirement',source=span(field,a,b),covered=True))
        return True
    for field in ('goal','requirements'):
        raw=sources[field]
        if not raw.strip():continue
        if len(raw)>3000:
            unresolved(field,0,len(raw),'Describe a shorter request without omitting requirements');continue
        try:doc=parser(raw)
        except ValueError:
            unresolved(field,0,len(raw),'Local language interpretation unavailable');continue
        for sentence in doc.sents:
            tokens=list(sentence);a=min(t.idx for t in tokens);b=max(t.idx+len(t) for t in tokens)
            root=sentence.root
            wrapper=root.lemma_=='help' and any(t.lemma_ in REVIEW and t.dep_=='xcomp' for t in root.children)
            if field=='requirements' or root.lemma_.lower() not in REVIEW and not wrapper:
                if compiled(field,a,b):continue
                style=appearance_clause(raw,tokens,root)
                if style is not None:
                    result['clauses'].append(dict(source=span(field,a,b),document=style,optional=style['optional'] is not None))
                    result['intents'].append(dict(kind='desired_appearance',source=span(field,a,b),covered=True));continue
                unresolved(field,a,b,'I could not reliably interpret this clothing condition or request');continue
            # Review operations must actually concern the current outfit. A
            # purchase/action addressed to another actor never gains authority.
            implicit=root.lemma_ in ('improve','change') and not any(t.dep_ in ('dobj','obj') and t.pos_ not in ('PRON','DET') for t in root.children)
            if not implicit and not any(t.lemma_.lower() in REFERENTS or t.lower_ in ('this','these','it') for t in tokens):
                unresolved(field,a,b,'Identify the outfit being reviewed');continue
            if any(t.dep_=='neg' or t.lower_ in ('if','unless','either','than') or t.tag_ in ('JJR','RBR') for t in tokens):
                unresolved(field,a,b,'Negated, conditional, alternative or comparative review scope needs clarification');continue
            covered=set();event_tokens=set()
            # A purpose/occasion dependent is interpreted independently on its
            # exact source text. No canonical-English reparse or label forcing.
            for token in tokens:
                if token.dep_!='prep' or token.lemma_.lower() not in ('for','at','to'):continue
                if token.head.lemma_.lower() not in REVIEW|{'appropriate','suitable'}:continue
                children=[t for t in token.children if t.dep_ in ('pobj','pcomp')]
                if len(children)!=1:continue
                branch=list(children[0].subtree)
                if not branch or any(t.lemma_.lower() in ('occasion','activity','situation') for t in branch):continue
                start=min(t.idx for t in branch);end=max(t.idx+len(t) for t in branch)
                try:value=occasion_reader(raw[start:end])
                except ValueError:
                    unresolved(field,start,end,'Activity or participant role remains ambiguous');continue
                result['occasions'].append(dict(source=span(field,start,end),interpretation=value))
                event_tokens.update(t.i for t in branch);covered.update(t.i for t in branch);covered.add(token.i)
            for token in tokens:
                if token.i in event_tokens:continue
                lemma=token.lemma_.lower()
                if lemma in REVIEW and token.pos_=='VERB':covered.add(token.i)
                elif wrapper and token==root:covered.add(token.i)
                elif token.lower_=='how' and token.dep_=='advmod':covered.add(token.i)
                elif lemma in SCAFFOLD:covered.add(token.i)
                elif token.pos_ in FUNCTION and token.lower_ not in ('if','unless','whether'):covered.add(token.i)
            missing=[t for t in tokens if t.i not in covered and not t.is_space and not t.is_punct]
            if missing:
                for token in missing:unresolved(field,token.idx,token.idx+len(token),'This modifier or action is not understood yet')
            lemmas={t.lemma_.lower() for t in tokens if t.i not in event_tokens}
            kinds=[]
            if lemmas & {'colour','color','coordinate','match'}:kinds.append('colour_coordination')
            if 'style' in lemmas:kinds.append('style_relationship')
            if lemmas & {'improve','change','improvement','suggest'}:kinds.append('improvement')
            if not kinds or lemmas & {'appropriate','suitable','suit','review','assess','evaluate'}:kinds.append('occasion_appearance')
            result['intents'].extend(dict(kind=kind,source=span(field,a,b),covered=not missing) for kind in dict.fromkeys(kinds))
    if occasion.strip():
        try:result['occasions'].append(dict(source=span('occasion',0,len(occasion)),interpretation=occasion_reader(occasion)))
        except ValueError:unresolved('occasion',0,len(occasion),'Activity or participant role could not be interpreted safely')
    # Broad domain equality is NOT proof that two different activities agree.
    # Registered identical context IDs can agree; broad events require the
    # same source event content after dependency parsing, never substring hints.
    if len(result['occasions'])>1:
        meanings=[]
        for record in result['occasions']:
            value=record['interpretation'];context=value['context']
            if context.startswith('review.'):
                try:
                    event=parser(value.get('activity',{}).get('text',record['source']['text']))
                    signature=tuple(t.lemma_.lower() for t in event if t.pos_ in ('VERB','NOUN','PROPN') and t.lemma_ not in ('be','wear','go','outfit'))
                except ValueError:signature=(record['source']['text'],)
                meanings.append((context,value['role'],signature))
            else:meanings.append((context,value['role']))
        if any(m!=meanings[0] for m in meanings[1:]):
            unresolved('goal',0,len(goal),'The goal and occasion describe different or unverified event meanings')
    result['fully_interpreted']=not result['unresolved']
    result['identity_sha256']=digest(result)
    return result
