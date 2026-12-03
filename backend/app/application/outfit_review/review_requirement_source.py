"""Exact reviewer source frames using existing descriptors and observed taxonomy.

The shared compiler is retained as original evidence, never rewritten. These
small validated frames bridge its generation taxonomy to confirmed reviewer
categories. NLI has no role in authorizing a requirement or its strength.
"""
from copy import deepcopy
from . import review_source as source,review_request as language
from . import review_requirements as historical,requirement_coverage as coverage

VERSION='review-exact-source-conditions-1.0.0'
FUNCTION={'DET','PRON','AUX','ADP','CCONJ','SCONJ','PART','PUNCT','SPACE'}
GRAMMAR={'need','require','required','wear','want','prefer','like','look','avoid','include','be','have','please','dress','code','outfit','clothes','clothing','garment','item','piece','sleeve','optional','preferably','ideally','rather','nice','every','all','none','one','least','at','both','main','primary','colour','color','forbid','prohibit','invitation','say'}


def compile(raw,tokens,*,optional=False,descriptor_reader=None,document_validator=None,grammar_version=None,allow_set_conjunction=False,attribute_negation=False,named_attributes=False,strict_existentials=False):
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches as shared_descriptors
    descriptor_matches=descriptor_reader or shared_descriptors
    a,b=source.bounds(tokens);words={t.lower_ for t in tokens};lemmas={t.lemma_.lower() for t in tokens}
    hedge=source.optional_condition(tokens)
    if words & {'if','unless','except'} and not hedge:return None,'Conditional and exception scope cannot be checked by this bounded reviewer. State the current condition separately; no part has been dropped.'
    if 'should' in words and not lemmas & {'need','require'} and not words & {'must','required'}:
        return None,'Does should mean required or preferred? The cardinal or clothing condition is retained, but its strength needs confirmation before it can be assessed.'
    if any(t.pos_=='NUM' and t.lemma_!='one' and t.text!='1' for t in tokens):return None,'This numerical clothing count is not supported; its quantity has not been reduced to one.'
    if any(t.text in ('"','“','”') for t in tokens):
        adopted=lemmas & {'invitation','code'} and 'say' in lemmas
        if not adopted:return None,'Is the quoted statement an actual requirement you want this review to follow? A quotation alone does not adopt it.'
    targets=source.selectors(raw,tokens)
    desc=[(x,y,f,v.replace(' ','_') if isinstance(v,str) else v) for x,y,f,v in descriptor_matches(raw) if a<=x<y<=b]
    if not targets and not desc:return None,'State the garment condition and the exact attribute to check; no clothing requirement was inferred.'
    # A negation directly attached to a boolean adjective negates the
    # attribute, not the existence of the garment ("a shirt that is not
    # collared" differs from "do not wear a collared shirt").
    bool_fields={'construction_collared','construction_structured','construction_tailored','colour_dominance'}
    bool_neg={t.i for x,y,f,v in desc if attribute_negation and f in bool_fields and type(v) is bool
              for t in tokens if t.dep_=='neg' and x<=t.head.idx<t.head.idx+len(t.head)<=y}
    if bool_neg:
        desc=[(x,y,f,not v if f in bool_fields and type(v) is bool and any(t.i in bool_neg and x<=t.head.idx<t.head.idx+len(t.head)<=y for t in tokens) else v) for x,y,f,v in desc]
    attr_neg=bool_neg|{t.i for x,y,f,v in desc if attribute_negation and f=='sleeve_state' for t in tokens if x<=t.idx<t.idx+len(t)<=y}
    negations=[t for t in tokens if t.dep_=='neg' and t.i not in attr_neg]
    negative=bool(words & {'no','none','without'} or negations or lemmas & {'avoid','forbid','prohibit'})
    if len([t for t in tokens if t.dep_=='neg'])>1 or any(t.dep_=='neg' and t.head.lemma_ in ('need','avoid','mind') for t in tokens):return None,'Clarify whether you want to exclude the garment or are saying that exclusion is unnecessary. Negation has not been simplified.'
    if any(t.lemma_=='not' and t.i not in attr_neg for t in tokens) and 'require' in lemmas:
        if lemmas & {'want','prefer','like'}:optional=True;negative=False
        else:return None,'Saying a condition is not required does not itself request the opposite. Clarify your preference.'
    optional=optional or bool(lemmas & {'prefer'} or words & {'optional','preferably','ideally','rather'})
    if hedge:
        tokens=[t for t in tokens if t.lower_!='if' and t.lemma_!='possible']
    if words & {'can','could','may','would'} and not optional and not negative and not lemmas & {'need','require'} and 'required' not in words:
        return None,'Does this describe a mandatory condition, an optional preference or permission to wear something? The modal statement has not been promoted to a requirement.'
    selected={t.i for x,y,f,v in desc for t in tokens if x<=t.idx<t.idx+len(t)<=y}
    selected.update(t.i for ref in targets for t in tokens if ref['start']<=t.idx<t.idx+len(t)<=ref['end'])
    if named_attributes:
        labels={'pattern':'pattern','style':'style','colour':'primary_colour','color':'primary_colour'}
        selected.update(n.i for n in tokens if n.lemma_ in labels and any(f==labels[n.lemma_] and any(x<=t.idx<t.idx+len(t)<=y and t.head==n for t in tokens) for x,y,f,v in desc))

    if any(t.i not in selected and not(t.is_punct or t.is_space or t.pos_ in FUNCTION or t.lemma_.lower() in GRAMMAR or t.lower_ in GRAMMAR) for t in tokens):
        return None,'A modifier in this clothing condition has no supported exact representation. Clarify it rather than treating it as optional or omitting it.'
    if 'or' in words and len(targets)>1:
        roles={r['role'] for r in targets}
        if len(roles)!=1 or desc:return None,'These alternatives bind different garments or attributes. State separate same-garment alternatives; their OR scope remains unresolved.'
        groups=[dict(role=next(iter(roles)),quantifier='exists',conditions=[dict(attribute='category',operator='in',values=[r['category'] for r in targets])])]
    else:
        groups=[]
        refs=targets or [dict(role='upper' if any(f=='sleeve_length' for _,_,f,_ in desc) else 'all_selected',category=None,start=a,end=b)]
        for index,ref in enumerate(refs):
            role=ref['role'];category=ref['category']
            if role=='unknown':return None,'The exact garment role remains unverified; identify the garment before checking this condition.'
            # Nominal conjunctions remain same-member units: modifiers before
            # this noun and after the previous member belong to this member.
            left=a if index==0 else refs[index-1]['end']
            right=b if index==len(refs)-1 else ref['end']
            bound=[(x,y,f,v) for x,y,f,v in desc if left<=x<y<=right]
            predicates=[]
            if category and category!='top':predicates.append(dict(attribute='category',operator='in',values=[category]))
            for field in dict.fromkeys(f for _,_,f,_ in bound):
                rows=[r for r in bound if r[2]==field];values=list(dict.fromkeys(r[3] for r in rows))
                links=[{t.lower_ for t in tokens if one[1]<=t.idx<two[0] and t.lower_ in ('and','or')} for one,two in zip(rows,rows[1:])]
                conjunction=allow_set_conjunction and field in ('primary_colour','pattern','style') and len(values)>1 and all(link=={'and'} for link in links) and not(field=='primary_colour' and lemmas & {'primary','main','dominant'})
                invalid_links=any(link!={'or'} for link in links) if allow_set_conjunction else any('or' not in link for link in links)
                if len(values)>1 and not conjunction and invalid_links:
                    return None,'Several values are bound to the same attribute without a verified alternative. Clarify AND versus OR for that garment.'
                if field=='primary_colour' and not lemmas & {'primary','main','dominant'}:field='palette_colour'
                predicates.append(dict(attribute=field,operator='contains_all' if conjunction else 'contains_any' if field in ('pattern','style','palette_colour') else 'bool_eq' if field in ('construction_collared','construction_structured','construction_tailored','colour_dominance') else 'in',values=values))
            if not predicates:return None,'The garment condition has no supported attribute or exact category.'
            existential=strict_existentials and ('one' in words or any(t.lemma_ in ('garment','piece','item') and t.tag_!='NNS' and any(c.lower_ in ('a','an') for c in t.children) for t in tokens))
            universal=bool(words & {'every','all'}) or role=='all_selected' and not existential and any(p['attribute']=='style' for p in predicates)
            if universal and category:
                return None,'Does the universal condition apply only to this garment category or to every garment? Category-restricted universal scope remains unresolved rather than requiring every piece to be that category.'
            quantifier='none' if negative else 'all_present' if universal else 'exists'
            groups.append(dict(role=role,quantifier=quantifier,conditions=predicates))
    if negative:
        for group in groups:group['quantifier']='none'
    if optional and len(groups)!=1:return None,'This optional preference spans several garments. State the preference for each garment separately so its strength and binding stay explicit.'
    selected_grammar='review-boolean-conditions-1.0.0' if any(p['attribute'] in bool_fields for g in groups for p in g['conditions']) else grammar_version or VERSION
    document=dict(request={},hard_intent=None if optional else dict(conditions=dict(groups=groups)),optional=dict(role=groups[0]['role'],quantifier=groups[0]['quantifier'],predicates=groups[0]['conditions']) if optional else None,grammar_version=selected_grammar)
    document['revision']=language.digest(dict(source=raw[a:b],document=document));(document_validator or validate)(document)
    return document,None


