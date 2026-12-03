"""Inventory questions and noun-local references over the frozen shared reader."""
from copy import deepcopy
from . import review_request_v129 as parent, review_source as source, review_conditions
from . import shared_occasion_adapter_v2 as occasion
from .review_request import digest
VERSION = 'outfit-review-request-1.2.10'
QUESTION = 'confirmed_inventory_presence_not_wearer_obligation'


def noun_local_references(value, documents):
    """A determiner earlier in the clause is not a garment-adjective boundary."""
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    for scope in value['comparison_scopes']:
        for member in scope['selectors']:
            s = member['source']; raw = value['sources'][s['field']]; doc = documents.get(raw)
            if doc is None: continue
            chunks = [np for np in doc.noun_chunks if np.start_char <= s['start'] and s['end'] <= np.end_char]
            if len(chunks) != 1: continue
            np = chunks[0]
            existing = member['reference_attributes']
            bad = [a for a in existing if a['attribute'] == 'unresolved_modifier'
                   and a['source']['start'] < np.start_char]
            if not bad: continue
            member['reference_attributes'] = [a for a in existing if a not in bad]
            descriptors = list(descriptor_matches(raw))
            unknown = [t for t in np if t.idx < s['start'] and t.pos_ != 'DET' and not t.is_punct
                       and not any(a <= t.idx and t.idx+len(t) <= b for a,b,_,_ in descriptors)]
            if unknown:
                a,b = source.bounds(unknown)
                member['reference_attributes'].append(dict(attribute='unresolved_modifier', value=raw[a:b],
                    text=raw[a:b], source=dict(field=s['field'], start=a, end=b, text=raw[a:b])))


def inventory_questions(value, documents):
    for field, raw in value['sources'].items():
        doc = documents.get(raw)
        if doc is None or field == 'requirements': continue
        for sentence in doc.sents:
            root = sentence.root; tokens = list(sentence)
            subjects = [c for c in root.children if c.dep_ in ('nsubj','nsubjpass')]
            question = any(t.text == '?' for t in tokens) or any(t.pos_ == 'AUX' and subjects and t.idx < subjects[0].idx for t in tokens)
            owner = any(c.lemma_ in source.WHOLE or c.lower_ in ('i','we') for c in subjects)
            if any(c.dep_=='poss' and c.lower_ not in ('my','our') for s in subjects for c in s.children): owner=False
            if not question or not owner or root.lemma_ not in ('contain','include','have','wear'): continue
            if any(t.lemma_ in ('need','must','require','forbid','prohibit') or t.dep_ == 'neg' for t in tokens): continue
            # Reuse the existing taxonomy/token-span matcher, not a second
            # singular-lemma vocabulary (spaCy lemmatises trousers to trouser).
            mentions = source.selectors(raw,tokens)
            objects = [c for c in root.children if c.dep_ in ('dobj','obj')
                       and any(m['start']<=c.idx<c.idx+len(c)<=m['end'] for m in mentions)]
            if not objects: continue
            nodes = []
            for noun in objects:
                remove = {t.i for c in noun.children if c.lemma_ in ('suitable','appropriate')
                          and any(p.lemma_ == 'for' for p in c.children) for t in c.subtree}
                nodes.extend(t for t in noun.subtree if t.i not in remove and not t.is_punct)
            a,b = source.bounds(nodes); s = dict(field=field,start=a,end=b,text=raw[a:b])
            compiled, reason = review_conditions.compile(raw,nodes,named_attributes=True,strict_existentials=True,
                                                          grammar_version='review-confirmed-conditions-1.1.1')
            if not compiled: continue  # Preserve unresolved/unsupported content; no partial question guessed.
            matches = [c for c in value['clauses'] if c['source']['field']==field
                       and c['source']['start'] <= a and b <= c['source']['end']]
            value['clauses'] = [c for c in value['clauses'] if c not in matches]
            value['clauses'].append(dict(source=s,document=compiled,optional=False,question_kind=QUESTION,
                                         original_question_clauses=deepcopy(matches)))
            start,end = source.bounds(tokens)
            for scope in value['comparison_scopes']:
                if scope['source']['field']==field and start<=scope['source']['start'] and scope['source']['end']<=end:
                    # A search for an item does not presuppose it is already present.
                    scope.update(kind='whole_outfit',selectors=[])
            value['unresolved'] = [r for r in value['unresolved'] if not(r['source']['field']==field
                and start<=r['source']['start'] and r['source']['end']<=end
                and r['kind'] in ('appearance_scope','unevaluated_semantics'))]
            value['intents'].append(dict(kind='confirmed_inventory_check',covered=True,source=s))


def _interpret(goal, occasion_text, requirements, **controls):
    documents = {}; parser = controls.pop('parser',parent.assembler.language.parse)
    def parsed(raw):
        doc = parser(raw); documents[raw] = doc; return doc
    controls['event_reader'] = controls.get('event_reader',occasion.events)
    value = parent._interpret(goal,occasion_text,requirements,parser=parsed,**controls)
    value = deepcopy(value)
    noun_local_references(value,documents)
    inventory_questions(value,documents)
    value['intents'] = list({digest(r):r for r in value['intents']}.values())
    value['fully_interpreted'] = not value['unresolved']
    value['version'] = VERSION
    value['identity_sha256'] = digest({k:v for k,v in value.items() if k!='identity_sha256'})
    return validate(value,value['sources'])


def validate(value,sources):
    parent.assembler.validate(value,sources,expected_version=VERSION)
    old = deepcopy(value); old['version']=parent.VERSION
    old['identity_sha256']=digest({k:v for k,v in old.items() if k!='identity_sha256'})
    parent.validate(old,sources)
    return value


def interpret(goal,occasion,requirements,**controls):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_interpret(goal,occasion,requirements,**controls))
