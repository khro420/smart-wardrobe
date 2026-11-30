"""E3 offline research only. No routes, model, wardrobe query or score producer.

Goal annotations are explicit hypothetical test inputs, not inferred preferences
or authenticated user requests. Candidate rules have NOT been human validated.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from typing import Literal

from pydantic import Field
import outfit_review_separated_feedback as foundation
from app.application.outfit_review.contract import Frozen, COLOURS

VERSION='outfit-review-goal-research-0.1.0'
RULE_VERSION='recorded-goal-relationship-candidates-0.1.0'
BANK=Path(__file__).parents[1]/'tests/fixtures/outfit_review_e3_sources.v01.json'
CARDS={'palette_goal_cohesion':'CARD_PALETTE_v0.1.0.txt','style_goal_relationship':'CARD_STYLE_v0.1.0.txt'}
RULES={
    'palette':'Generic colour coordination cannot be established by repetition/difference alone. An explicitly requested named-colour repetition can be compared, without asserting harmony.',
    'continuity':'Identical singleton saved style labels plausibly support an explicit continuity goal; mixed labels alone are not a fault.',
    'contrast':'Disjoint confirmed style labels plausibly support explicitly intentional recorded-style contrast; this is not a visual attractiveness judgment.',
}


class ResearchGoal(Frozen):
    criterion: Literal['palette_goal_cohesion','style_goal_relationship']
    direction: Literal['coordination','continuity','intentional_contrast','ambiguous','out_of_scope']
    scope: tuple[str,...]=Field(min_length=2,max_length=24)
    source_text: str=Field(min_length=1,max_length=600)
    source_ref: str=Field(min_length=1,max_length=200)
    origin: Literal['hypothetical_test_overlay','hypothetical_package_exercise']
    named_repetition_colour: str|None=None
    repetition_members: tuple[str,...]=()
    unresolved_modifiers: tuple[str,...]=()


def _digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def _test_text(criterion,direction,scope,colour=None,members=()):
    return ('Hypothetical research selection: '+criterion+' / '+direction+
        '; scope='+','.join(scope)+
        ('; requested repeated colour='+colour+' on '+','.join(members) if colour is not None else '')+'.')


def research_goal(criterion,direction,scope,*,colour=None,members=(),unresolved_modifiers=()):
    """Controlled research choice, not a natural-language parser/user attestation."""
    return ResearchGoal.model_validate_json(json.dumps(dict(criterion=criterion,direction=direction,scope=list(scope),
        source_text=_test_text(criterion,direction,scope,colour,members),source_ref='E3/controlled_hypothetical_selection',
        origin='hypothetical_test_overlay',named_repetition_colour=colour,repetition_members=list(members),
        unresolved_modifiers=list(unresolved_modifiers))))


def sources():
    bank=json.loads(BANK.read_text(encoding='utf-8'))
    for entry in bank['files'].values():
        if sha256(entry['raw_utf8'].encode()).hexdigest()!=entry['sha256']:raise ValueError('Research source snapshot changed')
    return bank


def _goals(values,items):
    result={};ids={i['id'] for i in items}
    for value in values:
        goal=value if isinstance(value,ResearchGoal) else ResearchGoal.model_validate_json(json.dumps(value))
        if goal.origin=='hypothetical_test_overlay' and goal.source_text!=_test_text(goal.criterion,goal.direction,goal.scope,goal.named_repetition_colour,goal.repetition_members):
            raise ValueError('Research goal text must match the explicit controlled selection; no free-text interpretation is installed')
        if goal.criterion in result:raise ValueError('Conflicting or duplicate criterion goals')
        if len(set(goal.scope))!=len(goal.scope) or not set(goal.scope)<=ids:raise ValueError('Goal scope must bind exact source garments')
        if goal.named_repetition_colour is not None:
            if (goal.criterion!='palette_goal_cohesion' or goal.direction!='coordination'
                or goal.named_repetition_colour not in COLOURS
                or len(goal.repetition_members)<2 or len(set(goal.repetition_members))!=len(goal.repetition_members)
                or not set(goal.repetition_members)<=set(goal.scope)):
                raise ValueError('Named repetition needs an explicit scoped palette goal')
        elif goal.repetition_members:raise ValueError('Repetition members need a named colour')
        result[goal.criterion]=goal
    return result


def _assess(criterion,goal,items,refs,bank):
    card=bank['files'][CARDS[criterion]];used={};missing=[]
    result=dict(criterion_id=criterion,criterion_version='0.1.0',criterion_sha256=card['sha256'],
        rule_version=RULE_VERSION,rule_sha256=_digest(RULES),human_validated=False,
        status='not_requested',explanation='No explicit goal was supplied for this criterion.',
        judgment_scope='Unvalidated research hypothesis about recorded goal relationships, not aesthetic quality.',
        goal=None,garment_ids=[],evidence_refs=[],premises={},missing_information=[])
    def finish(status,text):
        result.update(status=status,explanation=text,evidence_refs=sorted(used),premises=deepcopy(used),missing_information=missing)
        return result
    if goal is None:return result
    result.update(goal=goal.model_dump(mode='json'),garment_ids=list(goal.scope))
    if goal.unresolved_modifiers or goal.direction in ('ambiguous','out_of_scope'):
        missing.append(dict(reason='Goal direction/scope or meaningful modifiers need clarification',details=list(goal.unresolved_modifiers)))
        return finish('unresolved','The supplied hypothetical goal cannot be safely resolved within this criterion.')
    field='colours' if criterion=='palette_goal_cohesion' else 'style'
    facts={}
    for item in items:
        if item['id'] not in goal.scope:continue
        for identity_field in ('category','role'):
            identity_key=item['alias']+'.'+identity_field
            identity=refs.get(identity_key)
            if identity is not None:
                used[identity_key]=identity
                if identity['state']!='confirmed':
                    missing.append(dict(garment_id=item['id'],attribute=identity_field,reason='Reviewed garment scope is not fully established',source_state=identity['state']))
        key=item['alias']+'.'+field;entry=refs.get(key)
        if entry is not None:used[key]=entry
        else:
            description=item['alias']+'.description'
            if description in refs:used[description]=refs[description]
        if entry is None or entry['state']!='confirmed' or not entry['value']:
            missing.append(dict(garment_id=item['id'],attribute=field,reason='No qualified confirmed value',source_state=entry['state'] if entry else 'unconfirmed_description_only'))
        else:facts[item['id']]=tuple(entry['value'])
    if missing:return finish('unresolved','Qualified garment-specific '+('colour' if field=='colours' else 'saved-style')+' evidence is incomplete; alternatives remain unconfirmed.')
    if criterion=='palette_goal_cohesion':
        if goal.direction!='coordination':return finish('unresolved','This palette criterion does not authorize a different goal direction.')
        if goal.named_repetition_colour is None:
            return finish('unresolved','Recorded colour repetition and differences do not establish palette cohesion or harmony; no validated aesthetic rule is available.')
        colour=goal.named_repetition_colour
        if colour=='multicoloured':return finish('unresolved','Multicoloured is not a shared named hue.')
        matches=all(colour in facts[id] for id in goal.repetition_members)
        return finish('plausibly_supports_stated_goal' if matches else 'possible_tension_with_stated_goal',
            ('The requested '+colour+' repetition is recorded across the specified garments, plausibly supporting that explicit relationship goal. '
             if matches else 'The requested '+colour+' repetition is not recorded across all specified garments, creating possible tension with that exact relationship goal. ')+
            'This does not establish overall harmony, attractiveness or a need to change clothing.')
    sets=[set(facts[id]) for id in goal.scope]
    if goal.direction=='continuity':
        if all(len(s)==1 and s==sets[0] for s in sets):
            style=next(iter(sets[0])).replace('_',' ')
            return finish('plausibly_supports_stated_goal','The scoped garments all have the saved '+style+' label, plausibly supporting the explicit recorded-style continuity goal. Shared labels do not establish attractiveness or override any requirement conflict.')
        return finish('unresolved','Mixed or multivalued saved labels do not by themselves establish a style problem or a defensible continuity verdict.')
    if goal.direction=='intentional_contrast':
        if any(a.isdisjoint(b) for n,a in enumerate(sets) for b in sets[n+1:]):
            return finish('plausibly_supports_stated_goal','Distinct confirmed saved labels plausibly support the explicitly requested recorded-style contrast. Mixed styling is not treated as a defect; visual success remains unvalidated.')
        return finish('unresolved','The saved labels do not establish the requested contrast; they cannot prove that the visible outfit lacks contrast.')
    return finish('unresolved','The style goal must explicitly distinguish continuity from intentional contrast.')


def _evaluate(case,items,refs,goals,bank,*,evidence_class,requirements,context,inspiration=(),factual_review=None,guidance=()):
    goals=_goals(goals,items)
    expected_origin='hypothetical_test_overlay' if factual_review is not None else 'hypothetical_package_exercise'
    if any(g.origin!=expected_origin for g in goals.values()):raise ValueError('Goal origin does not match the research source class')
    interpretations=[_assess(criterion,goals.get(criterion),items,refs,bank) for criterion in CARDS]
    return dict(version=VERSION,case=case,simulation_only=True,evidence_class=evidence_class,
        implementation_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        human_validation_credit=0,criteria_human_validated=False,
        source_sha256=_digest(dict(items=items,references=refs,context=context,requirements=requirements)),
        confirmed_garment_facts={k:deepcopy(v) for k,v in refs.items() if v['kind']=='visual' and v['state']=='confirmed'},
        unconfirmed_source_details={k:deepcopy(v) for k,v in refs.items() if v['kind'] in ('visual','unconfirmed_description') and v['state']!='confirmed'},
        recorded_layers={k:deepcopy(v) for k,v in refs.items() if v['kind']=='layer' and v['state']=='confirmed'},
        independent_requirement_outcomes=deepcopy(requirements),
        qualified_fashion_interpretations=interpretations,
        contextual_assessment=dict(status='verified_requirement_comparison_only' if requirements else 'context_unverified',
            source=deepcopy(context),outcomes=deepcopy(requirements),venue_suitability_verified=False,
            scope='Existing recorded-appearance requirement results only; no new occasion policy.',
            hypothetical_inspiration=deepcopy(list(inspiration))),
        conditional_suggestions=dict(procedural_guidance=deepcopy(list(guidance)),garment_changes=[],
            withheld_reason='No approved garment-change action mapping or independently verified owned/available alternative.'),
        factual_review=factual_review,production_advice=[],production_activation=False,
        scores=None,scoring_performed=False)


def evaluate_frozen(case,goals=(),*,mode='simulation_only'):
    if mode!='simulation_only':raise ValueError('E3 has no real-user or production evaluation path')
    bank=sources();context=foundation.evidence(case);review=foundation.concise_feedback(case)
    if context['input_sha256']!=review['grounded_feedback']['source_sha256']:raise ValueError('Frozen source changed during reconstruction')
    guidance=foundation.select_grounded_advice(case)['selected_advice']
    result=_evaluate(case,context['inventory'],context['references'],goals,bank,
        evidence_class='synthetic_confirmed_fixture_declarations_not_real_wardrobe',
        requirements=context['requirements'],context=context['occasion'],factual_review=review,guidance=guidance)
    result['source_provenance']=dict(context_version=context['version'],context_sha256=context['input_sha256'],
        full_confirmation_sha256=context['full_confirmation_sha256'],
        source_kind=review['grounded_feedback']['source_kind'],
        sources=deepcopy(review['grounded_feedback']['source_identities']))
    return result


def evaluate_practice(case,*,mode='simulation_only',image_path=None):
    if mode!='simulation_only':raise ValueError('Practice exercises cannot become real-user evaluations')
    bank=sources();sheets=json.loads(bank['files']['CASE_FACT_SHEETS.json']['raw_utf8'])
    if sheets['formal_E2_validation_dataset'] is not False:raise ValueError('Practice sheets are not formal E2 data')
    row=next(x for x in sheets['cases'] if x['case_id']==case)
    if row['formal_E2_eligible'] or row['registered_wardrobe_item_ids'] or row['authenticated_owned_alternatives']:
        raise ValueError('Practice source cannot assert real wardrobe authority')
    image_verified=False
    if image_path is not None:
        if sha256(Path(image_path).read_bytes()).hexdigest()!=row['image_sha256']:raise ValueError('Practice image hash mismatch')
        image_verified=True
    items=[];refs={}
    for n,description in enumerate(row['displayed_items_observed'],1):
        id=case+'/description/'+str(n);alias='item'+str(n)
        items.append(dict(id=id,alias=alias))
        refs[alias+'.description']=dict(kind='unconfirmed_description',state='unverified',value=description,
            garment_ids=[id],origin='AI-described generated flat-lay; not authenticated garment evidence')
    goals=[dict(g,scope=[i['id'] for i in items],source_text=row['exercise_goal'],
        source_ref='CASE_FACT_SHEETS.json#'+case+'/exercise_goal',origin='hypothetical_package_exercise')
        for g in bank['practice_goal_annotations'][case]]
    simulated=[]
    for name in ('SIMULATED_REVIEWER_SIM_A.json','SIMULATED_REVIEWER_SIM_B.json'):
        header=json.loads(bank['files'][name]['raw_utf8']);review=next(x for x in header['reviewed_cases'] if x['case_id']==case)
        if (header['actual_human_reviewer'] is not False or header['reviewer_kind']!='AI_SYNTHETIC_SIMULATION_NOT_A_HUMAN'
            or header['human_validation_status']!='NOT_CONDUCTED' or header['human_reviewer_enrollment'] is not None
            or review['review_type']!='AI_SIMULATED_REVIEWER_PERSPECTIVE' or review['actual_human_reviewer'] is not False
            or review['independently_submitted'] is not False or review['human_validation_count_credit']!=0):
            raise ValueError('Simulated perspectives cannot claim human validation authority')
        simulated.append(deepcopy(review))
    result=_evaluate(case,items,refs,goals,bank,evidence_class='AI_generated_unconfirmed_practice_descriptions',
        requirements=[],context=None,inspiration=row['situations_proposed_in_original_practice_pack'])
    result.update(practice_source=deepcopy(row),image_integrity_verified=image_verified,
        simulated_perspectives=simulated,simulated_opinions_used_as_rule_authority=False,
        source_provenance={name:x['sha256'] for name,x in bank['files'].items()})
    return result
