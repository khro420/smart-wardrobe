"""Inactive qualitative reviewer candidate; no recommender eligibility changes.

The project-owner-approved reviewer conventions admit formal presentation attire
and flexible social appearances. They are not institutional dress codes, human
fashion validation, physical suitability or claims about wardrobe alternatives.
"""
from copy import deepcopy
from . import request_assessment_candidate as parent,review_feedback,review_request_candidate as language

VERSION='active-review-request-feedback-1.4.0'
POLICY_VERSION='review-appearance-heuristics-1.1.0'
POLICY=dict(version=POLICY_VERSION,
    basis='Project owner comprehensive reviewer specification, 28 November 2026, sections 7-10',
    academic_presenter=['formal','smart_casual'],
    flexible_social=['social.cafe_meetup','everyday.casual_outing','everyday.shopping',
                     'social.house_gathering','social.birthday_gathering','leisure.cinema_outing','social.date'],
    sensitive=['professional.job_interview','ceremony.wedding'],
    mixed_styles='known_contrast_not_missing_evidence',
    limitations='Appearance conventions only; no dress-code, fit, material, comfort or performance claims',
    human_validated=False)


def _known(n,g,field,refs):
    value=g.get(field);values=value.get('values') if isinstance(value,dict) else [value]
    if value is None or value=='unknown':return False
    ref=refs.get(f'item{n}.{field}',{})
    return (ref.get('state')=='confirmed' and ref.get('garment_ids')==[g['id']] and ref.get('value')==values
            and (not isinstance(value,dict) or value.get('state')=='observed'))


def _name(g):return g['category'].replace('_',' ')


def _styles(rows):
    return '; '.join('the '+_name(g)+(' have ' if g['category'] in ('shorts','trousers','jeans','socks') else ' has ')+', '.join(s.replace('_',' ') for s in g['style']['values'])+' styling' for _,g in rows)


def _occasion(event,inventory,refs):
    context=event['context'];role=event['role']
    rows=[(n,g) for n,g in enumerate(inventory,1) if g['role'] in ('upper','lower','one_piece','outerwear')
          and _known(n,g,'category',refs) and _known(n,g,'role',refs) and _known(n,g,'style',refs) and g['style']['values']]
    result=dict(dimension='occasion',state='unresolved',text='',garment_ids=[g['id'] for _,g in rows],
        evidence_refs=[f'item{n}.{field}' for n,_ in rows for field in ('category','role','style')],
        rule='reviewer_context_convention_not_eligibility',appearance_only=True,venue_compliance=False,
        policy_sha256=language.digest(POLICY))
    if not rows:return None
    complete=len(rows)==sum(g['role'] in ('upper','lower','one_piece','outerwear') for g in inventory) and not any(g['role']=='unknown' for g in inventory)
    if context=='academic.presentation':
        if role not in ('presenter','attendee'):return None
        professional=[(n,g) for n,g in rows if set(g['style']['values']) & set(POLICY['academic_presenter'])]
        relaxed=[(n,g) for n,g in rows if set(g['style']['values']) & {'sporty','casual','streetwear'} and not set(g['style']['values']) & set(POLICY['academic_presenter'])]
        if professional and relaxed:
            def verb(group,singular,plural):return plural if len(group)>1 or group[0][1]['category'] in ('shorts','trousers','jeans','socks') else singular
            result.update(state='mixed',text='The '+', '.join(_name(g) for _,g in professional)+' '+verb(professional,'supports','support')+' a professional appearance, while the '+', '.join(_name(g) for _,g in relaxed)+' '+verb(relaxed,'gives','give')+' it a more relaxed direction. For a presentation, that contrast is worth considering; no institutional dress code has been established.')
        elif professional:
            result.update(state='positive' if complete and len(professional)==len(rows) else 'partial',text='The formal or smart-casual styling is a reasonable professional appearance choice for '+('giving' if role=='presenter' else 'attending')+' a presentation. This does not establish any institution-specific requirement.')
        else:
            result.update(state='context_dependent',text=_styles(rows).capitalize()+'. These labels give the outfit a relaxed direction; whether that is appropriate for this presentation depends on its actual expectations.')
    elif context in POLICY['flexible_social'] or event.get('activity_class')=='social_activity':
        result.update(state='context_dependent',text=_styles(rows).capitalize()+'. A cafe visit or social outing does not by itself require every piece to be casual. The combination can be an intentional appearance choice; the tone of your actual plans still matters.' if context=='social.cafe_meetup' else _styles(rows).capitalize()+'. This occasion permits a context-dependent appearance discussion; an event name alone does not establish a required style.')
    elif context in POLICY['sensitive']:
        if context=='professional.job_interview' and role not in ('candidate','interviewer'):return None
        result.update(state='context_dependent',text=_styles(rows).capitalize()+'. These confirmed style labels can describe your appearance, but the actual '+('employer' if context=='professional.job_interview' else 'event')+' expectations remain unverified. Check any requirement you were actually given.')
    elif context=='review.academic_activity':
        result.update(state='context_dependent',text=_styles(rows).capitalize()+'. Your stated educational activity is understood. These are appearance observations; no presentation-specific style or institutional clothing requirement has been established.')
    elif event.get('activity_class')=='athletic_activity' and role=='spectator':
        result.update(state='context_dependent',text='You are watching rather than playing. There is no basis to require an athletic outfit from that role alone. '+_styles(rows).capitalize()+'.')
    else:return None
    if not complete:result['text']+=' This covers only the pieces with confirmed styles.'
    return result


