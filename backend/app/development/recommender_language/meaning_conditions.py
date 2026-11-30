"""Clothing propositions, independent of the surrounding request verb.

Only registered attributes and actual dependency/member links become facts.
Unknown conditions are retained individually; there is no whole-text ledger.
"""
from app.development.mixed_wardrobe.semantic_dialogue_relations import nominal_heads as original_heads,descriptors
from app.development.mixed_wardrobe.semantic_typed_source import SHIRTS
from app.domain.value_objects.attribute_conditions import AttributeConditions,AttributeRequestError
from functools import lru_cache
import re

WHOLE={'outfit','clothes','clothe','clothing','garment','item','piece','look','combination','option','something','anything'}
NAMED_FIELDS={'colour':'primary_colour','color':'primary_colour','pattern':'pattern','style':'style','material':'material','neckline':'neckline','silhouette':'silhouette','name':'garment_name','condition':'condition'}
AXES=set(NAMED_FIELDS)|{'sleeve','length','label'}
FIRST={'i','we','me','us'}
CONTROL={'ask','tell','invite','allow','help','let'}
REVISION_VERBS={'make','change','replace','switch'}
REFERENCE_VERBS={'keep','retain','preserve'}
CONDITION_NOUNS={'condition','requirement','preference','rule','ban'}
EXTERNAL_ACTIONS={'book','pay','send','email','delete','purchase','order'}


@lru_cache(None)
def noun_inventory():
    from app.application.nlp.conversational_attribute_interpreter import ConversationalAttributeInterpreter
    return ConversationalAttributeInterpreter()


def nominal_heads(text,doc):
    """Reuse the original public noun scopes and category aliases in full."""
    from app.application.nlp.compositional_request_v1 import NOUNS
    parser=noun_inventory();heads=original_heads(text,doc);names=dict(NOUNS);names['pants']=('lower','trousers')
    names.update({k+'s':v for k,v in list(names.items()) if not k.endswith('s')})
    for t in doc:
        if t.pos_ not in ('NOUN','PROPN'):continue
        if t.lower_ in names or t.lemma_.lower() in names:heads.setdefault(t.i,(t,names.get(t.lower_,names.get(t.lemma_.lower()))))
        role=parser.nouns.get(t.lemma_.lower())
        if role in ('one_piece','outerwear') and not(t.lemma_=='dress' and t.head.lemma_=='code'):heads.setdefault(t.i,(t,(role,None)))
    for pattern,category in parser.category_aliases:
        for match in pattern.finditer(text):
            targets=[t for t in doc if t.i in heads and match.start()<=t.idx<t.idx+len(t)<=match.end()]
            if len(targets)==1:
                t=targets[0];heads[t.i]=(t,(heads[t.i][1][0],category))
    return heads

def agent(t):
    """Resolve the relevant predicate's agent, including object control."""
    for n in [t,*t.ancestors]:
        # First-person clefts retain the actor through the described nominal:
        # "I am the person presenting". A third-person nominal grants nothing.
        if n.dep_ in ('acl','relcl') and n.head.dep_=='attr' and n.head.head.lemma_=='be':
            actors=[c for c in n.head.head.children if c.dep_ in ('nsubj','nsubjpass')]
            if actors and all(c.lower_ in FIRST for c in actors):return True
        subjects=[c for c in n.children if c.dep_ in ('nsubj','nsubjpass')]
        if subjects:
            if all(c.lower_ in FIRST for c in subjects):return True
            if all(c.lemma_ in WHOLE or c.i in nominal_heads(n.doc.text,n.doc) for c in subjects):return None
            if all(named_field(c) and any(a.i in nominal_heads(n.doc.text,n.doc) for a in c.subtree) for c in subjects):return None
            if n.lemma_=='be' and all(c.lower_ in ('this','that','it') for c in subjects):return None
            return False
        if n.dep_=='xcomp' and n.head.lemma_ in CONTROL:
            actors=[c for c in n.head.children if c.dep_ in ('dobj','obj')]
            if actors:return all(c.lower_ in FIRST for c in actors)
    return None

def predicate(t):
    descriptive=any(a<=t.idx<t.idx+len(t)<=b for a,b,_,_ in descriptors(t.doc.text,t.doc))
    return next((n for n in [t,*t.ancestors] if (n.pos_ in ('VERB','AUX') or named_owner(n)) and not(n==t and descriptive and n.dep_ in ('acomp','attr','conj') and n.head!=n)),None)


