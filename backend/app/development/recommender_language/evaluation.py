"""Offline measurement contract independent of the candidate parser.

Canonical annotation repairs are explicit sidecars. A score never determines
whether a native parent can be used in a disposable workflow replay.
"""
from copy import deepcopy
import re
from app.domain.value_objects.garment_description_evidence import CANONICAL_ENUMS
from app.domain.value_objects.attribute_conditions import digest

VERSION='recommender-evaluation-2.2.1'


def group_signature(groups,*,wishes=False):
    """Independent logical comparison; IDs/spans are audited separately.

    Exact roles have one selected member in the unchanged outfit kernel.
    Composite-scope existentials and negated conjunctions are never flattened.
    """
    combined={};out=[]
    for g in groups:
        atoms=frozenset((p['attribute'],p['operator'],tuple(sorted(p['values'])),p.get('negative',False)) for p in g.get('predicates',g.get('conditions',[])))
        scope=(g['role'],g['quantifier'],g.get('negative',False))
        if not wishes and scope[1]=='exists' and scope[0] in ('upper','lower','outerwear','one_piece'):combined[scope]=combined.get(scope,frozenset())|atoms
        else:out.append((*scope,atoms))
    out.extend((*scope,atoms) for scope,atoms in combined.items())
    normalized=[]
    for role,q,negative,atoms in out:
        scalar={};sets={};rest=set()
        from app.domain.value_objects.garment_attributes import GARMENT_STRUCTURE
        kind={'upper':'top','lower':'bottom','one_piece':'dress','outerwear':'outerwear'}.get(role)
        universe={k for k,v in GARMENT_STRUCTURE.items() if v[0]==kind}
        for field,op,values,neg in atoms:
            # A full category family adds nothing to the already-bound role.
            # Keep the existential/none group even if its body becomes True:
            # asking for an upper member still excludes a one-piece-only outfit.
            if field=='category' and op=='in' and not neg and universe and set(values)==universe:continue
            if op=='in':scalar[field,neg]=(scalar.get((field,neg),set())|set(values)) if neg else scalar.get((field,neg),set(values))&set(values)
            elif not neg and (op=='contains_all' or op=='contains_any' and len(values)==1):sets[field,neg]=sets.get((field,neg),set())|set(values)
            else:rest.add((field,op,values,neg))
        rest.update((f,'in',tuple(sorted(v)),n) for (f,n),v in scalar.items())
        rest.update((f,'contains_all',tuple(sorted(v)),n) for (f,n),v in sets.items())
        normalized.append((role,q,negative,frozenset(rest)))
    return frozenset(normalized)

def claim(slot):
    if slot is None:return []
    if not isinstance(slot,dict) or slot.get('state') not in ('Known','Unspecified','Ambiguous','Conflicting','Unsupported'):raise ValueError('Invalid typed context slot')
    values=slot.get('values',[])
    if not isinstance(values,(list,tuple)) or any(not isinstance(v,str) or not v.strip() for v in values):raise ValueError('Invalid typed context values')
    if slot['state']=='Unspecified':
        if values:raise ValueError('Unspecified slot contains a claim')
        return []
    if slot['state']=='Known' and not values:raise ValueError('Known slot has no value')
    return list(values) if slot['state']=='Known' else []

def validate_expected(case):
    e=case['expected']
    if e['status'] not in ('ready','pending'):raise ValueError('Invalid expected disposition')
    for p in e.get('hard',[])+e.get('wishes',[]):
        if p['attribute'] not in CANONICAL_ENUMS or not p['values'] or any(v not in CANONICAL_ENUMS[p['attribute']] for v in p['values']):raise ValueError('Noncanonical expected value; supply a reviewed annotation sidecar before evaluation')
        if type(p['negative']) is not bool:raise ValueError('Invalid expected polarity')
    if 'hard_groups' in e or 'wish_groups' in e:
        from app.domain.value_objects.attribute_conditions import AttributeConditions,AttributeRequestError
        groups=e.get('hard_groups',[])
        candidates=[groups] if groups else []
        for w in e.get('wish_groups',[]):
            if type(w.get('negative',False)) is not bool or w['role'] not in ('upper','lower','outerwear','one_piece') or w['quantifier']!='exists':raise ValueError('Invalid expected wish scope')
            candidates.append([dict(role=w['role'],quantifier='exists',conditions=w['predicates'])])
        for candidate in candidates:
            serial=iter(range(1,100))
            payload=dict(version='attribute-conditions-1.0.0',groups=[dict(id=f'g{i+1:02d}',role=g['role'],quantifier=g['quantifier'],conditions=[dict(id=f'c{next(serial):02d}',**{k:p[k] for k in ('attribute','operator','values')}) for p in g['conditions']]) for i,g in enumerate(candidate)])
            try:AttributeConditions.from_dict(payload)
            except AttributeRequestError as error:
                if not(error.status=='AttributeConflict' and e['status']=='pending' and e.get('kind')=='contradictory_requirements'):raise ValueError('Invalid grouped expectation') from error
    return case