def validate(document):
    from app.domain.value_objects.garment_description_evidence import CANONICAL_ENUMS
    groups=(document.get('hard_intent') or {}).get('conditions',{}).get('groups',[])
    if document.get('optional'):
        wish=document['optional'];groups=[*groups,dict(role=wish['role'],quantifier=wish['quantifier'],conditions=wish['predicates'])]
    for group in groups:
        if group['role'] not in {*source.ROLES.values(),'all_selected'} or group['quantifier'] not in ('exists','none','all_present'):raise ValueError('Unsupported exact reviewer scope')
        if not group['conditions']:raise ValueError('Empty requirement is not a verified condition')
        for predicate in group['conditions']:
            field=predicate['attribute'];values=predicate['values']
            if field in ('construction_collared','construction_structured','construction_tailored','colour_dominance'):
                if predicate['operator']!='bool_eq' or len(values)!=1 or type(values[0]) is not bool:raise ValueError('Invalid boolean reviewer condition')
                continue
            domain=source.CATEGORIES if field=='category' else CANONICAL_ENUMS.get('primary_colour' if field=='palette_colour' else field)
            if not domain or not values or not all(v.replace('_',' ') in domain or v in domain for v in values):raise ValueError('Unregistered reviewer requirement value')
            if predicate['operator'] not in ('in','contains_any','contains_all'):raise ValueError('Unsupported exact reviewer operator')