def named_field(t):
    if t.lemma_=='length' and any(c.lemma_=='sleeve' for c in t.children):return 'sleeve_length'
    if t.lemma_ in ('temperature','dominance','palette') and any(c.lemma_ in ('colour','color') for c in t.children):
        return {'temperature':'colour_temperature','dominance':'colour_dominance','palette':'palette_colour'}[t.lemma_]
    field=NAMED_FIELDS.get(t.lemma_)
    if field=='primary_colour' and any(c.lower_=='secondary' for c in t.children):return 'secondary_colour'
    return field


def named_owner(t):
    # A declared attribute predicate remains a predicate even when the parser
    # tags its value as an adjective or noun rather than a copular verb.
    return any(c.dep_ in ('nsubj','nsubjpass') and named_field(c) for c in t.children)

def external_action(token):
    return token.lemma_ in EXTERNAL_ACTIONS or token.lemma_=='buy' and agent(token) is not True

def explicitly_required(token):
    owner=predicate(token)
    return owner is not None and not negated(owner) and (owner.lemma_ in ('need','require') or any(c.lower_ in ('must','shall') for c in owner.children) or owner.dep_=='xcomp' and owner.head.lemma_=='have' and any(c.lower_=='to' for c in owner.children))

def negated(t):
    for c in t.children:
        if c.dep_!='neg' and c.lower_!='no':continue
        # In a comma-separated force disclaimer, "not" qualifies a named
        # requirement/ban, not the preceding preference predicate. Preserve a
        # real pre-verbal negation such as "do not avoid".
        disclaimer=c.i>t.i and any(n.dep_=='attr' and n.lemma_ in ('ban','requirement','rule','condition') for n in t.children) and any(n.text==',' for n in t.doc[t.i:c.i])
        if not disclaimer:return True
    return False


def contrast_alternative(token):
    for n in [token,*token.ancestors]:
        if n.dep_=='appos' and any(c.dep_=='neg' and n.head.i<c.i<n.i for c in n.head.children):return True
        if n.lower_=='than' and any(c.lemma_=='rather' for c in n.children) or n.lower_=='of' and (n.head.lemma_=='instead' or any(c.lemma_=='instead' for c in n.children)):return True
        if n.dep_=='conj' and any(c.lower_=='than' and c.i<n.i and any(a.lemma_=='rather' for a in c.children) for c in n.head.children):return True
    return False


def consolidate(groups):
    """The unchanged outfit kernel selects at most one member per exact role.

    Join positive conditions on that member. Existentials over composite
    scopes and forbidden conjunctions remain separate.
    """
    from copy import deepcopy
    out=[];by_role={}
    for group in deepcopy(groups):
        if group['quantifier']=='exists' and group['role'] in ('upper','lower','one_piece','outerwear'):
            if group['role'] in by_role:by_role[group['role']]['conditions'].extend(group['conditions']);continue
            by_role[group['role']]=group
        out.append(group)
    return out

def _sentence(t):
    return next((n for n in [t,*t.ancestors] if n.head==n or n.dep_ in ('ROOT','conj') and n.pos_ in ('VERB','AUX')),t)