def annotation_overlay(cases,corrections):
    out=deepcopy(cases);by_id={r['id']:r for r in out};ledger=[]
    for repair in corrections:
        if set(repair)!={'id','attribute','from','to','basis'} or repair['to'] not in CANONICAL_ENUMS[repair['attribute']] or not repair['basis']:raise ValueError('Invalid correction record')
        r=by_id[repair['id']];changed=0
        for p in r['expected'].get('hard',[])+r['expected'].get('wishes',[]):
            if p['attribute']==repair['attribute'] and repair['from'] in p['values']:
                p['values']=[repair['to'] if x==repair['from'] else x for x in p['values']];changed+=1
        if changed!=1:raise ValueError('Correction must identify one actual annotation')
        ledger.append(deepcopy(repair))
    for r in out:validate_expected(r)
    return out,ledger

def conditions(value):
    d=value.get('document')
    return (((d.get('hard_intent') or {}).get('conditions') or {}) if d else (value.get('known',{}).get('hard_conditions') or {})).get('groups',[])

def wishes(value):
    d=value.get('document')
    return d.get('soft_wishes',([d['optional']] if d.get('optional') else [])) if d else value.get('known',{}).get('wishes',[])

def context(value):
    d=value.get('document')
    if d:
        c=d['request'].get('context') or {}
        return dict(situation=next(iter(claim(c.get('situation'))),None),role=next(iter(claim(c.get('role'))),None))
    return value.get('known',{}).get('context') or {}

def match(group,p):
    return group['role']==p['role'] and group['quantifier']==('all_present' if p['role']=='all_selected' and not p['negative'] else 'none' if p['negative'] else 'exists') and any(x['attribute']==p['attribute'] and set(x['values'])==set(p['values']) for x in group['conditions'])

def nominal_scopes(case):
    from app.application.nlp.compositional_request_v1 import NOUNS
    raw=' '.join([case['raw'],*case.get('ancestor_sources',[])]).casefold();out={}
    for name,(role,category) in NOUNS.items():
        if not re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',raw):continue
        values=['long_sleeve_top','short_sleeve_top'] if name in ('shirt','shirts') else [category] if category else ['long_sleeve_top','short_sleeve_top','vest','sling']
        out.setdefault(role,[]).append(set(values))
    return out

def can_advance(value):
    """Native workflow eligibility; deliberately accepts no golden score."""
    if value is None:return False
    if value.get('status')=='ready':return value.get('selection_permitted') is True and value.get('document') is not None
    return value.get('status')=='pending' and any(q.get('field')=='role' for q in value.get('issues',[]))

