"""Exact confirmed reviewer domains; no changes to shared recommender semantics."""
from copy import deepcopy
import re
from . import review_requirement_source as source,review_requirement_v122 as previous,review_requirements,requirement_coverage as coverage,review_reference
from .contract import COLOURS,PATTERNS,SLEEVES,ROLL
from .observation_v11 import STYLES

VERSION='review-confirmed-conditions-1.1.0'
DOMAINS={'category':source.source.CATEGORIES,'palette_colour':COLOURS,'primary_colour':COLOURS,
    'pattern':PATTERNS,'style':STYLES,'sleeve_length':SLEEVES,'sleeve_state':ROLL}


def descriptors(raw):
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    rows=list(descriptor_matches(raw));covered=[(a,b) for a,b,_,_ in rows]
    for f,domain in [('primary_colour',COLOURS),('pattern',PATTERNS),('style',STYLES),('sleeve_length',SLEEVES),('sleeve_state',ROLL)]:
        for v in sorted(domain,key=len,reverse=True):
            phrase=v.replace('_',' ')
            for m in re.finditer(r'(?<!\w)'+re.escape(phrase).replace(r'\ ',r'[- ]')+r'(?!\w)',raw,re.I):
                if any(a<m.end() and m.start()<b for a,b in covered):continue
                rows.append((m.start(),m.end(),f,v));covered.append(m.span())
    for m in re.finditer(r'\bunrolled\b',raw,re.I):rows.append((m.start(),m.end(),'sleeve_state','not_rolled'))
    # Normalize only field vocabulary aliases; no family or category inference.
    return sorted((a,b,f,review_reference.normalize(f,v.replace(' ','_') if f=='style' else v)) for a,b,f,v in rows)


def validate(document):
    groups=(document.get('hard_intent') or {}).get('conditions',{}).get('groups',[])
    if document.get('optional'):
        p=document['optional'];groups=[*groups,dict(role=p['role'],quantifier=p['quantifier'],conditions=p['predicates'])]
    for g in groups:
        if g['role'] not in {*source.source.ROLES.values(),'all_selected'} or g['quantifier'] not in ('exists','none','all_present'):raise ValueError('Unsupported reviewer requirement scope')
        if not g['conditions']:raise ValueError('Empty requirement')
        for p in g['conditions']:
            if p['attribute'] in ('construction_collared','construction_structured','construction_tailored','colour_dominance'):
                if p['operator']!='bool_eq' or len(p['values'])!=1 or type(p['values'][0]) is not bool:raise ValueError('Invalid boolean reviewer condition')
                continue
            domain=DOMAINS.get(p['attribute'])
            if domain:
                if not p['values'] or any(review_reference.normalize(p['attribute'],v) not in domain for v in p['values']):raise ValueError('Unregistered exact reviewer value')
            else:
                # Keep unsupported materials/etc in original shared domain,
                # never authorize comparison from appearance evidence.
                source.validate(dict(hard_intent=dict(conditions=dict(groups=[dict(g,conditions=[p])])),optional=None))
            if p['operator'] not in ('in','contains_any','contains_all'):raise ValueError('Unsupported reviewer operator')


def compile(raw,tokens,*,optional=False,named_attributes=False,strict_existentials=False,grammar_version=VERSION):
    tokens=list(tokens);qualifiers=[];remove=set()
    for t in tokens:
        if t.dep_=='npadvmod' and t.lower_ in ('today','tonight','tomorrow'):
            qualifiers.append(dict(start=t.idx,end=t.idx+len(t),text=t.text,kind='stated_time'));remove.add(t.i)
        if t.lemma_ in ('review','assessment') and t.dep_=='pobj' and t.head.lower_=='for':
            branch=list(t.subtree)
            if all(x==t or x.pos_=='DET' and x.lower_ in ('this','the') for x in branch):
                part=[t.head,*branch];a=min(x.idx for x in part);b=max(x.idx+len(x) for x in part)
                qualifiers.append(dict(start=a,end=b,text=raw[a:b],kind='review_scope'));remove.update(x.i for x in part)
    document,reason=source.compile(raw,[t for t in tokens if t.i not in remove],optional=optional,descriptor_reader=descriptors,document_validator=validate,grammar_version=grammar_version,allow_set_conjunction=True,attribute_negation=True,named_attributes=named_attributes,strict_existentials=strict_existentials)
    if document:
        groups=(document.get('hard_intent') or {}).get('conditions',{}).get('groups',[])
        if document.get('optional'):groups=[*groups,document['optional']]
        for g in groups:
            predicates=g.get('conditions',g.get('predicates',[]))
            if g['role']=='all_selected' and predicates and all(p['attribute']=='sleeve_state' for p in predicates):g['role']='upper'
        a,b=source.source.bounds(tokens)
        if qualifiers:document['source_qualifiers']=qualifiers
        document['revision']=coverage.digest(dict(source=raw[a:b],document={k:v for k,v in document.items() if k!='revision'}))
    return document,reason


