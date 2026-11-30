"""Owner-bound offline dialogue using the same meaning pass and hard kernel.

Only pure condition-merge/owner verification utilities are reused from the old
turn engine. Its language interpreters and request-verb gates are never called.
"""
from copy import deepcopy
from uuid import uuid4
import time
from app.domain.value_objects.attribute_conditions import digest,AttributeRequestError,AttributeConditions
from . import meaning,turn_execution,soft_selection,evaluation

class Conversation:
    def __init__(self,ttl=1200):self.states={};self.ttl=ttl
    def _access(self,sid,owner,wearer,revision,catalog):
        s=self.states.get(sid)
        if s is None or s['expires']<=time.monotonic():raise LookupError('Conversation expired')
        if (owner,wearer,revision,digest(catalog))!=(s['owner'],s['wearer'],s['revision'],s['catalog']):raise ValueError('Changed or foreign conversation')
        return s
    def view(self,sid):
        s=self.states[sid];return dict(id=sid,revision=s['revision'],understanding=deepcopy(s['value']),result=deepcopy(s['result']))
    def _draft(self,raw,doc,value,evidence):
        if any(i['kind']=='contradictory_requirements' for i in value['issues']):
            # Preserve an invalid draft as untrusted source propositions. It
            # can only execute after an explicit revision and full validation.
            empty=dict(conditions=None,spans=[],wishes=value['source_conditions']['wishes'])
            draft=meaning._document(raw,doc,empty,dict(context=None,role='unspecified',mentions=[],facets=[]),evidence)
            draft['hard_intent']=dict(version='research-unresolved-source-0.1.0',conditions=deepcopy(value['source_conditions']['conditions']),source=dict(raw=raw,source_sha256=digest(raw),spans=deepcopy(value['source_conditions']['spans'])))
            return draft
        return meaning._document(raw,doc,value['source_conditions'],dict(context=None,role='unspecified',mentions=[],facets=[]),evidence)
    def _focus(self,doc,prior=()):
        named={role for _,(role,_) in meaning.clothing.nominal_heads(doc.text,doc).values()}
        return sorted(named) if named else list(prior)
    def open(self,raw,doc,*,evidence,owner,wearer,catalog):
        if owner!=catalog['fixture']['owner_id'] or wearer not in catalog['fixture']['profiles']:raise ValueError('Foreign wardrobe')
        self.states={sid:s for sid,s in self.states.items() if s['expires']>time.monotonic()}
        if len(self.states)>=16:raise ValueError('Conversation capacity')
        value=meaning.interpret(raw,doc,evidence=evidence);draft=self._draft(raw,doc,value,evidence)
        result=meaning.select_outfit(catalog,value['document'],wearer,value['document']['soft_wishes']) if value['selection_permitted'] else None
        role_source=dict(value=value['event']['role'],raw=raw,source_sha256=digest(raw),spans=[meaning.original_span(meaning.normalize(raw),s['start'],s['end']) for s in value['event'].get('role_spans',[])]) if value['event']['role']!='unspecified' else None
        sid=str(uuid4());self.states[sid]=dict(owner=owner,wearer=wearer,catalog=digest(catalog),value=value,draft=draft,event=deepcopy(value['event']),event_source=dict(raw=raw,doc=doc,evidence=evidence),sources=[dict(raw=raw,sha256=digest(raw))],focus=self._focus(doc),role_source=role_source,result=result,expires=time.monotonic()+self.ttl,depth=0,seen=[result['selection']['selected']] if result and result['selection']['selected'] else [])
        self.states[sid]['revision']=digest(value);return self.view(sid)
    def submit(self,sid,raw,doc,*,evidence,owner,wearer,revision,catalog):
        state=self._access(sid,owner,wearer,revision,catalog)
        if state['depth']>=9:raise ValueError('Conversation turn limit')
        if len(self.states)>=16:raise ValueError('Conversation capacity')
        old=state['value'];context=state['event']['context']
        roles={g['role'] for g in (old['known']['hard_conditions'] or {}).get('groups',[]) if g['quantifier']=='exists'}|{w['role'] for w in old['known']['wishes']}
        hard_axes={(g['role'],p['attribute']) for g in (old['known']['hard_conditions'] or {}).get('groups',[]) for p in g['conditions']}
        soft_axes={(w['role'],p['attribute']) for w in old['known']['wishes'] for p in w['predicates'] if p['attribute']!='category'}-hard_axes
        retained=[dict(role=g['role'],condition_id=p['id'],attribute=p['attribute'],values=p['values']) for g in (old['known']['hard_conditions'] or {}).get('groups',[]) for p in g['conditions']]
        references=state.get('focus') or roles
        edit=meaning.interpret(raw,doc,evidence=evidence,parent_context=context,references=references,preference_axes=soft_axes,retained_conditions=retained,retained_wishes=old['known']['wishes'])
        event=deepcopy(edit['event']);explicit_context=bool(event['mentions']) or event.get('unresolved_context',False);context_changed=explicit_context and event['context']!=context
        anchors=[doc[t.i] for t in doc if any(m['start']<=t.idx<m['end'] for m in event['mentions'])]+[doc[s['anchor']] for s in event.get('unresolved_scopes',[])]
        additive=explicit_context and any(t.lower_ in ('also','too','both') and any(meaning._governor(t)==meaning._governor(a) for a in anchors) for t in doc)
        if additive and state['event'].get('occasion_requested',bool(context)):
            edit['issues'].append(dict(field='occasion',kind='implementation_limit',code='multiple_occasions_across_turns',context_alternatives=[c for c in (context,event['context']) if c is not None],previous_source_sha256=digest(state['event_source']['raw']),current_source_sha256=digest(raw),message='I kept the earlier occasion and clothing details. I cannot apply both occasion policies in one recommendation; please state which occasion should replace the other.'))
        preserve_code=not context_changed and state['event'].get('reported_dress_code') and not edit['event'].get('reported_dress_code')
        if not explicit_context:event=deepcopy(state['event'])
        elif not context_changed and event['role']=='unspecified':event['role']=state['event']['role'];event['role_spans']=[]
        if preserve_code:event=deepcopy(state['event'])
        if edit['event'].get('reported_dress_code') and not explicit_context:
            edit['issues'].append(dict(field='condition',kind='implementation_limit',code='code_update_needs_occasion_source',message='I understood the new dress code. Please include the occasion in the same message so I can bind its source correctly.'))
        if context_changed and state['event'].get('reported_dress_code') and not edit['event'].get('reported_dress_code'):
            edit['issues'].append(dict(field='condition',kind='implementation_limit',code='dress_code_scope_changed',message='The occasion changed. Please state whether the previous dress code still applies, together with the new occasion.'))
        if event['role'] in edit['event'].get('excluded_roles',[]):event['role']='unspecified';event['role_spans']=[]
        if edit['event']['role']!='unspecified':event['role']=edit['event']['role'];event['role_spans']=[]
        no_role_required=context_changed and event['context'] not in ('professional.job_interview','academic.presentation','ceremony.wedding')
        context_resolved=explicit_context and event['context'] is not None and not any(i['field']=='occasion' for i in edit['issues'])
        context_reasked=explicit_context and event.get('unresolved_context') and not additive
        old_issues=[deepcopy(i) for i in old['issues'] if not(i['field']=='role' and (event['role']!='unspecified' or no_role_required) or i['field']=='occasion' and (context_resolved or context_reasked and i['code']=='occasion_needs_confirmation'))]
        new_issues=[deepcopy(i) for i in edit['issues'] if not(i['field']=='role' and event['role']!='unspecified')]
        issues=old_issues+new_issues;draft=state['draft'];delta=self._draft(raw,doc,edit,evidence);operation='add_optional' if edit['known']['wishes'] else 'add_conditions'
        if draft is None or delta is None:issues.append(dict(field='condition',kind='contradictory_requirements',code='resolve_original_conflict_before_execution'))
        else:
            # An explicit property-change command revokes only one identified
            # axis; adding "too/also" never removes an earlier requirement.
            words={t.lower_ for t in doc};verbs={t.lemma_ for t in doc if t.pos_=='VERB'}
            gs=(delta.get('hard_intent') or {}).get('conditions',{}).get('groups',[])
            changes=[(g['role'],c['attribute']) for g in gs for c in g['conditions'] if c['attribute']!='category']
            replacement=bool(verbs & meaning.clothing.REVISION_VERBS or 'instead' in words) and not words & {'also','too'}
            axes=[]
            if replacement:
                for g in gs:
                    if g['quantifier']!='exists':continue
                    for c in g['conditions']:
                        if c['attribute']=='category' and len(c['values'])!=1:continue
                        if c['attribute']=='category' and c['attribute'] not in {p['attribute'] for old_g in (draft.get('hard_intent') or {}).get('conditions',{}).get('groups',[]) if old_g['role']==g['role'] and old_g['quantifier']=='exists' for p in old_g['conditions']}:continue
                        locations=[s for s in edit['source_conditions']['spans'] if s['condition_id']==c['id']]
                        tokens=[t for t in doc if any(s['start']<=t.idx<t.idx+len(t)<=s['end'] for s in locations)]
                        governed=any(any(n.lemma_ in meaning.clothing.REVISION_VERBS for n in [t,*t.ancestors]) for t in tokens)
                        local_instead=any(any(n.lower_=='instead' for n in a.children) for t in tokens for a in [t,*t.ancestors] if a.pos_ in ('VERB','AUX','NOUN'))
                        if not governed and not local_instead:continue
                        targets=[p for old_g in (draft.get('hard_intent') or {}).get('conditions',{}).get('groups',[]) if old_g['role']==g['role'] and old_g['quantifier']=='exists' for p in old_g['conditions'] if p['attribute']==c['attribute']]
                        if targets and not all(p['operator']==c['operator'] and p['values']==c['values'] for p in targets):axes.append((g['role'],c['attribute']))
                if axes:
                    delta['replace_required_axes']=[dict(role=r,attribute=f,source=dict(text=raw,source_sha256=digest(raw))) for r,f in sorted(set(axes))];operation='replace_required_axis'
            base=deepcopy(draft)
            past=edit['source_conditions'].get('past_wishes',[])
            if past:
                # A historical preference is retired only when a newly stated
                # mandatory scalar condition demonstrably conflicts with it.
                retired=[]
                for ref in past:
                    wish=ref['wish']
                    if wish.get('negative'):continue
                    incompatible=any(g['role']==wish['role'] and g['quantifier']=='exists' and p['operator']=='in' and q['operator']=='in' and p['attribute']==q['attribute'] and not set(p['values'])&set(q['values']) for g in gs for p in g['conditions'] for q in wish['predicates'])
                    if incompatible:retired.append(wish)
                base['soft_wishes']=[w for w in base['soft_wishes'] if w not in retired]
                base['superseded_optional_wishes']=[*base.get('superseded_optional_wishes',[]),*[dict(wish=deepcopy(w),source=dict(raw=raw,source_sha256=digest(raw)),reason='past_preference_superseded_by_explicit_requirement') for w in retired]]
            if 'instead' in words and delta['soft_wishes']:
                axes={(w['role'],p['attribute']) for w in delta['soft_wishes'] for p in w['predicates'] if p['attribute']!='category'}
                unsafe=[w for w in base['soft_wishes'] if w.get('negative') and len([p for p in w['predicates'] if p['attribute']!='category'])>1 and any((w['role'],p['attribute']) in axes for p in w['predicates'])]
                if unsafe:issues.append(dict(field='condition',kind='genuine_ambiguity',code='compound_negative_wish_revision',message='Should the earlier combined preference be removed, or should it remain alongside this new preference?'))
                else:
                    for w in base['soft_wishes']:w['predicates']=[p for p in w['predicates'] if (w['role'],p['attribute']) not in axes]
                    base['soft_wishes']=[w for w in base['soft_wishes'] if any(p['attribute']!='category' for p in w['predicates'])];operation='replace_optional'
            try:
                merged=turn_execution.merge(base,delta)
                if merged.get('hard_intent'):
                    merged['hard_intent']['conditions']=AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=meaning.clothing.consolidate(merged['hard_intent']['conditions']['groups']))).to_dict()
                if len(set(references))==1 and words & {'it','its','they','their','them'} and merged.get('hard_intent'):
                    merged['reference_binding']=dict(role=next(iter(references)),parent_document_sha256=digest(base),source_sha256=digest(raw),basis='recent_explicit_member' if state.get('focus') else 'unique_required_member')
                merged['revision']=digest({k:v for k,v in merged.items() if k!='revision'})
                draft=merged
                if merged.get('revoked_conditions'):
                    issues=[i for i in issues if i['kind']!='contradictory_requirements']
            except (AttributeRequestError,ValueError) as error:issues.append(dict(field='condition',kind='contradictory_requirements' if getattr(error,'status',None) in ('AttributeConflict','RequirementConflict') else 'implementation_limit',code=getattr(error,'reason',str(error))))
        source=dict(state['event_source']);role_source=None if context_changed else deepcopy(state['role_source'])
        if explicit_context and not preserve_code:source=dict(raw=raw,doc=doc,evidence=evidence)
        if context_changed:operation='change_occasion'
        if edit['event']['role']!='unspecified':
            mapping=meaning.normalize(raw)
            role_source=dict(value=edit['event']['role'],raw=raw,source_sha256=digest(raw),spans=[meaning.original_span(mapping,s['start'],s['end']) for s in edit['event']['role_spans']])
        known=dict(context=dict(situation=event['context'],role=event['role']) if event['context'] else None,events=event['mentions'],hard_conditions=(draft.get('hard_intent') or {}).get('conditions') if draft else old['known']['hard_conditions'],wishes=deepcopy(draft['soft_wishes']) if draft else deepcopy(old['known']['wishes']))
        value=dict(version=meaning.VERSION,status='pending' if issues else 'ready',selection_permitted=not issues,raw=raw,known=known,issues=meaning.explain_issues(issues),document=None,event=event,research_only=True,publication='withheld')
        if event.get('context_resolution'):
            value['context_resolution']=deepcopy(event['context_resolution'])
            if known['context']:known['context']['label']=event['context_resolution']['label']
        if issues:value['proposed_edit']=deepcopy(edit['known'])
        result=None;alternative=bool({t.lower_ for t in doc} & {'another','second','different','other'} and any(t.lemma_ in meaning.clothing.WHOLE for t in doc))
        alternative_source=dict(raw=raw,source_sha256=digest(raw)) if alternative else deepcopy(state.get('deferred_alternative'))
        alternative=bool(alternative_source)
        if alternative:value['alternative_request_source']=alternative_source
        if alternative and operation=='add_conditions':operation='alternative'
        if not issues:
            empty=dict(conditions=None,spans=[],wishes=[])
            projected=meaning._document(source['raw'],source['doc'],empty,event,source['evidence'])
            document=deepcopy(draft)
            for field in ('request','evaluation_request','interview_default','event_provenance'):
                document.pop(field,None)
                if field in projected:document[field]=deepcopy(projected[field])
            document['source_turns']=state['sources']+[dict(raw=raw,sha256=digest(raw))]
            document['event_source']=dict(raw=source['raw'],source_sha256=digest(source['raw']),model_evidence=deepcopy(source['evidence']))
            if edit['source_conditions'].get('retained_references'):document['retained_requirement_references']=dict(source_sha256=digest(raw),parent_revision=revision,references=deepcopy(edit['source_conditions']['retained_references']))
            if role_source:document['role_source']=deepcopy(role_source)
            document['revision']=digest({k:v for k,v in document.items() if k!='revision'})
            problem=meaning.execution_context_issue(document)
            if problem:
                issues.append(problem);value.update(status='pending',selection_permitted=False,issues=meaning.explain_issues(issues))
            else:
                result=meaning.select_outfit(catalog,document,wearer,document['soft_wishes'],seen=state['seen'] if alternative else ())
                value['document']=document
        updated=dict(state,value=value,draft=draft,event=event,event_source=source,focus=self._focus(doc,references),role_source=role_source,deferred_alternative=alternative_source if issues else None,sources=state['sources']+[dict(raw=raw,sha256=digest(raw))],result=result,depth=state['depth']+1,revision=digest(value))
        if result and result['selection']['selected']:updated['seen']=[*state['seen'],result['selection']['selected']]
        # A pending edit is a draft, never destruction or mutation of the
        # previous accepted revision; the caller can keep using that revision.
        child=str(uuid4());self.states[child]=updated
        return dict(**self.view(child),operation=operation,alternative_requested=alternative,parent_id=sid,parent_preserved=self.view(sid)['revision']==revision)

    def confirm_context(self,sid,context,*,owner,wearer,revision,catalog):
        """Explicit offline selection from this revision's offered contexts.

        This is a user action, never a model verdict or human accuracy label.
        No text is fabricated, reparsed, or passed to a model.
        """
        state=self._access(sid,owner,wearer,revision,catalog)
        if state['depth']>=9 or len(self.states)>=16:raise ValueError('Conversation limit')
        old=state['value'];questions=[q for q in old['issues'] if q['code']=='occasion_needs_confirmation']
        blockers=[q for q in old['issues'] if q['field']=='occasion' and q['code'] not in ('occasion_needs_confirmation','dress_code_needs_supported_context')]
        offers=state['event'].get('context_proposals',[])
        if old['status']!='pending' or len(questions)!=1 or blockers or context not in {p['context'] for p in offers}:raise ValueError('Context choice is not offered by this pending revision')
        source=state['event_source'];doc=source['doc'];event=deepcopy(state['event'])
        scope=event['unresolved_scopes'][0]
        if len(event['unresolved_scopes'])!=1:raise ValueError('Multiple unresolved activity scopes require a new source clarification')
        event.update(context=context,unresolved_context=False,context_proposals=[],mentions=[dict(context=context,start=scope['start'],end=scope['end'],authority='explicit_context_selection',specificity=0)])
        role,role_issues=meaning.role_meaning(doc,context);event.update(role)
        action=dict(kind='explicit_context_selection',context=context,label=next(p['label'] for p in offers if p['context']==context),parent_revision=revision,owner=owner,wearer=wearer,source_sha256=digest(source['raw']),phrase_being_clarified=meaning.original_span(meaning.normalize(source['raw']),scope['start'],scope['end']),offered_proposals=deepcopy(offers))
        event['context_resolution']=action
        issues=[deepcopy(q) for q in old['issues'] if q['code'] not in ('occasion_needs_confirmation','dress_code_needs_supported_context')]+role_issues
        document=deepcopy(state['draft']);result=None
        document['context_resolution']=deepcopy(action)
        if not issues:
            projected=meaning._document(source['raw'],doc,dict(conditions=None,spans=[],wishes=[]),event,source['evidence'])
            for key in ('request','evaluation_request','interview_default','event_provenance'):
                document.pop(key,None)
                if key in projected:document[key]=deepcopy(projected[key])
            document['event_source']=dict(raw=source['raw'],source_sha256=digest(source['raw']),model_evidence=deepcopy(source['evidence']))
            document['revision']=digest({k:v for k,v in document.items() if k!='revision'})
            problem=meaning.execution_context_issue(document)
            if problem:issues.append(problem)
            else:result=meaning.select_outfit(catalog,document,wearer,document['soft_wishes'],seen=state['seen'] if state.get('deferred_alternative') else ())
        known=deepcopy(old['known']);known['context']=dict(situation=context,role=event['role'],label=action['label']);known['events']=event['mentions']
        value=dict(version=meaning.VERSION,status='pending' if issues else 'ready',selection_permitted=not issues,raw=old['raw'],known=known,issues=meaning.explain_issues(issues),document=document if not issues else None,event=event,context_resolution=action,research_only=True,publication='withheld')
        role_source=dict(value=event['role'],raw=source['raw'],source_sha256=digest(source['raw']),spans=[meaning.original_span(meaning.normalize(source['raw']),s['start'],s['end']) for s in event['role_spans']]) if event['role']!='unspecified' else None
        updated=dict(state,value=value,event=event,draft=document,role_source=role_source,result=result,depth=state['depth']+1,revision=digest(value))
        if result and result['selection']['selected']:updated['seen']=[*state['seen'],result['selection']['selected']]
        if not issues:updated['deferred_alternative']=None
        child=str(uuid4());self.states[child]=updated
        return dict(**self.view(child),operation='confirm_context',parent_id=sid,parent_preserved=self.view(sid)['revision']==revision,alternative_requested=bool(state.get('deferred_alternative')))
