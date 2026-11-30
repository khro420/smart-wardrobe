"""Frozen semantic checks, shared by future one-use batch and retained replay."""
from . import reviewer_hybrid_controls

def discrepancies(q,e):
    if q is None:return ['No complete interpretation']
    errors=[];kinds={i['kind'] for i in q['intents']};groups=[];meanings=[c.get('meaning',{}) for c in q.get('components',[])]
    for row in q['clauses']:
        d=row['document']
        groups.extend((g,row['optional']) for g in (d.get('hard_intent') or {}).get('conditions',{}).get('groups',[]))
        if d.get('optional'):p=d['optional'];groups.append((dict(role=p['role'],quantifier=p['quantifier'],conditions=p['predicates']),True))
    if 'unresolved' in e and bool(q['unresolved'])!=e['unresolved']:errors.append('Clarification outcome differs')
    if not e.get('unresolved') and not e.get('role_clarification') and not e.get('partial_goal') and not e.get('uncertain_scope_permitted') and q['unresolved']:errors.append('Unexpected clarification: '+str(q['unresolved']))
    if not set(e.get('intents',[]))<=kinds:errors.append('Missing intents '+str(set(e['intents'])-kinds))
    if 'clauses' in e and len(q['clauses'])!=e['clauses']:errors.append('Clothing clause count differs')
    if e.get('no_mandatory') and any(not o for g,o in groups):errors.append('Optional/uncertain meaning became mandatory')
    if e.get('event') and e['event'] not in [[o['interpretation']['context'],o['interpretation']['role']] for o in q['occasions']]:errors.append('Context/role missing')
    if e.get('social_event') and not any(o['interpretation'].get('activity_class')=='social_activity' or o['interpretation']['context'].startswith('social.') for o in q['occasions']):errors.append('Social activity missing')
    if e.get('target') and not any(t.get('style')==e['target'] or t.get('value')==e['target'] for t in q['appearance_targets']):errors.append('Appearance target missing')
    if e.get('meaning') and not any(m.get('kind')==e['meaning'] for m in meanings):errors.append('Conversational relation missing')
    if e.get('decision') and not any(m.get('decision') for m in meanings):errors.append('Advice decision missing')
    if e.get('acceptance') and not any(m.get('kind')=='acceptance' for m in meanings):errors.append('Explicit acceptance missing')
    if e.get('permission') and not any(m.get('kind')=='permission' for m in meanings):errors.append('Permission missing')
    if e.get('keep') and not q['restrictions']:errors.append('Keep restriction missing')
    if e.get('keep_group') and not any(s.get('required_count')==e['keep_group'] for r in q['restrictions'] for s in r['selectors']):errors.append('Exact keep-group cardinality missing')
    if e.get('preserve_attribute') and not any(e['preserve_attribute'] in m.get('preserve',{}).get('attributes',[]) for m in meanings):errors.append('Attribute-preservation scope missing')
    if e.get('relative_contribution') and not any(m.get('relative_contribution') for m in meanings):errors.append('Relative contribution uncertainty missing')
    if e.get('degree') and not any(t['direction']==e['degree'] for t in q['appearance_targets']):errors.append('Relative appearance question missing')
    if e.get('only_axis') and kinds & {'general_appearance','style_relationship','pattern_relationship'}:errors.append('Explicit axis polluted by unrelated appearance focus')
    if e.get('role_clarification') and not any(r['kind']=='event_role' for r in q['unresolved']):errors.append('Missing-role clarification not retained')
    if e.get('predicate'):
        f,v=e['predicate'];values=v if isinstance(v,list) else [v]
        if not any((not e.get('quantifier') or g['quantifier']==e['quantifier']) and (not e.get('role') or g['role']==e['role']) and any(p['attribute']==f and set(p['values'])==set(values) for p in g['conditions']) for g,o in groups):errors.append('Exact predicate/scope/quantifier missing')
    if e.get('optional') and not groups or e.get('optional') and not all(o for g,o in groups):errors.append('Optionality missing')
    return errors


def replay(row):
    from copy import deepcopy
    from app.application.outfit_review import review_request_v127 as reader
    trace=row['trace']
    def parse(raw):return reviewer_hybrid_controls.reconstruct(next(t for t in trace if t['kind']=='syntax' and t['source']==raw))
    def lookup(kind,raw):
        t=next((t for t in trace if t['kind'] in (kind,kind+'_refusal') and t['source']==raw),None)
        if not t or 'value' not in t:raise ValueError('Missing/refused retained '+kind+'; no new prediction invented')
        return deepcopy(t['value'])
    return reader.interpret(**{k:row[k] for k in ('goal','occasion','requirements')},parser=parse,compiler=lambda s:lookup('compiler',s),classifier=lambda s:lookup('classifier',s),occasion_reader=lambda s:lookup('activity',s))
