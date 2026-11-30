"""E6: scoped deterministic, provisional interpretations for Quick Preview only.

No aesthetic oracle, NLP, model, policy admission or wardrobe access. E3/E4 and
their original decisions remain intact. Every relationship binds exact premises.
"""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

VERSION='quick-outfit-relationships-e6-0.1.0'
RULES={
    'colour':'Confirmed shared hues may connect pieces relative to an explicit coordination goal. Differences are not faults; deliberate differences need an explicit goal. No dominance, measured contrast or harmony is inferred.',
    'style':'Reuse E3 continuity/intentional-mixing rationale as a provisional interpretation of saved labels, not construction, appearance measurement or mandatory admission.',
    'occasion':'No activity-specific prompt in generic context feedback. Manual activity use binds the exact current occasion text and permits only a limited appearance interpretation, not a verdict on the whole event. No event, physical suitability or safety verdict.',
    'guidance':'Reuse D4 procedural principles: prioritize an independently established conflict; clarify relevant missing information or an explicit requested relationship not established by the labels. No owned alternative, mixed-style penalty, forced criticism or new compliance policy.',
}
DEFAULT_OPTIONS=dict(intentional_colour_difference=False,occasion_use='unspecified',occasion_use_source=None,footwear_outside_review=False)


def digest(value):return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def join(values):
    values=list(values)
    return values[0] if len(values)==1 else ', '.join(values[:-1])+' and '+values[-1] if values else ''
def words(value):return value.replace('_',' ').replace('t shirt','T-shirt')


