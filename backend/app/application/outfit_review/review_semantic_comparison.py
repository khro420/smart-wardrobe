"""Offline semantic comparison; never an interpreter or fashion policy.

Keep quantified members, Boolean structure and binding relationships explicit.
Only spelling, commutativity, Boolean equivalence and symbolic IDs normalize.
"""
from copy import deepcopy
VERSION='review-semantic-comparison-1.1.1'
ALIASES={'wrist-length':'long','elbow-length':'elbow','stripe':'striped','check':'checked'}
def value(raw):
    if not isinstance(raw,str):return raw
    return ALIASES.get(raw,raw).replace(' ','_').replace('-','_').lower()

def request_ast(request):
    """Expose complete same-member groups; never flatten existential AND."""
    groups=[];serial=0
    def collect(document,source):
        nonlocal serial
        bindings={}
        for group in (document.get('hard_intent') or {}).get('conditions',{}).get('groups',[]):
            serial+=1;binding=f'compiled-{serial}'
            if group.get('id') is not None:bindings[group['id']]=binding
            groups.append(_group(group,False,source,binding))
        if document.get('optional'):
            serial+=1;original=(document['optional'].get('binding') or {}).get('group_id')
            binding=bindings.get(original,f'optional-{serial}') if original is not None else f'optional-{serial}'
            groups.append(_group(document['optional'],True,source,binding))
    for clause in request.get('clauses',[]):collect(clause['document'],clause['source'])
    import json
    for row in request.get('occasions',[]):
        event=row['interpretation']
        for encoded in event.get('requirements',[]):
            if encoded.startswith('Required group: '):collect(dict(hard_intent=dict(conditions=dict(groups=[json.loads(encoded.partition(': ')[2])]))),row['source'])
            elif encoded.startswith('{'):
                value=json.loads(encoded)
                collect(value,row['source'])
    return {'op':'and','args':groups} if groups else None


def _group(group,optional,source,binding=None):
    predicates=group.get('conditions',group.get('predicates',[]));categories=next((p['values'] for p in predicates if p['attribute']=='category'),[])
    nodes=[]
    role=group['role'];role=None if role in ('all_selected','all_reviewed') else role
    quantifier='all' if group['quantifier']=='all_present' else 'exists'
    for p in predicates:
        atoms=[dict(op='atom',attribute=p['attribute'],value=v,category=None,role=role,quantifier=quantifier,binding=binding,evidence=source) for v in p['values']]
        node={'op':'and' if p['operator']=='contains_all' else 'or','args':atoms}
        nodes.append(node)
    node=dict(op='member',role=role,quantifier=quantifier,args=nodes,binding=binding,source=source)
    if group['quantifier']=='none':node=dict(op='not',arg=node)
    if optional:node=dict(op='optional',arg=node)
    return node



def _body(node):
    op=node['op']
    if op=='atom':return ('pred',node['attribute'],value(node['value']))
    if op in ('and','or'):return (op,tuple(_body(c) for c in node['args']))
    if op=='not':return ('not',_body(node['arg']))
    raise ValueError('Unsupported member predicate structure')

def _dnf(body):
    op=body[0]
    if op=='pred':return frozenset((frozenset((body,)),))
    if op=='not':
        child=body[1]
        if child[0]=='pred':return frozenset((frozenset((body,)),))
        if child[0]=='not':return _dnf(child[1])
        return _dnf(('or' if child[0]=='and' else 'and',tuple(('not',c) for c in child[1])))
    parts=[_dnf(c) for c in body[1]]
    if op=='or':return frozenset().union(*parts)
    result=frozenset((frozenset(),))
    for part in parts:
        result=frozenset(left|right for left in result for right in part)
        if len(result)>256:raise ValueError('Bounded semantic comparator capacity exceeded')
    return result

def _body_key(body):
    dnf=_dnf(body)
    # Boolean absorption is valid only inside the same quantified member.
    dnf=[c for c in dnf if not any(other<c for other in dnf)]
    return ('dnf',tuple(sorted((tuple(sorted(c,key=repr)) for c in dnf),key=repr)))