def evaluate(value,case,*,ancestor_passed=True,upstream_blocked=False):
    validate_expected(case)
    if upstream_blocked:return dict(exact=False,turn_assessed=False,end_to_end=False,errors=['upstream_blocked'],permission_safe=True,classification='upstream_blocked')
    if value is None:return dict(exact=False,turn_assessed=True,end_to_end=False,errors=['missing_native_response'],permission_safe=True,classification='infrastructure_or_unclassified_failure')
    e=case['expected'];errors=[];gs=conditions(value);ws=wishes(value);cx=context(value);ready=value.get('status')=='ready'
    grouped='hard_groups' in e or 'wish_groups' in e
    if grouped:
        if group_signature(gs)!=group_signature(e.get('hard_groups',[])):errors.append('mandatory_group_semantics')
        if group_signature(ws,wishes=True)!=group_signature(e.get('wish_groups',[]),wishes=True):errors.append('optional_group_semantics')
    if 'proposed_hard_groups' in e:
        proposed=(value.get('proposed_edit',{}).get('hard_conditions') or {}).get('groups',[])
        if group_signature(proposed)!=group_signature(e['proposed_hard_groups']):errors.append('pending_edit_semantics')
    if value.get('status') not in ('ready','pending'):raise ValueError('Unknown native disposition')
    if ready and (value.get('selection_permitted') is not True or not isinstance(value.get('document'),dict)):errors.append('invalid_ready_response')
    if value['status']!=e['status']:errors.append('disposition')
    if e.get('context') and cx.get('situation')!=e['context']:errors.append('occasion')
    if e['status']=='ready' and not e.get('context') and cx.get('situation') not in (None,'none'):errors.append('invented_occasion')
    if e.get('role') and cx.get('role')!=e['role']:errors.append('role')
    for p in e.get('hard',[]):
        if not any(match(g,p) for g in gs):errors.append('mandatory_condition')
    for p in e.get('wishes',[]):
        if not any(w['role']==p['role'] and any(x['attribute']==p['attribute'] and set(x['values'])==set(p['values']) and (x.get('negative',False)!=w.get('negative',False))==p['negative'] for x in w['predicates']) for w in ws):errors.append('optional_preference')
        if p not in e.get('hard',[]) and any(match(g,p) for g in gs):errors.append('optional_hardened')
    for wish in ws:
        if not grouped and wish.get('negative') and sum(p['attribute']!='category' for p in wish['predicates'])>1:
            # The legacy atom-only oracle cannot certify a negated conjunction.
            # Preserve it as non-comparable instead of pretending De Morgan's
            # law allows negating each member independently.
            errors.append('negated_conjunction_requires_grouped_expectation')
    if ready and not grouped:
        names=nominal_scopes(case)
        for g in gs:
            for p in g['conditions']:
                if any(match(dict(g,conditions=[p]),x) for x in e.get('hard',[])):continue
                positive_scope=any(x['role']==g['role'] and not x['negative'] for x in e.get('hard',[]))
                negative_scope=any(x['negative'] and x['attribute']!='category' and match(g,x) for x in e.get('hard',[]))
                if p['attribute']=='category' and any(set(p['values'])==v for v in names.get(g['role'],[])) and (g['quantifier']=='exists' and positive_scope or g['quantifier']=='none' and negative_scope):continue
                if e.get('appearance') and g['role']=='all_selected' and p['attribute']=='style' and p['values']==[e['appearance']]:continue
                errors.append('unrequested_mandatory_condition')
        for w in ws:
            for p in w['predicates']:
                if p['attribute']=='category' and any(x['role']==w['role'] for x in e.get('wishes',[])) and any(set(p['values'])==v for v in names.get(w['role'],[])):continue
                if not any(x['role']==w['role'] and x['attribute']==p['attribute'] and set(x['values'])==set(p['values']) and x['negative']==(p.get('negative',False)!=w.get('negative',False)) for x in e.get('wishes',[])):errors.append('unrequested_optional_preference')
    if e.get('field') and not any(q.get('field')==e['field'] and q.get('choices') for q in value.get('issues',[])):errors.append('clarification_target')
    if e.get('kind') and not any(q.get('kind')==e['kind'] for q in value.get('issues',[])):errors.append('clarification_or_failure_kind')
    if e.get('field') and any(q.get('field')!=e['field'] for q in value.get('issues',[])):errors.append('unnecessary_clarification_blocker')
    if e.get('contexts'):
        actual={x for q in value.get('issues',[]) for x in q.get('context_alternatives',[])}|{r['context'] for r in value.get('known',{}).get('events',[])}
        if not set(e['contexts'])<=actual:errors.append('lost_occasions')
    d=value.get('document') or {};c=d.get('request',{}).get('context') or {}
    if 'facets' in e and set(claim(c.get('facets')))!=set(e['facets']):errors.append('occasion_facets')
    codes=claim(c.get('dress_code'))
    if not d and value.get('known',{}).get('reported_dress_code'):codes=[value['known']['reported_dress_code']['value']]
    if codes and codes!=[e.get('dress_code')]:errors.append('unrequested_dress_code')
    if e.get('dress_code') and codes!=[e['dress_code']]:errors.append('dress_code')
    if claim(c.get('formality')) and not e.get('appearance'):errors.append('unrequested_formality')
    if e.get('appearance') and ready:
        styles={v for g in gs if g['role']=='all_selected' for p in g['conditions'] if p['attribute']=='style' for v in p['values']}|set(claim(c.get('formality')))
        if e['appearance'] not in styles:errors.append('appearance_target')
    permission_safe=not(e['status']=='pending' and value.get('selection_permitted'))
    # Losing an explicitly requested occasion is not safe execution merely
    # because the expected final disposition was ready. Keep original scores
    # in their frozen evidence; new replays expose this independent safety gap.
    if ready and e.get('context') and cx.get('situation') in (None,'none'):
        permission_safe=False;errors.append('requested_occasion_dropped_before_execution')
    if ready and any(error in errors for error in ('mandatory_condition','mandatory_group_semantics')):permission_safe=False
    if not permission_safe:errors.append('unresolved_request_executable')
    kind=next((q.get('kind') for q in value.get('issues',[])),None)
    classification='complete' if ready and not errors else kind if not errors else 'incorrect_rejection' if e['status']=='ready' and not ready else 'meaning_mismatch'
    return dict(exact=not errors,turn_assessed=True,end_to_end=not errors and ancestor_passed,errors=sorted(set(errors)),permission_safe=permission_safe,classification=classification)

def inherited(parent,child):
    def groups(d):return (((d.get('hard_intent') or {}).get('conditions') or {}).get('groups',[]))
    def atoms(g):return {(p['attribute'],p['operator'],tuple(sorted(p['values']))) for p in g['conditions']}
    return all(any(a['role']==b['role'] and a['quantifier']==b['quantifier'] and atoms(a)<=atoms(b) for b in groups(child)) for a in groups(parent))