def feedback(case,candidate,options=None,*,independent_fixture=None):
    """Pure renderer of an already E4-validated example and its exact E3 result.

    independent_fixture is an offline regression control, NOT an HTTP input or a
    way to attest new wearer declarations. It independently rereads D4's frozen
    sources and requires exact request/inventory/fact agreement.
    """
    options={**DEFAULT_OPTIONS,**(options or {})}
    if set(options)!=set(DEFAULT_OPTIONS) or options['occasion_use'] not in ('unspecified','informal_physical_activity'):
        raise ValueError('Unsupported quick-preview annotation')
    if any(type(options[k]) is not bool for k in ('intentional_colour_difference','footwear_outside_review')):
        raise ValueError('Manual confirmations must be explicit booleans')
    if options['occasion_use']=='informal_physical_activity':
        if not case['occasion_text'] or case['occasion_text'].strip().casefold() in ('unknown','not known'):
            raise ValueError('Enter the actual occasion before confirming its use')
        if not isinstance(options['occasion_use_source'],str) or options['occasion_use_source']!=case['occasion_text']:
            raise ValueError('Confirm activity use again for the exact current occasion text; refresh an older pilot page first')
    elif options['occasion_use_source'] is not None:raise ValueError('Clear the old activity confirmation when occasion use is unspecified')
    if digest(case)!=candidate['source_sha256']:raise ValueError('Quick feedback must bind the exact original E4 example')
    refs=deepcopy({**candidate['confirmed_facts'],**candidate['unconfirmed_details']})
    garments=case['garments'];aliases={g['id']:'item'+str(n) for n,g in enumerate(garments,1)}
    if len(aliases)!=len(garments):raise ValueError('Duplicate garment identity')
    for g in garments:
        for field in ('category','role','colours','pattern','style'):
            raw=g[field];state=('unknown' if raw=='unknown' else 'confirmed') if isinstance(raw,str) else ('confirmed' if raw['state']=='observed' else raw['state'])
            values=([] if raw=='unknown' else [raw]) if isinstance(raw,str) else raw['values']
            entry=refs.get(aliases[g['id']]+'.'+field,{})
            if (entry.get('state'),entry.get('value'),entry.get('garment_ids'))!=(state,values,[g['id']]):raise ValueError('Changed or cross-garment evidence')
    def key(g,field):return aliases[g['id']]+'.'+field
    def values(g,field):
        entry=refs[key(g,field)]
        return entry['value'] if entry['state']=='confirmed' else []
    names={g['id']:words(g['category']) if g['category']!='unknown' else words(g['role'])+' garment (type unknown)' for g in garments}
    counts={name:list(names.values()).count(name) for name in names.values()}
    names={id:name+(' ['+id+']' if counts[name]>1 else '') for id,name in names.items()}
    def members(ids):return join('the '+names[id] for id in ids)
    goals={g['criterion']:g for g in case['goals']}
    for criterion,goal in goals.items():refs['goal.'+criterion]=dict(kind='explicit_goal',value=deepcopy(goal),garment_ids=goal['scope'],source=goal['source_ref'])
    refs['context.occasion']=dict(kind='wearer_stated_context',value=case['occasion_text'],garment_ids=[],source='Original E4 wearer statement')
    refs['context.requirements']=dict(kind='unverified_stated_requirements',value=case['known_requirements'],garment_ids=[],source='Original E4 wearer statement')
    refs['preview.annotations']=dict(kind='manual_preview_annotation',value=deepcopy(options),garment_ids=[],source='Optional Quick Preview controls; defaults establish no new facts')
    sections=[];relationships=[]
    def section(id,title,status,text,basis):
        basis=sorted(set(basis))
        sections.append(dict(id=id,title=title,status=status,text=text,evidence_ids=basis,
            garment_ids=list(dict.fromkeys(g for ref in basis for g in refs[ref]['garment_ids']))))
    def relation(kind,value,rows):
        basis=[key(g,kind) for g in rows]
        relationships.append(dict(kind=kind,value=value,garment_ids=[g['id'] for g in rows],evidence_ids=basis,
            premises={ref:deepcopy(refs[ref]) for ref in basis},interpretation='Confirmed relationship only; not proof of aesthetic quality'))
    def goal_info(criterion):
        goal=goals.get(criterion)
        scope=set(goal['scope']) if goal else {g['id'] for g in garments}
        return goal,[g for g in garments if g['id'] in scope]
    palette,colour_items=goal_info('palette_goal_cohesion');style,style_items=goal_info('style_goal_relationship')
    if options['intentional_colour_difference'] and (not palette or palette['direction']!='coordination'):
        raise ValueError('Intentional colour difference needs an explicit, unambiguous colour goal')
    colour_groups=defaultdict(list)
    for g in colour_items:
        for value in values(g,'colours'):
            if value!='multicoloured':colour_groups[value].append(g)
    colour_basis=[key(g,f) for g in colour_items for f in ('category','role','colours')]
    if palette:colour_basis.append('goal.palette_goal_cohesion')
    colour_basis.append('preview.annotations')
    repeats={v:rows for v,rows in sorted(colour_groups.items()) if len(rows)>1}
    missing_colours=[g for g in colour_items if not values(g,'colours') or 'multicoloured' in values(g,'colours')]
    known_colours=[g for g in colour_items if g not in missing_colours]
    for value,rows in repeats.items():relation('colours',value,rows)
    descriptions=[value.capitalize()+' is shared by '+members([g['id'] for g in rows])+'.' for value,rows in list(repeats.items())[:2]]
    distinct=[(v,rows) for v,rows in sorted(colour_groups.items()) if v not in repeats]
    descriptions += [v.capitalize()+' is also recorded in '+members([g['id'] for g in rows])+'.' for v,rows in distinct[:2]] if repeats else []
    if not palette:
        text=' '.join(descriptions)+' No explicit colour goal was selected, so no colour change or aesthetic verdict is inferred.';state='not_requested'
    elif palette['direction'] in ('ambiguous','out_of_scope') or palette.get('unresolved_modifiers'):
        text='Clarify your colour goal before judging coordination or intentional contrast. Confirmed colour relationships remain available in the evidence.';state='unresolved'
    elif len(known_colours)<2:
        text='There are not enough confirmed garment colours to explain how the pieces relate. Keep uncertain colours as possibilities until they can be confirmed.';state='unresolved'
    else:
        text=' '.join(descriptions)
        if repeats:
            if not options['intentional_colour_difference']:text+=' This repetition gives the pieces a colour link that may support your coordination goal.'
            elif len({tuple(sorted(values(g,'colours'))) for g in known_colours})>1:text+=' The recorded palettes also differ, which may support your intended colour variation; contrast strength and balance have not been measured.'
            else:text+=' The recorded palettes are the same across these pieces, so they do not establish a difference between the garments.'
        else:
            text='The confirmed colours differ ('+join(sorted(colour_groups))+'). '
            text+=('Because you explicitly intend colour differences, this may support that direction; contrast strength and balance have not been measured.' if options['intentional_colour_difference'] else 'Different colours may still work together; their difference alone is not a reason to change the outfit.')
        if missing_colours:text+=' Colour information for '+members([g['id'] for g in missing_colours])+' is incomplete, so this is only a partial interpretation.'
        state='provisional_partial' if missing_colours else 'provisional'
    colour_tension=bool(palette and palette['direction']=='coordination' and not palette.get('unresolved_modifiers') and options['intentional_colour_difference']
        and len(known_colours)==len(colour_items) and len(known_colours)>=2 and len({tuple(sorted(values(g,'colours'))) for g in known_colours})==1)
    if colour_tension:state='possible_goal_tension'
    section('colour','Colour coordination',state,text.strip(),colour_basis)

    style_basis=[key(g,f) for g in style_items for f in ('category','role','style')]
    if style:style_basis.append('goal.style_goal_relationship')
    style_sets=[set(values(g,'style')) for g in style_items]
    common=set.intersection(*style_sets) if style_sets else set()
    all_styles=set.union(*style_sets) if style_sets else set()
    for value in sorted(all_styles):
        rows=[g for g in style_items if value in values(g,'style')]
        if len(rows)>1:relation('style',value,rows)
    if not style:state='not_requested';text='No explicit style goal was selected. Different saved styles are not automatically an outfit problem.'
    elif style['direction'] in ('ambiguous','out_of_scope') or style.get('unresolved_modifiers'):state='unresolved';text='Clarify whether you want style continuity or an intentional mix before judging the recorded styles.'
    elif any(not s for s in style_sets):state='unresolved';text='Some saved style labels are unknown or uncertain. Confirm those labels if possible before judging the whole outfit\'s style direction.'
    elif style['direction']=='continuity':
        state='provisional'
        text=(members([g['id'] for g in style_items]).capitalize()+' share the recorded '+join(words(v) for v in sorted(common))+' style. That gives the outfit a common appearance direction which may support your stated continuity goal.' if common else
            'The recorded style directions differ ('+join(words(v) for v in sorted(all_styles))+'). A single shared direction is not established; this can still be an intentional mix rather than a defect.')
    else:
        state='provisional'
        text=('The saved styles differ across the pieces ('+join(words(v) for v in sorted(all_styles))+'). With your explicit intentional-mixing goal, that difference may be part of the intended look rather than an incompatibility.' if len({tuple(sorted(s)) for s in style_sets})>1 else
            'The recorded style labels are the same across these pieces, so they do not yet establish the style difference you intended. No replacement is inferred.')
    style_tension=bool(style and not style.get('unresolved_modifiers') and style_sets and all(style_sets) and (
        style['direction']=='continuity' and not common or
        style['direction']=='intentional_contrast' and len({tuple(sorted(s)) for s in style_sets})==1))
    if style_tension:
        state='possible_goal_tension'
        text+=' The relationship you requested is not established by these labels; this is a goal question, not a finding that the outfit looks bad.'
    section('style','Style',state,text,style_basis)

    independent_advice=[]
    if independent_fixture is not None:
        # Frozen controls only: never attest manually entered live requirements.
        if case.get('source_class')!='frozen_control':raise ValueError('Frozen requirement controls cannot attest real examples')
        from .store import engine
        foundation=engine().e3.foundation;c=foundation.evidence(independent_fixture)
        if case['actual_goal_text']!=c['occasion']['original_text'] or [g['id'] for g in garments]!=[g['id'] for g in c['inventory']]:raise ValueError('Independent requirement source mismatch')
        for ref,premise in refs.items():
            if premise.get('kind')!='visual':continue
            original=c['references'].get(ref,{})
            if any(premise.get(k)!=original.get(k) for k in ('state','value','garment_ids')):raise ValueError('Independent requirement garment facts changed')
        independent_advice=foundation.select_grounded_advice(independent_fixture)['selected_advice']
        refs['independent.requirements']=dict(kind='independently_reconstructed_frozen_control',value=c['requirements'],garment_ids=[g['id'] for g in garments],source=independent_fixture)
    conflict=any(a['kind']=='check_explicit_requirements' for a in independent_advice)
    occasion=case['occasion_text'];has_occasion=bool(occasion and occasion.strip().casefold() not in ('unknown','not known'))
    context_basis=['context.occasion','context.requirements','preview.annotations']+[key(g,f) for g in garments for f in ('category','role','style')]
    clothes=[g for g in garments if g['role'] not in ('footwear','hosiery')]
    roles={g['role'] for g in clothes};complete=('one_piece' in roles or {'upper','lower'}<=roles) and 'unknown' not in roles
    sporty=bool(clothes) and all(values(g,'style')==['sporty'] and g['category']!='unknown' for g in clothes)
    if options['occasion_use']!='unspecified' and not has_occasion:raise ValueError('Enter the actual occasion before confirming its use')
    if conflict:
        text='An independently established explicit requirement conflicts with the recorded appearance. This takes priority over any common-use interpretation. '+join(a['why'] for a in independent_advice if a['kind']=='check_explicit_requirements')
        state='verified_requirement_conflict';context_basis.append('independent.requirements')
    elif not has_occasion:text='The occasion is not established. No dress code or activity is assumed.';state='not_supplied'
    elif case['known_requirements']:
        text='Your stated occasion is “'+occasion+'”. Its recorded requirements have not been independently checked here. Confirm those requirements before treating any appearance interpretation as suitable for the event.';state='requirements_unverified'
    elif options['occasion_use']=='informal_physical_activity' and complete and sporty:
        text='For the informal physical activity you explicitly confirmed, '+members([g['id'] for g in clothes])+' have a consistent recorded sporty direction. For that declared use, this is a plausible appearance choice, not a verdict on the whole stated occasion. Event requirements, physical suitability and footwear function have not been verified.';state='conditional_common_use'
    elif options['occasion_use']=='informal_physical_activity':
        text='You confirmed an informal physical activity. These records do not establish a complete sporty appearance; confirm the relevant clothing and styles before extending the review. This is not evidence that the outfit is unsuitable.';state='unresolved'
    else:
        text='For “'+occasion+'”, the recorded colour and style relationships do not establish event suitability. If there are dress or participant-role requirements, confirm the actual ones before deciding whether the outfit is appropriate. No dress code is assumed.';state='context_unverified'
    section('occasion','Occasion',state,text,context_basis)

    feet=[g for g in garments if g['category']=='footwear' and g['role']=='footwear']
    if feet and options['footwear_outside_review']:raise ValueError('Footwear is listed in the inventory; remove the exclusion or correct the inventory explicitly')
    actions=[];action_basis=[]
    if conflict:
        actions.extend(a['text'] for a in independent_advice if a['kind']=='check_explicit_requirements');action_basis.append('independent.requirements')
    elif case['known_requirements']:
        actions.append('Check the actual stated requirements before deciding whether any clothing needs changing.');action_basis.append('context.requirements')
    if not conflict and (style_tension or colour_tension):
        goals_to_check=[]
        if style_tension:
            goals_to_check.append('style continuity goal' if style['direction']=='continuity' else 'intended style difference')
            action_basis+=style_basis
        if colour_tension:goals_to_check.append('intended colour difference');action_basis+=colour_basis
        actions.append('Clarify your '+join(goals_to_check)+' before deciding whether any clothing needs changing. No specific replacement has been verified.')
    missing=[]
    for g in garments:
        fields=[]
        for field,needed in [('colours',bool(palette)),('style',bool(style) or options['occasion_use']!='unspecified')]:
            if needed and (not values(g,field) or field=='colours' and 'multicoloured' in values(g,field)):
                fields.append('named colours' if field=='colours' else 'saved style');action_basis.extend(key(g,f) for f in ('category','role',field))
        if fields:missing.append(join(fields)+' for the '+names[g['id']])
    if missing:actions.append('Confirm '+join(missing)+' only if you can establish them; otherwise keep them Unknown. Alternative values remain possibilities, not facts.')
    if has_occasion and not feet and not options['footwear_outside_review']:
        actions.append('Footwear is not confirmed in this review. Confirm it if you want the complete outfit assessed, or explicitly keep footwear outside the review.');action_basis+=['context.occasion','preview.annotations']+[key(g,f) for g in garments for f in ('category','role')]
    has_actions=bool(actions)
    if not actions:
        actions=['No specific clothing change is justified by the available evidence.']
        action_basis=list(refs)
    section('improvements','Possible improvements','clarification_or_requirement_check' if has_actions else 'no_change_justified',' '.join(actions),action_basis)
    root=Path(__file__).resolve().parents[4]
    policy_files=['backend/scripts/outfit_review_goal_evaluation.py','backend/scripts/outfit_review_separated_feedback.py',
        'backend/app/application/outfit_review/requirement_coverage.py']
    return dict(version=VERSION,source_sha256=candidate['source_sha256'],source_class=case['source_class'],
        human_validated=False,human_validation_credit=0,production_activation=False,scores=None,
        sections=sections,relationships=relationships,unknowns=deepcopy(candidate['unconfirmed_details']),
        source_references=refs,rule_basis=dict(version=VERSION,sha256=digest(RULES),rules=deepcopy(RULES),
            implementation_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
            reused_sources={p:sha256((root/p).read_bytes()).hexdigest() for p in policy_files},
            approval='E6 development Quick Preview only; no formal validation or production approval'),
        independent_control=independent_fixture,
        limitations=['These are provisional goal-dependent interpretations, not proven attractiveness or measured colour harmony.',
            'Saved labels establish no material, fit, comfort, weather suitability or performance.',
            'No replacement garment, verified venue compliance or new requirement is inferred.']+
            (['Footwear is explicitly outside this review; the complete outfit is not assessed.'] if options['footwear_outside_review'] else []))
