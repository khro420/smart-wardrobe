"""Versioned reviewer request reader; historical 1.0 reader remains separate.

The archived reader still owns accepted clothing algebra and activity meanings.
Additional dependency frames must cover a complete source sentence. They cannot
consume quotes, conditionals, arbitrary actions or unrepresented modifiers.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from . import review_request as old
from .review_requirements import EXACT_TARGETS

VERSION = 'outfit-review-request-1.1.0'
ASSESSMENT_VERSION = 'active-review-request-feedback-1.3.0'
digest = old.digest
FUNCTION = old.FUNCTION
WHOLE = {'outfit','clothes','clothing','combination','look'}


def _referent(token):
    return token.lemma_.lower() in WHOLE or token.lower_ in WHOLE


def validate(value, sources):
    # The same identity/span checks, without changing the historical reader.
    shadow = deepcopy(value)
    if shadow['version'] != VERSION:
        raise ValueError('Review interpretation belongs to another request version')
    expected = digest({k: v for k, v in shadow.items() if k != 'identity_sha256'})
    if expected != shadow['identity_sha256']:
        raise ValueError('Review interpretation identity changed')
    shadow['version'] = old.VERSION
    shadow['identity_sha256'] = digest({k: v for k, v in shadow.items() if k != 'identity_sha256'})
    old.validate(shadow, sources)
    for target in value.get('appearance_targets', []):
        s = target['source']
        raw=sources[s['field']];a=s['start'];b=s['end']
        if type(a) is not int or type(b) is not int or not 0<=a<b<=len(raw) or raw[a:b] != s['text']:
            raise ValueError('Appearance target source changed')
    return value


def _safe(tokens):
    return not any(t.lower_ in ('if','unless','whether','maybe','might') or
                   t.text in ('"','“','”','‘','’') or t.dep_ == 'mark' for t in tokens)


def _covered(tokens, allowed, selected=()):
    return all(t.i in selected or t.is_punct or t.is_space or
               t.lemma_.lower() in allowed or t.lower_ in allowed or
               t.lower_ in ('my','our') and t.dep_ in ('poss','compound') and (t.head.lemma_.lower() in old.REFERENTS or t.head.lower_ in old.REFERENTS) or
               t.pos_ in FUNCTION and t.lower_ not in ('not',"n't",'no','without','except','or','either')
               for t in tokens)


def _subject(root):
    return [t for t in root.children if t.dep_ in ('nsubj','nsubjpass')]


def _first_person(root):
    subjects = _subject(root)
    return len(subjects) == 1 and subjects[0].lower_ in ('i','we')


def _relation(tokens, root):
    axes = {t.lemma_.lower() for t in tokens} & {'colour','color','style'}
    if not axes or any(t.dep_ == 'neg' for t in tokens):
        return None
    predicates = [t for t in tokens if t.lemma_.lower() in ('match','coordinate','work') or t.lower_ == 'coordinated']
    if len(predicates) != 1:
        return None
    predicate = predicates[0]
    # Handles verbal/passive/adjectival predicates and the parser's nominal
    # complement of auxiliary "do". A relation word elsewhere grants no scope.
    nominal_question=(root.lemma_=='do' and any(t.text=='?' for t in tokens) and
        predicate.pos_=='NOUN' and predicate.i==max(t.i for t in tokens if not t.is_punct) and
        any(t.lemma_ in axes and t.dep_ in ('dobj','obj') and t.head==root for t in tokens) and
        predicate.dep_=='pobj' and predicate.head.lemma_ in ('of','in') and predicate.head.head.lemma_ in axes and
        any(t.lemma_ in ('outfit','clothes','clothing','combination') and t.dep_=='compound' and t.head==predicate for t in tokens))
    if not nominal_question and predicate != root and not (predicate.head == root and
            (root.pos_ == 'AUX' or root.lemma_ == 'be') and predicate.dep_ in ('attr','acomp','dobj','obj','xcomp')):
        return None
    subjects = _subject(root) or _subject(predicate)
    if not nominal_question and (not subjects or not all(t.lemma_.lower() in axes | {'outfit','clothes','clothing','combination','this','these'} for t in subjects)):
        return None
    if not _covered(tokens, old.SCAFFOLD | {'match','coordinate','work','be','do'}, {predicate.i}):
        return None
    return [name for axis,name in [('colour','colour_coordination'),('color','colour_coordination'),('style','style_relationship')] if axis in axes]


def _transformation(raw, tokens, root):
    if root.lemma_ not in ('make','want','dress') or not _first_person(root):
        return None
    if any(t.dep_ == 'neg' or t.lower_ in ('or','either','than','and') for t in tokens):
        return None
    if root.lemma_ == 'want' and not any(t.lemma_ in ('dress','look') and t.dep_ == 'xcomp' for t in root.children):
        return None
    if root.lemma_ == 'make':
        objects=[t for t in root.children if _referent(t) and t.dep_ in ('dobj','obj')]
        results=[t for t in root.children if t.dep_ in ('ccomp','xcomp') and any(_referent(s) and s.dep_=='nsubj' for s in t.children)]
        if not objects and not results:return None
    descriptors = old.style_descriptors(raw)
    selected = [(a,b,v) for a,b,v in descriptors if any(a <= t.idx and t.idx+len(t) <= b for t in tokens)]
    # Adverbial morphology comes from the installed syntax model, not a list of
    # sentence aliases: formally -> formal, casually -> casual.
    if not selected:
        for t in tokens:
            if t.pos_ == 'ADV' and t.lower_.endswith('ly'):
                values = old.style_descriptors(t.lower_[:-2])
                if len(values) == 1:
                    selected.append((t.idx,t.idx+len(t),values[0][2]))
    if len(selected) != 1:
        return None
    a,b,value = selected[0]
    descriptor = next((t for t in tokens if a <= t.idx and t.idx+len(t) <= b),None)
    if descriptor is None or descriptor.dep_ not in ('acomp','attr','oprd','advmod','amod','ccomp'):
        return None
    if descriptor.head.lemma_ not in ('look','dress','make') and not _referent(descriptor.head):
        return None
    comparative = [t for t in tokens if t.lower_ in ('more','less') and t.head == descriptor and t.dep_ in ('advmod','amod')]
    if len(comparative) != 1:
        return None
    indices = {t.i for t in tokens if a <= t.idx and t.idx+len(t) <= b} | {comparative[0].i}
    if not _covered(tokens, WHOLE | {'make','want','dress','how','please'}, indices):
        return None
    return dict(style=value,direction=comparative[0].lower_,scope='whole_outfit',
                mandatory=False,attribute_start=a,attribute_end=b,interpretation='relative_appearance_goal_not_clothing_obligation')


def _exclusion(raw, tokens, root):
    # Exact existing category/role intersection; no speculative aliases (e.g.
    # jeans -> trousers). Descriptive conjunctions remain with the old compiler.
    from app.application.nlp.compositional_request_v1 import NOUNS
    if any(t.text=='?' for t in tokens):return None
    nouns = [t for t in tokens if t.lower_ in EXACT_TARGETS and t.lower_ in NOUNS and NOUNS[t.lower_][1] == t.lower_]
    if len(nouns) != 1:
        return None
    noun = nouns[0]; operators = [t for t in tokens if t.dep_ == 'neg' or t.lower_ in ('no','without')]
    optional = False
    if root.lemma_ == 'avoid' and root.pos_ == 'VERB' and noun.head == root and noun.dep_ in ('dobj','obj') and not _subject(root) and not operators:
        indices = {root.i,noun.i}
    elif root == noun and len(operators) == 1 and operators[0].head == noun and operators[0].lower_ == 'no':
        indices = {noun.i,operators[0].i}
    elif root.lemma_ in ('need','want','require','prefer') and _first_person(root):
        optional = root.lemma_ == 'prefer'
        without = [t for t in operators if t.lower_ == 'without' and noun.head == t and
                   (t.head.lemma_ in ('outfit','clothes','clothing') and t.head.head == root or
                    t.head==root and any(c.lemma_ in ('outfit','clothes','clothing') and c.dep_ in ('dobj','obj') for c in root.children))]
        negative = [t for t in operators if t.dep_ == 'neg' and t.head == root]
        wear = noun.head
        if len(without) == 1 and len(operators) == 1:
            indices = {root.i,noun.i,without[0].i}
        elif len(negative) == 1 and len(operators) == 1 and root.lemma_ == 'want' and wear.lemma_ == 'wear' and wear.dep_ == 'xcomp' and wear.head == root:
            indices = {root.i,noun.i,negative[0].i,wear.i}
        else:
            return None
        if any(t.lemma_ in ('would','could','can','should','may') for t in tokens):
            return None
    else:
        return None
    if not _covered(tokens, {'outfit','clothes','clothing','please'}, indices):
        return None
    predicate = dict(attribute='category',operator='in',values=[noun.lower_])
    group = dict(role=NOUNS[noun.lower_][0],quantifier='none')
    value = dict(request={},grammar_version='review-category-exclusion-1.0.0',
                 hard_intent=None,optional={**group,'predicates':[predicate]} if optional else None)
    if not optional:
        value['hard_intent'] = dict(conditions=dict(groups=[{**group,'conditions':[predicate]}]))
    value['revision'] = digest(dict(source=raw,document=value))
    return value


def context_proposal(raw):
    from app.development.mixed_wardrobe.semantic_model import propose,identity
    value=propose(raw)
    if value['source_text']!=raw or value['source_sha256']!=sha256(raw.encode()).hexdigest() or value['identity']!=identity():
        raise ValueError('Context proposal has a changed source or model identity')
    return value


def _presentation(raw, tokens, proposal_reader):
    # A source-grounded event/actor frame, using the existing registered event
    # anchor and policy. As in the frozen typed compiler's select(), a short
    # fragment's unrestricted NLI prediction is diagnostic, not authority to
    # override a fully covered event witness. Possession does NOT establish
    # that the wearer is presenting ("my presentation" can mean attendance).
    anchors = [t for t in tokens if t.lemma_ == 'presentation' and t.pos_ == 'NOUN']
    if len(anchors) != 1 or not _safe(tokens) or any(t.dep_ == 'neg' for t in tokens):
        return None
    anchor = anchors[0]; branch = list(anchor.subtree)
    allowed = {'presentation','academic','university','give','present','attend','presenter','attendee','be'}
    if not _covered(branch, allowed):
        return None
    verbs = [t for t in branch if t.lemma_ in ('give','present','attend') and _first_person(t)]
    roles = {'attendee' if t.lemma_ == 'attend' else 'presenter' for t in verbs}
    explicit = [t for t in branch if t.lower_ in ('presenter','attendee')]
    roles.update(t.lower_ for t in explicit)
    if len(roles)>1:
        return None
    start=min(t.idx for t in branch);end=max(t.idx+len(t) for t in branch)
    text=raw[start:end]
    proposal=proposal_reader(text)
    if proposal['slots'].get('unsupported'):
        return None
    from app.application.recommendation.context_policy_registry import ContextPolicyRegistry
    if ContextPolicyRegistry.load(bundle_id='context_18_v1').binding_for('academic.presentation') is None:return None
    role=next(iter(roles),'unspecified')
    event=dict(version='outfit-review-occasion-1.0.0',original_text=text,context='academic.presentation',role=role,
               dress_code=None,formality=None,grammar='review-source-event-role-1.0.0',requirements=[],inferred_dress_code=False)
    event['interpretation_sha256']=digest(dict(event=event,proposal=proposal,grounding='registered_event_head_with_complete_dependency_coverage',role_source=[t.text for t in verbs+explicit]))
    return start,end,event,role=='unspecified'


def _optional_style(raw,tokens,root):
    if root.lemma_!='prefer' or not _first_person(root) or any(t.dep_=='neg' for t in tokens):return None
    objects=[t for t in root.children if t.dep_ in ('dobj','obj') and (t.lemma_ in ('style','appearance','look','outfit') or t.lower_=='styling')]
    if len(objects)!=1:return None
    target=objects[0]
    styles=[(a,b,v) for a,b,v in old.style_descriptors(raw) if any(a<=t.idx<t.idx+len(t)<=b and t.dep_=='amod' and t.head==target for t in tokens)]
    if len(styles)!=1:return None
    a,b,style=styles[0];selected={t.i for t in tokens if a<=t.idx<t.idx+len(t)<=b}|{root.i,target.i}
    if not _covered(tokens,{'please'},selected):return None
    value=dict(request={},hard_intent=None,optional=dict(role='all_selected',quantifier='all_present',predicates=[dict(attribute='style',operator='contains_any',values=[style])]),grammar_version='review-appearance-preference-1.0.0')
    value['revision']=digest(dict(source=raw,document=value));return value


def _help_improve(tokens,root):
    if root.lemma_!='help' or root.pos_!='VERB':return False
    actions=[t for t in root.children if t.lemma_ in ('improve','change') and t.dep_ in ('xcomp','ccomp')]
    if len(actions)!=1 or not any(t.lower_ in ('me','us') and t.head in (root,actions[0]) for t in tokens):return False
    if any(t.dep_=='neg' for t in tokens):return False
    if not any(_referent(t) and t.dep_ in ('dobj','obj') and t.head==actions[0] for t in tokens):return False
    return _covered(tokens,WHOLE|{'help','improve','change','please'})


def interpret(goal,occasion,requirements,*,parser=None,compiler=None,occasion_reader=None,proposal_reader=None):
    supplied=parser is not None
    parser=parser or old.parse;compiler=compiler or old.compile_clause
    cache={}
    def parsed(raw):
        if raw not in cache:cache[raw]=parser(raw)
        return cache[raw]
    result=old.interpret(goal,occasion,requirements,parser=parsed,compiler=compiler,occasion_reader=occasion_reader)
    result['version']=VERSION
    result['parent_adapter_sha256']=result['adapter_sha256']
    result['adapter_sha256']=sha256(Path(__file__).read_bytes()).hexdigest()
    if not supplied:
        from app.development.mixed_wardrobe.semantic_model import identity
        try:result['syntax_identity']=identity()
        except (OSError,ValueError):result['syntax_identity']=dict(unavailable=True)
    result['appearance_targets']=[]
    for field in ('goal','requirements'):
        raw=result['sources'][field]
        if not raw.strip() or len(raw)>3000:continue
        try:doc=parsed(raw)
        except ValueError:continue
        for sentence in doc.sents:
            tokens=list(sentence);root=sentence.root
            a=min(t.idx for t in tokens);b=max(t.idx+len(t) for t in tokens)
            source=dict(field=field,start=a,end=b,text=raw[a:b])
            if root.pos_=='NOUN' and root.lower_ in EXACT_TARGETS and any(t.text=='?' for t in tokens) and any(t.head==root and t.lower_=='no' for t in tokens):
                for group in ('unresolved','intents','clauses','occasions'):
                    result[group]=[r for r in result[group] if not(r['source']['field']==field and a<=r['source']['start'] and r['source']['end']<=b)]
                result['unresolved'].append(dict(source=source,reason='Are you asking whether this garment is present, or asking to exclude it? The question does not establish a mandatory prohibition.'))
                continue
            pending=[r for r in result['unresolved'] if r['source']['field']==field and a<=r['source']['start'] and r['source']['end']<=b]
            if not _safe(tokens):continue
            kinds=_relation(tokens,root) if field=='goal' else None
            # An explicit axis determines what match/coordinate means, even
            # when the old reader already accepted the ambiguous verb.
            if kinds and not pending:
                result['intents']=[r for r in result['intents'] if r['source']!=source]
                result['intents'].extend(dict(kind=k,source=source,covered=True) for k in dict.fromkeys(kinds))
                continue
            if not pending:continue
            if field=='goal' and _help_improve(tokens,root):kinds=['improvement']
            target=_transformation(raw,tokens,root) if field=='goal' else None
            exclusion=_exclusion(raw[a:b],tokens,root)
            preference=_optional_style(raw,tokens,root)
            if kinds or target or exclusion or preference:
                for group in ('unresolved','intents','clauses','occasions'):
                    result[group]=[r for r in result[group] if not(r['source']['field']==field and a<=r['source']['start'] and r['source']['end']<=b)]
                if target:
                    target['source']=dict(field=field,start=target.pop('attribute_start'),end=target.pop('attribute_end'))
                    s=target['source'];s['text']=raw[s['start']:s['end']]
                    result['appearance_targets'].append(target);kinds=['style_transformation','improvement']
                if exclusion:
                    result['clauses'].append(dict(source=source,document=exclusion,optional=exclusion['optional'] is not None))
                    kinds=['clothing_requirement']
                if preference:
                    result['clauses'].append(dict(source=source,document=preference,optional=True));kinds=['desired_appearance']
                result['intents'].extend(dict(kind=k,source=source,covered=True) for k in dict.fromkeys(kinds))
                continue
            event=_presentation(raw,tokens,proposal_reader or context_proposal)
            if event:
                start,end,value,uncertain=event
                # Only replace unresolved event coverage, never remove an
                # unrelated clothing modifier or unsupported instruction.
                inside=all(start<=r['source']['start'] and r['source']['end']<=end for r in pending)
                wrapper=(root.lemma_=='be' and any(t.lemma_ in ('appropriate','suitable') and t.head==root for t in tokens) or
                         root.lemma_ in old.REVIEW and any(_referent(t) for t in tokens))
                event_indices={t.i for t in tokens if start<=t.idx and t.idx+len(t)<=end}
                if not inside and not(wrapper and _covered(tokens,old.SCAFFOLD|old.REVIEW|{'be'},event_indices)):continue
                result['unresolved']=[r for r in result['unresolved'] if r not in pending]
                event_source=dict(field=field,start=start,end=end,text=raw[start:end])
                result['occasions'].append(dict(source=event_source,interpretation=value))
                for row in result['intents']:
                    if row['source']==source:row['covered']=True
                if not any(r['source']==source for r in result['intents']):
                    result['intents'].append(dict(kind='occasion_appearance',source=source,covered=True))
                if uncertain:
                    result['unresolved'].append(dict(source=event_source,reason='Are you giving this presentation or attending it? A possessive event name alone does not establish your role.'))
            else:
                # A registered review predicate can be nominally mistagged,
                # but a complete current-outfit + actual event dependency is
                # still required. No new event meaning is inferred here.
                events=[e for e in result['occasions'] if e['source']['field']==field and a<=e['source']['start'] and e['source']['end']<=b]
                indices={t.i for t in tokens for e in events if e['source']['start']<=t.idx<t.idx+len(t)<=e['source']['end']}
                if events and root.lemma_ in old.REVIEW and any(_referent(t) and t.dep_ in ('nsubj','dobj','obj') for t in root.children) and _covered(tokens,old.SCAFFOLD|old.REVIEW,indices):
                    result['unresolved']=[r for r in result['unresolved'] if r not in pending]
                    for row in result['intents']:
                        if row['source']==source:row['covered']=True
    for clause in result['clauses']:
        doc=clause['document'];optional=doc.get('optional') or {}
        if (optional.get('resolution') or {}).get('state')!='ContradictedByHard':continue
        source=clause['source'];raw=result['sources'][source['field']]
        bindings=[s for s in doc.get('original_optional_spans',[]) if s.get('target')=='binding']
        if bindings:
            a=source['start']+min(s['start'] for s in bindings);b=source['start']+max(s['end'] for s in bindings)
            source=dict(field=source['field'],start=a,end=b,text=raw[a:b])
        result['unresolved'].append(dict(source=deepcopy(source),reason='An optional preference contradicts a mandatory condition on the same garment. Should the mandatory condition remain, or did you intend the preference instead? Both original conditions are retained.'))
    result['fully_interpreted']=not result['unresolved']
    result.pop('identity_sha256',None);result['identity_sha256']=digest(result)
    return validate(result,result['sources'])