def catalog(occasion,inventory):
    result=previous.catalog(occasion,inventory)
    for row in result['requirements']:
        if row['role']=='upper' and row['predicates'] and all(p['attribute'] in ('sleeve_length','sleeve_state') for p in row['predicates']):
            row['source_identity_sha256']=row['identity_sha256']
            row['applicable_items']=[i['alias'] for i in inventory['inventory'] if inventory['facts'].get(i['alias']+'.role',['unknown'])[0] in ('upper','outerwear','one_piece','unknown')]
            row['scope_uncertain']=any(a+'.role' not in inventory['facts'] for a in row['applicable_items'])
            row['evidence_refs']=sorted({a+'.'+f for a in row['applicable_items'] for f in ('role','category','sleeve_length','sleeve_state') if a+'.'+f in inventory['facts']})
            row['sleeve_scope']='category_free_sleeved_garment'
            row['identity_sha256']=coverage.digest(dict(projection_version=VERSION,**{k:v for k,v in row.items() if k!='identity_sha256'}))
        if row['role'] not in ('footwear','hosiery','accessory'):continue
        row['applicable_items']=[i['alias'] for i in inventory['inventory'] if inventory['facts'].get(i['alias']+'.role',['unknown'])[0] in (row['role'],'unknown')]
        row['scope_uncertain']=any(a+'.role' not in inventory['facts'] for a in row['applicable_items'])
        row['evidence_refs']=sorted({a+'.'+f for a in row['applicable_items'] for f in ('role','category',*[('colours' if p['attribute']=='palette_colour' else p['attribute']) for p in row['predicates']]) if a+'.'+f in inventory['facts']})
    result['version']=VERSION;result['sha256']=coverage.digest({k:v for k,v in result.items() if k!='sha256'})
    return result


def comparison(entry,inventory):
    if entry.get('scope_uncertain'):return None,'unknown_attributes'
    results=[]
    for a in entry['applicable_items']:
        tests=[]
        for p in entry['predicates']:
            f=p['attribute']
            if f=='category':
                actual=review_requirements._confirmed_category(a,inventory)
                generic=actual=='top' and any(v in ('shirt','t_shirt','jersey','sweater') for v in p['values'])
                tests.append(None if actual is None or generic else actual in p['values']);continue
            if f not in ('palette_colour','pattern','style','sleeve_length','sleeve_state'):
                tests.append(None);continue
            field='colours' if f=='palette_colour' else f;key=a+'.'+field;ref=inventory['references'].get(key,{});values=inventory['facts'].get(key)
            ids=[i['id'] for i in inventory['inventory'] if i['alias']==a]
            if not values or ref.get('state')!='confirmed' or ref.get('garment_ids')!=ids or ref.get('value')!=values:tests.append(None);continue
            if f=='palette_colour' and 'multicoloured' in values and p['values']!=['multicoloured']:tests.append(None);continue
            target={review_reference.normalize(f,v) for v in p['values']}
            tests.append(target<=set(values) if p['operator']=='contains_all' else bool(target & set(values)))
        results.append(False if False in tests else None if not tests or None in tests else True)
    q=entry['quantifier']
    truth=(True if True in results else None if None in results else False) if q=='exists' else (False if True in results else None if None in results else True) if q=='none' else (False if False in results else None if not results or None in results else True)
    if entry.get('sleeve_scope') and truth is True and any(p['attribute']=='sleeve_length' and set(p['values']) & {'long','wrist-length'} for p in entry['predicates']):
        # Preserve existing long-sleeve coverage restraint without passing the
        # newly supported sleeve-state predicate to the historical comparator.
        matching=[a for a in entry['applicable_items'] if inventory['facts'].get(a+'.sleeve_length')==['long']]
        if matching and all(inventory['facts'].get(a+'.sleeve_state')==['rolled'] for a in matching):return None,'unknown_attributes'
    return truth,'unknown_attributes' if truth is None else None