def _without_ids(form):
    if not isinstance(form,tuple):return form
    if form[0]=='member':return ('member',form[2],form[3],_without_ids(form[4]))
    return tuple(_without_ids(x) if isinstance(x,tuple) else x for x in form)

def _combine(op,children):
    flattened=[]
    for child in children:
        if child[0]==op:flattened.extend(child[1])
        else:flattened.append(child)
    merged={};other=[]
    for child in flattened:
        if child[0]=='member' and (child[1] is not None and (op=='and' or child[3]=='exists') or op=='or' and child[1] is None and child[3]=='exists'):
            key=child[1:4];merged.setdefault(key,[]).append(child[4])
        else:other.append(child)
    for (binding,role,q),bodies in merged.items():other.append(('member',binding,role,q,(op,tuple(bodies))))
    other=sorted(set(other),key=lambda x:repr(_without_ids(x)))
    return other[0] if len(other)==1 else (op,tuple(other))

def _neg(form):
    if form[0]=='not':return form[1]
    if form[0] in ('and','or'):return _combine('or' if form[0]=='and' else 'and',[_neg(c) for c in form[1]])
    # Never move negation through a quantifier or optional-preference boundary.
    return ('not',form)

def _form(node):
    op=node['op']
    if op=='atom':
        role=node.get('role');role=None if role in ('all_selected','all_reviewed') else role
        category=node.get('category') or (node.get('value') if node['attribute']=='category' else None)
        if role is None and category and node.get('quantifier') in ('any','exists'):
            from app.application.nlp.compositional_request_v1 import NOUNS
            role=NOUNS.get(value(category),(None,None))[0]
        q={'all_present':'all','any':'exists'}.get(node.get('quantifier'),node.get('quantifier'))
        body=_body(node)
        if node.get('category'):
            if value(node['category']) in ('top','bottom') and node['attribute']!='category':
                # An author-supplied generic Top/Bottom is an explicit role,
                # never a claim that an observed Top is a specific shirt.
                role='upper' if value(node['category'])=='top' else 'lower'
            else:body=('and',(body,('pred','category',value(node['category']))))
        return ('member',node.get('binding'),role,q,body)
    if op=='member':
        role=node.get('role');role=None if role in ('all_selected','all_reviewed') else role
        q={'all_present':'all','any':'exists'}.get(node.get('quantifier'),node.get('quantifier'))
        return ('member',node.get('binding'),role,q,('and',tuple(_body(c) for c in node['args'])))
    if op in ('and','or'):return _combine(op,[_form(c) for c in node['args']])
    if op=='not':return _neg(_form(node['arg']))
    if op=='optional':return ('optional',_form(node['arg']))
    if op=='if':return ('if',_form(node['antecedent']),_form(node['consequent']))
    if op=='except':return ('except',_form(node['domain']),value(node['exclude']['category']))
    raise ValueError('Unknown semantic operator')

def canonical(node):
    if node is None:return None
    form=_form(deepcopy(node));names={};counts={}
    def count(row):
        if row[0]=='member':
            if row[1] is not None:counts[row[1]]=counts.get(row[1],0)+1
        elif row[0] in ('and','or'):
            for child in row[1]:count(child)
        elif row[0] in ('not','optional','except'):count(row[1])
        elif row[0]=='if':count(row[1]);count(row[2])
    count(form)
    def alpha(row):
        op=row[0]
        if op=='member':
            binding=row[1]
            if binding is None or counts.get(binding)==1:identity=None
            else:
                if binding not in names:names[binding]=len(names)
                identity=names[binding]
            return ('member',identity,row[2],row[3],_body_key(row[4]))
        if op in ('and','or'):
            children=sorted(row[1],key=lambda x:repr(_without_ids(x)))
            children=tuple(sorted(set(alpha(c) for c in children),key=repr))
            return children[0] if len(children)==1 else (op,children)
        if op in ('not','optional'):return op,alpha(row[1])
        if op=='if':return op,alpha(row[1]),alpha(row[2])
        if op=='except':return op,alpha(row[1]),row[2]
        raise ValueError('Unknown canonical form')
    return alpha(form)

def semantic_groups(node):return canonical(node)
def ast_equal(actual,expected):
    return canonical(actual)==canonical(expected)