def _evaluate(assessment,inventory,refs,data):
    request=assessment['request'];kinds={r['kind'] for r in request['intents'] if r['covered']}
    focus=set()
    if kinds & {'general_appearance','coordination_improvement','occasion_appearance'} or 'improvement' in kinds and 'style_transformation' not in kinds:focus.add('general')
    for kind,dimension in [('colour_coordination','colour'),('style_relationship','style'),('pattern_relationship','pattern'),('occasion_appearance','occasion'),('style_transformation','style')]:
        if kind in kinds:focus.add(dimension)
    # Coordination/professional are review aims, not stored style enum values.
    # The historical style reader receives only actual canonical style targets.
    scoped=deepcopy(assessment)
    scoped['request']['appearance_targets']=[t for t in request.get('appearance_targets',[]) if t.get('style') and not t.get('query')]
    value=deepcopy(parent.evaluate(scoped,inventory,refs,data,requested_dimensions=focus))
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    dimensions=value['dimensions'];events=request['occasions']
    for target in request.get('appearance_targets',[]):
        if target.get('style'):continue
        dimension='pattern' if target.get('kind')=='pattern' else 'general'
        value['dimensions'].append(dict(dimension='appearance_target',state='recorded_goal',text='Your goal is a '+target['direction']+' '+target['value']+' appearance. This is an appearance direction, not an additional clothing requirement.',garment_ids=[],evidence_refs=[],source=deepcopy(target['source']),rule='source_bound_review_direction',mandatory=False))
    if not events and 'occasion_appearance' not in kinds:dimensions[:]=[r for r in dimensions if r['dimension']!='occasion']
    if len(inventory)==1 and kinds & {'general_appearance','improvement'}:
        g=inventory[0]
        if _known(1,g,'category',refs):
            text='Only the '+_name(g)+' is recorded, so other unrecorded clothing is outside this review.'
            if _known(1,g,'style',refs):text+=' It has '+', '.join(g['style']['values'])+' styling.'
            dimensions.append(dict(dimension='recorded_scope',state='partial',text=text,garment_ids=[g['id']],evidence_refs=['item1.category']+(['item1.style'] if _known(1,g,'style',refs) else []),rule='one_recorded_member_not_missing_garment_inference'))
    if data.get('layers') or 'layering_relationship' in kinds:
        by_id={g['id']:(n,g) for n,g in enumerate(inventory,1)}
        layers=[l for l in data.get('layers',[]) if l.get('wearer_confirmed') is True and l['over'] in by_id and l['under'] in by_id and l['over']!=l['under']]
        for layer in layers:
            over=by_id[layer['over']];under=by_id[layer['under']]
            if not all(_known(n,g,'category',refs) for n,g in (over,under)):continue
            dimensions.append(dict(dimension='layering',state='recorded',text='The '+_name(over[1])+' is recorded as worn over the '+_name(under[1])+'.',garment_ids=[layer['over'],layer['under']],evidence_refs=[f'item{n}.category' for n,g in (over,under)],rule='explicit_wearer_layer_order',source='authenticated_layer_confirmation'))
        if not layers and 'layering_relationship' in kinds:
            dimensions.append(dict(dimension='layering',state='unresolved',text='No wearing-over order is confirmed. Confirm the layer order if you want it assessed; it has not been inferred from the garment categories.',garment_ids=[],evidence_refs=[],rule='unconfirmed_layer_order'))
    if events and not any(e.get('interpretation_uncertain') for e in events) and not any(r['source']['field']=='occasion' or 'event meanings' in r['reason'] for r in request['unresolved']):
        changed=_occasion(events[-1]['interpretation'],inventory,refs)
        if changed:
            dimensions[:]=[r for r in dimensions if r['dimension']!='occasion'];dimensions.insert(0,changed)
            value['advice']=[a for a in value['advice'] if a.get('dimension')!='occasion']
    for row in dimensions:
        members=[(n,g) for n,g in enumerate(inventory,1) if g['id'] in row['garment_ids']]
        if row['dimension']=='style' and row['state']=='mixed' and len(members)>=2:
            row['text']=_styles(members).capitalize()+'. This is a noticeable style contrast, which may be intentional rather than a mistake.'
        elif row['dimension']=='colour' and row['state']=='positive':
            colours=sorted({c for _,g in members for c in g['colours']['values']})
            if set(colours)=={'black','white'}:
                row['text']='Black and white work well together for a clean, coordinated look.'
                if not row.get('complete',True):row['text']+=' Other pieces have unconfirmed colours, so this is a partial comparison.'
        elif row['dimension']=='requirements':
            source=next((r for r in assessment['requirements'] if r['identity_sha256']==row.get('requirement_identity')),None)
            if source and not source['optional'] and source['truth'] is False and source['quantifier']=='none' and len(source['predicates'])==1 and source['predicates'][0].get('attribute')=='category':
                targets=set(source['predicates'][0]['values']);matching=[g for n,g in enumerate(inventory,1) if g['category'] in targets and _known(n,g,'category',refs)]
                if matching:row['text']='Your outfit contains '+', '.join(dict.fromkeys(_name(g) for g in matching))+', which conflicts with your request.'
    conflicts=[r for r in assessment['requirements'] if not r['optional'] and r['truth'] is False]
    unknown=[r for r in assessment['requirements'] if not r['optional'] and r['truth'] is None]
    if conflicts or unknown or request['unresolved']:return value
    occasion=next((r for r in dimensions if r['dimension']=='occasion'),None)
    mixed=[r for r in dimensions if r['state']=='mixed']
    positives=[r for r in dimensions if r['state']=='positive' and r['dimension']!='requirements']
    canonical_direction=any(t.get('style') for t in request.get('appearance_targets',[]))
    if canonical_direction:pass  # The explicit relative aim outranks generic praise.
    elif occasion and occasion['state']=='positive':value['overall']='This is a reasonable appearance choice for your stated occasion'
    elif occasion and occasion['state'] in ('mixed','context_dependent'):
        value['overall']='The occasion match depends on the appearance you want and the actual expectations'
    elif any(r['dimension']=='style' for r in mixed):value['overall']='These pieces create a noticeable style contrast; that can be intentional'
    elif mixed:value['overall']='These colours create a stronger contrast; that can be intentional'
    elif positives and not occasion:value['overall']='The recorded details support a coordinated appearance'
    elif any(r['dimension']=='recorded_scope' for r in dimensions):value['overall']='A partial review of the one recorded garment'
    changed_context=occasion and occasion.get('rule')=='reviewer_context_convention_not_eligibility'
    if changed_context or mixed:
        if not canonical_direction:value['improvement']='Keep the contrast if it is intentional. No clothing change is required by the information provided.'
        # Attribute labels are not exclusive types. Do not treat a known mix
        # as a missing detail or force a change without an explicit goal.
        if not any(not r['optional'] for r in assessment['requirements']) and ('improvement' in kinds and not canonical_direction or any(t.get('style')=='formal' and t.get('direction')=='more' for t in request.get('appearance_targets',[]))):
            rows=[(n,g) for n,g in enumerate(inventory,1) if _known(n,g,'style',refs) and g['style']['values']]
            formal=[(n,g) for n,g in rows if 'formal' in g['style']['values']]
            relaxed=[(n,g) for n,g in rows if 'sporty' in g['style']['values'] and 'formal' not in g['style']['values']]
            if formal and relaxed:
                value['improvement']='For a more consistent appearance, decide whether to keep the formal direction of the '+', '.join(_name(g) for _,g in formal)+' or the sporty direction of the '+', '.join(_name(g) for _,g in relaxed)+'. A counterpart with a similar style is only a hypothetical option; no available replacement has been verified.'
                if any(t.get('style')=='formal' and t.get('direction')=='more' for t in request.get('appearance_targets',[])):
                    value['improvement']='Keep the formal '+', '.join(_name(g) for _,g in formal)+' as a starting point. For a more formal appearance, reconsider the sporty '+', '.join(_name(g) for _,g in relaxed)+'. A counterpart with a formal or smart-casual style is a hypothetical option, not a verified wardrobe item or guarantee of occasion compliance.'
                value['advice']=[dict(text=value['improvement'],reason='Explicit improvement goal and confirmed formal/sporty contrast',dimension='style',garment_ids=[g['id'] for _,g in rows],evidence_refs=[f'item{n}.style' for n,_ in rows],hypothetical=True,verified_alternative=False)]
    return value