def catalog(occasion,inventory):
    value=historical.catalog(occasion,inventory)
    for row in value['requirements']:
        row['evidence_refs']=sorted(set(row['evidence_refs'])|{a+'.category' for a in row['applicable_items'] if any(p['attribute']=='category' for p in row['predicates']) and historical._confirmed_category(a,inventory) is not None})
    value['version']=VERSION;value['sha256']=language.digest({k:v for k,v in value.items() if k!='sha256'})
    return value


def comparison(entry,inventory):
    if entry['scope_uncertain']:return None,'unknown_attributes'
    rows=[];reasons=[]
    for alias in entry['applicable_items']:
        tests=[]
        for p in entry['predicates']:
            if p['attribute']=='category' and p['operator']=='in' and set(p['values'])<=source.CATEGORIES:
                actual=historical._confirmed_category(alias,inventory)
                generic=actual=='top' and any(value in ('shirt','t_shirt','jersey','sweater') for value in p['values'])
                tests.append((None,'unknown_attributes') if actual is None or generic else (actual in p['values'],None))
            else:tests.append(coverage._predicate(alias,p,inventory['facts']))
        reasons.extend(reason for value,reason in tests if reason)
        rows.append(False if any(v is False for v,_ in tests) else None if not tests or any(v is None for v,_ in tests) else True)
    q=entry['quantifier']
    if q=='exists':truth=True if True in rows else None if None in rows else False
    elif q=='none':truth=False if True in rows else None if None in rows else True
    elif q=='all_present':truth=False if False in rows else None if not rows or None in rows else True
    else:return None,'unsupported_criteria'
    return truth,next(iter(reasons),'unknown_attributes') if truth is None else None