def extract(doc,*,references=(),excluded=(),preference_axes=(),retained_conditions=(),retained_wishes=()):
    text=doc.text;heads={i:v for i,v in nominal_heads(text,doc).items() if i not in excluded};matches=descriptors(text,doc)
    for pattern,entry in noun_inventory().entries:
        if entry['attribute']=='sleeve_length':
            matches.extend((m.start(),m.end(),'sleeve_length',entry['value']) for m in pattern.finditer(text))
    matches=sorted(set(matches))
    issues=[];atoms=[];entries={i:[] for i in heads};global_rows=[];retained_references=[];shared={};past_wishes=[];named_values={}
    descriptor=lambda t:any(a<=t.idx<t.idx+len(t)<=b for a,b,_,_ in matches)
    def nominal_parent(head):
        parent=head.head
        while parent!=parent.head and descriptor(parent) and parent.i not in heads:parent=parent.head
        return parent
    def alternatives(head):
        return [h for h,_ in heads.values() if h!=head and nominal_parent(h)==head and any(t.lower_=='or' for t in doc[min(head.i,h.i):max(head.i,h.i)+1])]
    def prohibition(head):
        verb=predicate(head);prior=doc[head.i-1] if head.i else None
        preference_denied=verb is not None and verb.lemma_=='be' and negated(verb) and any(c.lemma_=='preference' and c.dep_=='attr' and any(p.dep_=='poss' and p.lower_ in ('my','our') for p in c.children) for c in verb.children)
        permission_denied=verb is not None and verb.lemma_ in ('allow','permit') and negated(verb) and head.dep_=='nsubjpass'
        return negated(head) or prior is not None and prior.lower_=='no' or preference_denied or permission_denied or verb is not None and (verb.lemma_ in ('avoid','exclude','forbid','prohibit') or verb.lemma_ in ('want','wear','include','recommend','suggest','choose','show','give') and negated(verb) or verb.lemma_ in ('leave','keep') and any(c.lower_=='out' for c in verb.children))
    def problem(reason,t,kind='implementation_limit'):
        row=dict(field='condition',kind=kind,code=reason,source=dict(start=t.idx,end=t.idx+len(t),text=t.text))
        if row not in issues:issues.append(row)
    def nearest(token,field):
        if token.i in named_values:
            subject=named_values[token.i]
            holder=subject.head if subject.dep_=='compound' else subject
            targets=[c for c in holder.children if c.dep_=='poss' and c.i in heads]
            targets.extend(c for p in subject.children if p.lemma_=='of' for c in p.children if c.i in heads)
            if len(targets)==1:return targets[0]
            if len(targets)>1:problem('garment_reference_has_multiple_antecedents',token,'genuine_ambiguity');return None
        # Direct nominal attribute and PP links take precedence over parser
        # conjunction attachment to an earlier garment.
        adjacent=[h for h,_ in heads.values() if token.idx+len(token)<=h.idx and not text[token.idx+len(token):h.idx].strip()]
        if len(adjacent)==1:return adjacent[0]
        ellipsis=[h for h,_ in heads.values() if h.dep_=='conj' and h.head==token and any(c.lower_=='or' for c in token.children)]
        if len(ellipsis)==1:return ellipsis[0]
        for subject in token.children:
            if subject.dep_ in ('nsubj','nsubjpass') and subject.lemma_ in AXES and any(c.lower_ in ('its','their') and c.dep_=='poss' for c in subject.children):
                prior=[h for h,_ in heads.values() if h.idx<subject.idx]
                if len(prior)==1:return prior[0]
                if len(prior)>1:problem('garment_reference_has_multiple_antecedents',token,'genuine_ambiguity');return None
        following=sorted((h for h,_ in heads.values() if token.i<h.i),key=lambda h:h.i)
        if following:
            first=following[0];between=list(doc[token.i+1:first.i])
            aliases=[m.span() for pattern,_ in noun_inventory().category_aliases for m in pattern.finditer(text)]
            if between and all(t.text in ('-','\u2010','\u2011') or any(a<=t.idx<b for a,b,_,_ in matches) or any(a<=t.idx<b for a,b in aliases) for t in between):return first
        branch=[token,*token.ancestors]
        for n in branch:
            if n==token and n.pos_ in ('VERB','AUX') and predicate(token)!=n:continue
            if n.i in heads:
                members=[n,*alternatives(n)]
                if len(members)>1 and token.i>max(h.i for h in members) and len({heads[h.i][1][0] for h in members})==1:shared[token.i]=[h.i for h in members]
                return n
            if n!=token and n.lemma_ in WHOLE:return None
            if n!=token and n.pos_ in ('NOUN','PROPN') and any(a.i in heads for a in n.ancestors) and n.lemma_ not in WHOLE|AXES:
                problem('garment_component_attribute_not_representable',token);return None
            if n.lemma_ in ('sleeve','neckline','pattern') and field in ('primary_colour','secondary_colour'):
                problem('garment_component_attribute_not_representable',token);return None
            linked=[c for p in n.children if p.pos_=='ADP' and p.lemma_ in ('on','of','for') for c in p.children if c.i in heads]
            if len(linked)==1:return linked[0]
            if n.lemma_ in AXES and any(c.lower_ in ('its','their') and c.dep_=='poss' for c in n.children):
                prior=[h for h,_ in heads.values() if h.idx<n.idx]
                if len(prior)==1:return prior[0]
                if len(prior)>1:problem('garment_reference_has_multiple_antecedents',token,'genuine_ambiguity');return None
            if n.pos_=='ADP' and n.lemma_ in ('in','with','without'):
                left=[h for h,_ in heads.values() if h.idx<n.idx and not text[h.idx+len(h):n.idx].strip()]
                if len(left)==1:return left[0]
            if n.pos_ in ('VERB','AUX'):
                if n==token and n.i and doc[n.i-1].lower_=='to' and n.head!=n:
                    objects=[c for c in n.head.children if c.dep_ in ('dobj','obj') and c.i in heads]
                    if len(objects)==1:return objects[0]
                if n.dep_ in ('relcl','acl') and n.head.i in heads:return n.head
                subjects=[c for c in n.children if c.dep_ in ('nsubj','nsubjpass')]
                if not subjects and n.dep_=='conj':subjects=[c for c in n.head.children if c.dep_ in ('nsubj','nsubjpass')]
                targets=[s for s in subjects if s.i in heads and not any(c.lower_=='no' for c in s.children)]
                for subject in subjects:
                    if subject.lemma_ not in AXES:continue
                    targets.extend(c for c in subject.children if c.dep_=='poss' and c.i in heads)
                    if any(c.dep_=='poss' and c.lower_ in ('its','their') for c in subject.children):
                        prior=[h for h,_ in heads.values() if h.idx<subject.idx]
                        if len(prior)==1:targets.extend(prior)
                        elif len(prior)>1:problem('garment_reference_has_multiple_antecedents',token,'genuine_ambiguity');return None
                targets=list(dict.fromkeys(targets))
                if len(targets)==1:return targets[0]
                if any(s.lower_ in ('it','they','its') for s in subjects) or any(c.lower_ in ('it','them','its') and c.dep_ in ('dobj','obj') for c in n.children):
                    prior=[h for h,_ in heads.values() if h.idx<n.idx]
                    if len(prior)==1:return prior[0]
                    if len(prior)>1:problem('garment_reference_has_multiple_antecedents',token,'genuine_ambiguity');return None
                local=[h for h,_ in heads.values() if predicate(h)==n]
                if len(local)==1:return local[0]
                roots=[h for h in local if nominal_parent(h).i not in {a.i for a in local}]
                if len(roots)==1 and len({heads[h.i][1][0] for h in local})==1 and any(c.lower_=='or' for h in local for c in h.children) and all(h==roots[0] or h in alternatives(roots[0]) for h in local):
                    shared[token.i]=[h.i for h in local];return roots[0]
                if any(c.lemma_=='preference' for c in n.children):
                    prior=[h for h,_ in heads.values() if h.idx<n.idx]
                    if len(prior)==1:return prior[0]
                if n.dep_ in ('xcomp','ccomp') and (n.dep_=='xcomp' or n.head.lemma_ in ('prefer','wish','love','like')):continue
                break
        return None
    def strength(token,head):
        # Preference scope stops at an independently governed clause. A soft
        # main clause cannot soften a mandatory subordinate proposition.
        nodes=[];hverb=predicate(token)
        # Copular subjects can denote the object of a relative preference:
        # "stripes are something I would avoid". Do not harden that wish.
        relatives=[c for a in hverb.children for c in a.children if a.dep_=='attr' and c.dep_=='relcl' and c.lemma_ in ('prefer','avoid')] if hverb is not None and hverb.lemma_=='be' else []
        if len(relatives)==1:
            choice=relatives[0]
            if negated(choice):problem('negation_scope_not_established',choice);return 'unresolved'
            if choice.lemma_=='prefer' or any(c.lemma_ in ('would','rather') for c in choice.children):return 'optional'
        for n in [token,*token.ancestors]:
            if n==token and n.pos_ in ('VERB','AUX') and predicate(token)!=n:continue
            nodes.append(n)
            separate=any(t.text in ('.',';','!','?') for t in doc[min(n.i,n.head.i)+1:max(n.i,n.head.i)])
            if (n.pos_ in ('VERB','AUX') or named_owner(n)) and n.dep_!='xcomp' and not(n.dep_=='ccomp' and n.head.lemma_ in ('prefer','wish','love','like') and not separate):break
        for n in nodes:
            if n.pos_ in ('VERB','AUX') and n.lemma_ in ('need','require') and not negated(n):return 'mandatory'
            if (n.pos_ in ('VERB','AUX') or named_owner(n)) and any(c.lower_ in ('must','shall') for c in n.children):return 'mandatory'
            if n.lemma_ in ('prefer','wish','love') or n.lemma_=='like' and any(c.lemma_=='would' for c in n.children):
                if agent(n) is False:problem('requirement_actor_not_established',n,'genuine_ambiguity');return 'unresolved'
                if negated(n):problem('absence_of_preference_is_not_a_negative_wish',n);return 'unresolved'
                return 'optional'
            if n.lemma_=='avoid' and any(c.lemma_ in ('would','rather') for c in n.children):return 'optional'
            if n.lemma_=='be' and any(c.lemma_ in ('preferable','optional') and c.dep_ in ('acomp','attr') for c in n.children):
                subjects=[c for c in n.children if c.dep_ in ('nsubj','nsubjpass')]
                if head is not None and any(head in list(c.subtree) for c in subjects):return 'optional'
            if n.lemma_=='be' and any(c.lemma_=='would' for c in n.children) and any(c.lemma_ in ('nice','good','preference') for c in n.children):
                subjects=[c for c in n.children if c.dep_ in ('nsubj','nsubjpass')]
                if not subjects or head is None or any(head in list(c.subtree) for c in subjects):return 'optional'
        local=[t for t in (hverb or _sentence(token)).subtree if predicate(t)==hverb]
        if any(t.lemma_=='possible' and any(c.lower_=='if' and c.dep_=='mark' for c in t.children) for n in nodes for t in n.children):return 'optional'
        if any(t.lemma_ in ('preferably','ideally','optional','preference') for t in local):
            # A marker on another independently governed garment is not global.
            markers=[t for t in local if t.lemma_ in ('preferably','ideally','optional','preference') and not(t.lemma_=='preference' and t.dep_=='conj' and hverb is not None and hverb.lemma_ in REFERENCE_VERBS|REVISION_VERBS)]
            if any((t.lemma_ in ('preferably','ideally') and head is not None and t.idx<head.idx or token!=head and t.lemma_ in ('optional','preference')) and (not any(a.i in heads and head is not None and a!=head for a in t.ancestors) or hverb is None and t.head.i in heads and head is not None and (head==t.head or head in t.head.conjuncts)) for t in markers):return 'optional'
        inherited_role=heads[head.i][1][0] if head is not None and head.i in heads else next(iter(references)) if len(set(references))==1 else None
        fields={f for a,b,f,v in matches if a<=token.idx<b}
        if any(t.lower_=='instead' for t in doc) and not any(n.lemma_ in ('need','require') or any(c.lower_ in ('must','shall') for c in n.children) for n in nodes):
            if any((inherited_role,f) in preference_axes for f in fields):return 'optional'
            if head is not None and token==head and entries[head.i] and all(r['strength']=='optional' for r in entries[head.i]):return 'optional'
        return 'mandatory'
    def negative_attribute(token,head):
        owner=predicate(token)
        if owner is not None and owner.lemma_=='be' and any(c.lemma_=='avoid' and c.dep_=='relcl' for a in owner.children if a.dep_=='attr' for c in a.children):return True
        for n in [token,*token.ancestors]:
            if head is not None and n==head:break
            # The member's governing prohibition is emitted once at group
            # level. Keep only independent, inner attribute negations here.
            if head is not None and n==predicate(head) and prohibition(head):break
            if any(c.lower_=='no' and c.dep_=='det' for c in n.children):return True
            if n.lemma_=='without' or n.lower_=='no' or n.dep_=='neg':return True
            if named_owner(n):
                if negated(n):return True
                break
            if n.pos_ in ('VERB','AUX') and n.lemma_ in ('be','have','avoid','make'):
                if negated(n) or n.lemma_=='avoid':return True
                if n.dep_=='relcl' or n.dep_ in ('conj','ccomp','advcl') and any(c.dep_ in ('nsubj','nsubjpass') for c in n.children):break
        return False
    # Validate every explicitly named field using its existing vocabulary.
    # A value on the wrong axis cannot silently become a different condition.
    from app.domain.value_objects.attribute_conditions import CANONICAL_ENUMS
    from app.application.nlp.attribute_request_interpreter import phrase
    for subject in doc:
        field=named_field(subject)
        if field is None or subject.pos_ not in ('NOUN','PROPN'):continue
        holder=subject.head if subject.dep_=='compound' else subject
        if subject.dep_=='compound' and holder.lemma_ in CONDITION_NOUNS and holder.head.lemma_ in REFERENCE_VERBS|{'drop'}:continue
        nominal_link=any(a.i in heads for a in subject.ancestors) and subject.dep_ in ('pobj','dobj','obj','attr')
        garment_predicate=any(c.i in heads for c in subject.head.children if c.dep_ in ('nsubj','nsubjpass'))
        declared=subject.dep_ in ('nsubj','nsubjpass') or nominal_link or garment_predicate or any(c.dep_=='poss' and (c.i in heads or c.lower_ in ('its','their')) for c in holder.children)
        if not declared:continue
        owner=subject.head
        optional_judgment=owner.lemma_=='be' and any(c.lemma_=='would' for c in owner.children) and any(c.lemma_ in ('nice','good') for c in owner.children)
        values=[t for t in subject.children if t.dep_ in ('amod','compound')
                and t.lemma_ not in AXES|{'secondary','primary','require','prefer','mandatory','compulsory','optional'}]
        if not values:values=[t for t in subject.children if t.dep_ in ('acomp','attr','oprd')]
        if not values:values=[t for t in owner.children if t.dep_ in ('acomp','attr','oprd') and t!=subject]
        if not values and owner.lemma_ in REVISION_VERBS:
            values=[t for scope in (subject,owner) for p in scope.children if p.dep_=='prep' and p.lemma_=='to' for t in p.children if t.dep_=='pobj']
            if not values:
                values=[t for t in owner.children if t.dep_ in ('xcomp','advcl') and any(c.lower_=='to' and c.dep_ in ('aux','mark') for c in t.children) and not any(c.dep_ in ('nsubj','nsubjpass') for c in t.children)]
        if not values:
            # "has to be plain" is one declared predicate; follow only its
            # existing infinitival copula, not an unrelated subordinate clause.
            values=[t for c in owner.children if c.dep_=='xcomp' and c.lemma_=='be' for t in c.children if t.dep_ in ('acomp','attr')]
        if not values:
            # Infinitival values can themselves be tagged VERB (including
            # unknown values). Retain their actual field rather than the modal.
            values=[t for t in owner.children if t.dep_=='xcomp' and any(c.lemma_=='be' and c.dep_ in ('aux','auxpass') for c in t.children)]
        if not values:
            values=[t for label in subject.children if label.dep_ in ('acl','relcl') and label.lemma_ in ('call','name','label') for t in label.children if t.dep_ in ('oprd','attr','dobj','obj')]
        if not values:values=[owner]
        values=list(dict.fromkeys(t for first in values for t in [first,*first.conjuncts] if t==first or t.i not in heads and not any(c.dep_ in ('nsubj','nsubjpass') for c in t.children)))
        supported=False
        for value_token in values:
            slot_tokens=set(subject.subtree) if subject.dep_=='compound' else set()
            parts=[value_token]+[t for c in value_token.children if c.dep_ in ('compound','amod','fixed','flat') for t in c.subtree if not t.is_punct and t not in slot_tokens]
            start=min(t.idx for t in parts);end=max(t.idx+len(t) for t in parts);value_text=text[start:end]
            registered=[]
            for value in CANONICAL_ENUMS.get(field,()):
                if re.fullmatch(phrase(value),value_text,re.I):registered.append(value)
            registered.extend(value for pattern,f,value in noun_inventory().descriptors if f==field and pattern.fullmatch(value_text))
            if field=='sleeve_length':
                for _,entry in noun_inventory().entries:
                    if entry['attribute']!='sleeve_length':continue
                    alias=re.fullmatch(r'(.+?) sleeves?',entry['expression'])
                    if alias and alias[1].casefold()==value_text.casefold():registered.append(entry['value'])
                registered.extend(value for pattern,f,value in noun_inventory().descriptors if f==field and pattern.fullmatch(value_text+' sleeves'))
            # Remove overlapping guesses on other axes, even for a rejected
            # value. Preserve them only as source text in the unresolved issue.
            matches=[m for m in matches if not(start<=m[0] and m[1]<=end and m[2]!=field)]
            if len(set(registered))==1:
                matches.append((start,end,field,registered[0]));supported=True
                for t in parts:named_values[t.i]=subject
            else:problem('unrepresented_named_'+field,owner)
        if not supported:problem('unrepresented_named_'+field,owner)
    matches=sorted(set(matches))
    for a,b,field,value in matches:
        tokens=[t for t in doc if a<=t.idx<t.idx+len(t)<=b and t.i not in excluded]
        if not tokens:continue
        token=tokens[-1]
        owner=predicate(token)
        if owner is not None and owner.lemma_=='be' and owner.lower_ in ('was','were') and any(c.lemma_=='preference' and c.dep_=='attr' for c in owner.children):
            matched=[w for w in retained_wishes if any(p['attribute']==field and value in p['values'] for p in w['predicates'])]
            if matched:
                if len({w['role'] for w in matched})>1:problem('past_preference_reference_has_multiple_members',token,'genuine_ambiguity');continue
                past_wishes.extend(dict(wish=w,start=a,end=b,text=text[a:b]) for w in matched);continue
        if contrast_alternative(token) and any(n.lemma_ in ('prefer','wish','like') for n in token.ancestors):continue
        abstracts=[n for n in token.ancestors if n.lemma_ in ('requirement','condition','preference')]
        if abstracts and predicate(abstracts[0]) is not None and predicate(abstracts[0]).lemma_ in REFERENCE_VERBS:
            refs=[r for r in retained_conditions if r['attribute']==field and value in r['values']]
            explicit=any(c.i in heads and c.dep_ not in ('conj',) for c in abstracts[0].children)
            if refs and not explicit:
                retained_references.append(dict(start=a,end=b,text=text[a:b],conditions=refs));continue
        head=nearest(token,field)
        if head is None:
            whole=next((n for n in [token,*token.ancestors] if n.lemma_ in WHOLE),None)
            owner=predicate(token)
            if whole is None and owner is not None:whole=next((c for c in owner.children if c.dep_ in ('nsubj','nsubjpass') and c.lemma_ in WHOLE),None)
            if whole is not None and field=='style':
                global_rows.append(dict(attribute=field,value=value,start=a,end=b,negative=negative_attribute(token,whole),strength=strength(token,whole),token=token,universal=whole.lemma_ not in ('garment','piece','item') or any(c.lower_ in ('every','all') for c in whole.children)));continue
            # A comparative/reference edit may obtain a role only from the
            # verified conversation parent, never a guessed garment.
            refs={r for r in references}
            if refs and any(t.lower_ in ('it','they','its','them','their') for t in doc):
                if len(refs)==1:
                    global_rows.append(dict(attribute=field,value=value,start=a,end=b,negative=negative_attribute(token,None),strength=strength(token,None),token=token,role=next(iter(refs))));continue
                problem('garment_reference_has_multiple_antecedents',token,'genuine_ambiguity');continue
            # Event adjectives are context descriptions, not clothing facts.
            if any(n.pos_ in ('NOUN','PROPN') and n.lemma_ not in WHOLE|AXES for n in token.ancestors):continue
            problem('attribute_garment_scope_not_established',token,'genuine_ambiguity');continue
        row=dict(attribute=field,value=value,start=a,end=b,negative=negative_attribute(token,head),strength=strength(token,head),token=token)
        for target in shared.get(token.i,[head.i]):entries[target].append(dict(row))
    groups=[];spans=[];wishes=[]
    category_options={};category_sources={};skipped=set()
    def categories_for(head,category):
        if category:return [category]
        if head.lemma_=='shirt':return SHIRTS
        from app.domain.value_objects.garment_attributes import GARMENT_STRUCTURE
        role=heads[head.i][1][0];kind={'upper':'top','lower':'bottom','one_piece':'dress','outerwear':'outerwear'}[role]
        return [k for k,v in GARMENT_STRUCTURE.items() if v[0]==kind]
    for i,(head,(role,category)) in heads.items():
        others=alternatives(head)
        if not others or not any(t.lower_=='or' for t in doc[head.i:max(c.i for c in others)+1]):continue
        members=[head,*others]
        signature=lambda h:sorted((r['attribute'],r['value'],r['negative'],r['strength']) for r in entries[h.i])
        signatures=[signature(h) for h in members]
        differing={key for key in {(f,n,s) for sig in signatures for f,v,n,s in sig}
                   if len({tuple(v for f,v,n,s in sig if (f,n,s)==key) for sig in signatures})>1}
        # One independent axis on identical category alternatives is a union.
        # Two differing axes are correlated choices and remain unsupported.
        simple_union=(len(differing)==1 and all(set((f,n,s) for f,v,n,s in sig)==set((f,n,s) for f,v,n,s in signatures[0]) for sig in signatures)
                      and all(h.lemma_==head.lemma_ for h in others)
                      and all(categories_for(h,heads[h.i][1][1])==categories_for(head,category) for h in others)
                      and not next(iter(differing))[1])
        if any(heads[h.i][1][0]!=role or (signature(h)!=signature(head) and not simple_union) or strength(h,h)!=strength(head,head) for h in others):
            problem('correlated_garment_alternatives_not_representable',head);skipped.update(h.i for h in members);continue
        category_options[i]=sorted({v for h in members for v in categories_for(h,heads[h.i][1][1])})
        category_sources[i]=[(h.idx,h.idx+len(h)) for h in members]
        for h in others:entries[i].extend(entries[h.i]);skipped.add(h.i)
    def emit(role,rows,categories,source_token,soft=False,ban=False,universal=False):
        if soft and role=='all_selected':problem('whole_outfit_preference_not_supported_by_selector',source_token);return
        cs=[]
        if categories:cs.append(dict(attribute='category',operator='in',values=categories,negative=False,locations=category_sources.get(source_token.i,[(source_token.idx,source_token.idx+len(source_token))])))
        for field,negative in dict.fromkeys((r['attribute'],r['negative']) for r in rows):
            rs=[r for r in rows if (r['attribute'],r['negative'])==(field,negative)];values=sorted({r['value'] for r in rs})
            left=min(r['start'] for r in rs);right=max(r['end'] for r in rs)
            alternative=any(t.lower_=='or' and left<t.idx<right for t in doc)
            if len(values)>1 and field not in ('style','material'):
                if not alternative:
                    if not soft and not ban:
                        cs.extend(dict(attribute=field,operator='in',values=[value],negative=negative,locations=[(r['start'],r['end']) for r in rs if r['value']==value]) for value in values)
                    else:problem('scalar_conjunction_is_not_an_alternative',rs[0]['token'])
                    continue
            op=('contains_all' if len(values)>1 and not alternative else 'contains_any') if field in ('style','material') else 'in'
            cs.append(dict(attribute=field,operator=op,values=values,negative=negative,locations=[(r['start'],r['end']) for r in rs]))
        if not cs:return
        if soft:
            wishes.append(dict(id=f'w{len(wishes)+1:02d}',role=role,quantifier='exists',negative=bool(ban),source=dict(kind='source_proposition',normalized_text=text,garment_span=[source_token.idx,source_token.idx+len(source_token)]),predicates=[dict(id=f'p{i:02d}',**c) for i,c in enumerate(cs,1)]));return
        def group(items,q):
            out=[]
            for c in items:
                cid=f'c{sum(len(g["conditions"]) for g in groups)+len(out)+1:02d}'
                out.append(dict(id=cid,**{k:c[k] for k in ('attribute','operator','values')}))
                spans.extend(dict(condition_id=cid,source='nlp',start=a,end=b,text=text[a:b]) for a,b in c['locations'])
            if out:groups.append(dict(id=f'g{len(groups)+1:02d}',role=role,quantifier=q,conditions=out))
        if ban:group(cs,'none');return
        group([c for c in cs if not c['negative']],'all_present' if universal else 'exists')
        for c in cs:
            if c['negative']:group(([cs[0]] if categories else [])+[c],'none')
    for i,(head,(role,category)) in heads.items():
        if i in skipped:continue
        rows=entries[i];verb=predicate(head);head_strength=strength(head,head);soft=head_strength=='optional'
        if head_strength=='unresolved':continue
        if verb is not None and verb.lemma_=='need' and negated(verb):problem('absence_of_requirement_is_not_a_garment_prohibition',head);continue
        if verb is not None and verb.lemma_=='be' and rows and all(r['strength']=='optional' for r in rows) and not any(c.lower_ in ('must','shall') for c in verb.children):soft=True
        if verb is not None and verb.lemma_ in ('need','want','prefer','wear') and agent(verb) is False:problem('requirement_actor_not_established',head,'genuine_ambiguity');continue
        ban=prohibition(head)
        categories=category_options.get(i,categories_for(head,category))
        for child in head.children:
            if child.dep_ in ('amod','compound') and child.pos_=='ADJ' and child.i not in heads and not any(a<=child.idx<b for a,b,_,_ in matches) and child.lemma_ not in ('same','other','own','selected','chosen','main','primary'):
                problem('unrepresented_garment_attribute',child)
            if child.dep_ in ('relcl','acl') and not any(r['token'] in list(child.subtree) for r in rows) and not any(n.i in heads for n in child.subtree):problem('unrepresented_relative_condition',child)
        if verb is not None and (head.dep_ in ('nsubj','nsubjpass') or verb.lemma_ in ('make','change')):
            for complement in verb.children:
                if complement.dep_ not in ('acomp','attr','oprd','dobj') or complement.i in heads:continue
                if complement.lemma_ in AXES|WHOLE|{'compulsory','mandatory','optional','required','preferred','preference','requirement'}:continue
                if soft and complement.lemma_=='preferable':continue
                if complement.lemma_ in ('nice','good') and verb.lemma_=='be' and any(c.lemma_=='would' for c in verb.children):continue
                if complement.lemma_=='part' and any(c.lemma_ in WHOLE for p in complement.children if p.lemma_=='of' for c in p.subtree):continue
                if not any(a<=complement.idx<b for a,b,_,_ in matches):problem('unrepresented_predicative_garment_property',complement)
        if any(c.lower_ in ('every','all') for c in head.children):problem('category_restricted_universal_requires_scope',head);continue
        if soft:
            mandatory=[r for r in rows if r['strength']=='mandatory' and explicitly_required(r['token'])] if not ban else []
            if mandatory:emit(role,mandatory,categories,head)
            optional=[r for r in rows if r not in mandatory]
            if optional or not mandatory:emit(role,optional,categories,head,True,ban)
        else:
            emit(role,[r for r in rows if r['strength']=='mandatory'],categories,head,ban=ban)
            optional=[r for r in rows if r['strength']=='optional']
            if optional:emit(role,optional,[],head,True)
    for row in global_rows:
        emit(row.get('role','all_selected'),[row],[],row['token'],row['strength']=='optional',universal=row.get('universal',False))
    raw_conditions=dict(version='attribute-conditions-1.0.0',groups=consolidate(groups)) if groups else None
    if raw_conditions:
        try:AttributeConditions.from_dict(raw_conditions)
        except AttributeRequestError as e:issues.append(dict(field='condition',kind='contradictory_requirements' if e.status=='AttributeConflict' else 'implementation_limit',code=e.reason))
    if len(wishes)>4:issues.append(dict(field='condition',kind='implementation_limit',code='more_than_four_independent_wishes'))
    return dict(conditions=raw_conditions,spans=spans,wishes=wishes,issues=issues,garment_indices=list(heads),retained_references=retained_references,past_wishes=past_wishes)