def _bind(selectors,inventory,refs,attributes=()):
    """Reference resolution only; palette membership is not primary-colour proof."""
    selected=[]
    for selector in selectors:
        matches=[];uncertain=False
        for n,g in enumerate(inventory,1):
            field='category' if selector.get('category') else 'role'
            if not _known(n,g,field,refs):uncertain=True;continue
            if g[field]!=(selector.get('category') or selector['role']):continue
            okay=True
            for attribute in (*attributes,*selector.get('reference_attributes',[])):
                if attribute['attribute']=='category' and selector.get('category'):continue  # The exact reference already bound this noun.
                field={'primary_colour':'colours'}.get(attribute['attribute'],attribute['attribute'])
                if field not in ('colours','style','pattern') or not _known(n,g,field,refs):uncertain=True;okay=False;break
                if attribute['value'] not in g[field]['values']:okay=False
            if okay:matches.append((n,g))
        if not matches or uncertain or len(matches)>1 and not selector.get('plural'):
            return [],'The requested garment reference is missing, uncertain or not unique. Identify the intended piece before relying on this comparison.'
        selected.extend(matches)
    return list({g['id']:(n,g) for n,g in selected}.values()),None


def evaluate(assessment,inventory,refs,data,*,reference_binder=None):
    bind=reference_binder or _bind
    value=_evaluate(assessment,inventory,refs,data);request=assessment['request']
    errors=[]
    mapping={'colour_coordination':'colour','style_relationship':'style','pattern_relationship':'pattern','layering_relationship':'layering'}
    for scope in request.get('comparison_scopes',[]):
        if scope['kind']!='selected_members':continue
        selected,error=bind(scope['selectors'],inventory,refs)
        dimensions={mapping[k] for k in scope['kinds'] if k in mapping}
        if set(scope['kinds']) & {'general_appearance','improvement','coordination_improvement'}:dimensions|={'colour','style','pattern','recorded_scope'}
        value['dimensions']=[r for r in value['dimensions'] if r['dimension'] not in dimensions]
        if error:
            errors.append(dict(text=error,source=scope['source']))
            for dimension in sorted(dimensions):value['dimensions'].append(dict(dimension=dimension,state='unresolved',text=error,garment_ids=[],evidence_refs=[],rule='source_member_reference_unresolved',source=scope['source']))
            continue
        subrefs={};aliases={}
        for index,(original,g) in enumerate(selected,1):
            aliases[f'item{index}']=f'item{original}'
            for key,ref in refs.items():
                if key.startswith(f'item{original}.'):subrefs[f'item{index}.'+key.split('.',1)[1]]=deepcopy(ref)
        scoped=deepcopy(assessment);scoped['request']['intents']=[dict(kind=k,covered=True,source=scope['source']) for k in scope['kinds']]
        comparison=_evaluate(scoped,[g for n,g in selected],subrefs,data)
        for row in comparison['dimensions']:
            if row['dimension'] not in dimensions:continue
            row['evidence_refs']=[aliases.get(ref.split('.',1)[0],ref.split('.',1)[0])+'.'+ref.split('.',1)[1] for ref in row['evidence_refs']]
            row['comparison_scope']=deepcopy(scope);row['text']=row['text'].replace('is recorded, so other unrecorded clothing is outside this review','is in this requested comparison; other clothing is outside that scope')
            value['dimensions'].append(row)
    bindings=[];protected=set()
    for restriction in request.get('restrictions',[]):
        selected,error=bind(restriction['selectors'],inventory,refs,restriction.get('reference_attributes',[])) if restriction['state']!='unresolved' else ([], 'Clarify the garment and the changes you want to forbid.')
        row=dict(source=restriction['source'],kind=restriction['kind'],state='unresolved' if error else 'bound',garment_ids=[g['id'] for n,g in selected],evidence_refs=[f'item{n}.category' for n,g in selected])
        bindings.append(row)
        if error:errors.append(dict(text=error,source=restriction['source']))
        else:protected.update(row['garment_ids'])
    value['restriction_bindings']=bindings
    if protected:
        before=value['advice'];value['advice']=[r for r in before if not protected.intersection(r.get('garment_ids',[]))]
        if value['advice']!=before:value['improvement']='Your request to keep the identified garment unchanged takes priority over optional styling suggestions. No specific change to the other pieces is justified by the available evidence.'
        value['dimensions'].append(dict(dimension='preservation',state='recorded',text='Your request to keep the identified garment unchanged is retained. Styling suggestions do not override it.',garment_ids=sorted(protected),evidence_refs=sorted({r for b in bindings for r in b['evidence_refs']}),rule='explicit_keep_restriction',sources=[b['source'] for b in bindings]))
    conflict=any(not r['optional'] and r['truth'] is False for r in assessment['requirements'])
    for target in request.get('appearance_targets',[]):
        if not target.get('query'):continue
        scope=target.get('scope',{});selected,error=bind(scope['selectors'],inventory,refs) if scope.get('kind')=='members' else (list(enumerate(inventory,1)),None)
        known=[(n,g) for n,g in selected if _known(n,g,'style',refs)]
        complete=bool(selected) and len(known)==len(selected) and error is None
        aligned=complete and all(target['style'] in g['style']['values'] for n,g in known)
        text=('The confirmed style labels support the '+target['style'].replace('_',' ')+' appearance you asked about.' if aligned else
              'The recorded style labels differ from the '+target['style'].replace('_',' ')+' appearance you asked about; this is a style observation, not a mandatory clothing failure.' if complete else
              'Some relevant styles are not confirmed, so the '+target['style'].replace('_',' ')+' appearance question remains open.')
        value['dimensions'].append(dict(dimension='appearance_target',state='positive' if aligned else 'mixed' if complete else 'unresolved',text=text,source=target['source'],garment_ids=[g['id'] for n,g in known],evidence_refs=[f'item{n}.style' for n,g in known],rule='source_bound_style_question_not_requirement',mandatory=False))
        if not conflict and not request['unresolved'] and not any(not r['optional'] and r['truth'] is None for r in assessment['requirements']):value['overall']=text
    if errors:
        value['clarifications'].extend(errors)
        if not conflict:
            value['overall']='A partial review; the requested garment scope needs clarification'
            value['improvement']=' '.join(dict.fromkeys(e['text'] for e in errors))
    elif any(r['state']=='mixed' and r['dimension']=='style' for r in value['dimensions']) and not conflict and not request['unresolved'] and not request.get('appearance_targets'):
        value['overall']='The selected pieces create a noticeable style contrast; that can be intentional'
    return value


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    from . import review_request_consolidated,review_requirement_source
    return review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or review_request_consolidated,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=parent.CompiledReviewClause,requirement_reader=review_requirement_source)