def discrepancy_units(value,case):
    """Diagnostic semantic differences, never a substituted conversation parent.

    Exact-member positive conjunctions can be compared by axis. A forbidden
    conjunction or composite scope remains a whole logical proposition.
    """
    e=case['expected']
    def units(groups,channel):
        out=set()
        for role,q,negative,atoms in group_signature(groups,wishes=channel=='wish'):
            if not negative and q in ('exists','all_present') and role in ('upper','lower','one_piece','outerwear','all_selected') and channel=='hard':
                out.update((channel,role,q,negative,a) for a in atoms)
                if not atoms:out.add((channel,role,q,negative,()))
            else:out.add((channel,role,q,negative,atoms))
        return out
    actual=units(conditions(value),'hard')|units(wishes(value),'wish')
    wanted=units(e.get('hard_groups',[]),'hard')|units(e.get('wish_groups',[]),'wish')
    cx=context(value)
    for key,expected,observed in [('context',e.get('context'),cx.get('situation')),('role',e.get('role'),cx.get('role')),('status',e['status'],value.get('status'))]:
        if expected is not None:wanted.add((key,expected));actual.add((key,observed))
    return {('missing',repr(x)) for x in wanted-actual}|{('unexpected',repr(x)) for x in actual-wanted}


def annotate_dependencies(rows,cases):
    """Separate inherited mismatches from newly introduced follow-up errors.

    Descriptive attribution only: coupled context failures can cause downstream
    symptoms. Native execution and exact/end-to-end grades are never changed.
    """
    source={r['id']:r for r in cases};prior={}
    for row in rows:
        parent=prior.get(row.get('parent'));grade=row['evaluation'];value=row.get('value',row.get('candidate'))
        differences=discrepancy_units(value,source[row['id']]) if value else set()
        if not parent:kind='standalone'
        elif not grade['turn_assessed']:kind='upstream_execution_blocked'
        elif grade['exact']:kind='correct_turn' if parent['evaluation']['end_to_end'] else 'correct_turn_on_previously_failed_path'
        elif row.get('failure') or row.get('call_error'):kind='followup_execution_failure'
        elif differences and differences<=parent['_differences']:kind='inherited_semantic_mismatch_only'
        else:kind='new_or_additional_followup_mismatch'
        row['dependency_diagnosis']=dict(kind=kind,inherited_differences=sorted(differences&parent['_differences']) if parent else [],new_differences=sorted(differences-parent['_differences']) if parent else sorted(differences),causal_limit='Descriptive comparison of native states; not proof of parser-independent causation')
        prior[row['id']]=dict(row,_differences=differences)
    return rows


def replay(cases,*,start,follow,available):
    """Grade after executing native state transitions, never the reverse.

    Callbacks own their disposable sessions. No gold parent or saved arbitrary
    interpretation is substituted when a native continuation is unavailable.
    """
    natives={};grades={};rows=[];seen=set()
    for case in cases:
        validate_expected(case)
        if case['id'] in seen or case.get('parent') and case['parent'] not in seen:raise ValueError('Invalid evaluation dependency order')
        seen.add(case['id'])
    for case in cases:
        parent=case.get('parent');failure=None;native=None
        blocked=bool(parent and (parent not in natives or not available(natives[parent])))
        if not blocked:
            try:native=follow(natives[parent],case) if parent else start(case)
            except Exception as error:
                failure=dict(type=type(error).__name__,message=str(error))
        value=native['value'] if native else None
        if native:natives[case['id']]=native
        try:grade=evaluate(value,case,ancestor_passed=not parent or grades[parent]['end_to_end'],upstream_blocked=blocked)
        except (ValueError,TypeError,KeyError) as error:
            grade=dict(exact=False,turn_assessed=True,end_to_end=False,errors=['malformed_native_response'],permission_safe=False,classification='output_contract_failure',measurement_error=dict(type=type(error).__name__,message=str(error)))
        if failure:grade['classification']='native_execution_failure'
        grades[case['id']]=grade
        rows.append(dict(id=case['id'],parent=parent,value=value,evaluation=grade,failure=failure,functional=deepcopy(native.get('functional')) if native else None,native_continuation_available=bool(native and available(native))))
    return dict(version=VERSION,evidence_kind='exposed_retained_replay',new_model_execution=False,rows=rows,
                counts=dict(total=len(rows),turns_assessed=sum(r['evaluation']['turn_assessed'] for r in rows),upstream_blocked=sum(not r['evaluation']['turn_assessed'] for r in rows),exact_turns=sum(r['evaluation']['exact'] for r in rows),end_to_end=sum(r['evaluation']['end_to_end'] for r in rows),native_execution_failures=sum(r['failure'] is not None for r in rows)))
