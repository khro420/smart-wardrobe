"""Request-specific partial feedback; existing bounded appearance policies only."""
from copy import deepcopy
from . import review_feedback_v146 as parent,review_request_v127 as language,review_feedback,review_reference as reference,review_conditions
from . import review_feedback_v141 as natural,review_feedback_v14 as policies
from .request_assessment_candidate import CompiledReviewClause
VERSION='active-review-request-feedback-1.4.7'
POLICY_VERSION='review-appearance-heuristics-1.3.3'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,human_validated=False,
    basis='Conversational scope, partial goals and existing plain-counterpart/professional-style options; no new colour or scoring rules')


def evaluate(assessment,inventory,refs,data):
    request=assessment['request'];scoped=deepcopy(assessment)
    partial_roles=[r for r in request['unresolved'] if r['kind']=='event_role' and any(o['source']==r['source'] and o['interpretation'].get('role_resolution')=='unresolved' for o in request['occasions'])]
    scoped['request']['unresolved']=[r for r in request['unresolved'] if r not in partial_roles]
    scoped['request']['occasions']=[o for o in request['occasions'] if o['interpretation'].get('role_resolution')!='unresolved']
    scoped['request']['appearance_targets']=[t for t in request.get('appearance_targets',[]) if t.get('style') and t['direction'] in ('more','less','absolute') or t.get('kind')=='colour']
    value=parent.evaluate(scoped,inventory,refs,data)
    meanings=[(c['source'],c.get('meaning',{})) for c in request.get('components',[]) if c.get('meaning')]
    byid={g['id']:(n,g) for n,g in enumerate(inventory,1)}
    known=lambda n,g,f:reference.fact(n,g,f,refs)
    protected={i for b in value.get('restriction_bindings',[]) if b['state']=='bound' for i in b['garment_ids']}
    safe=not assessment['requirements'] and not scoped['request']['unresolved'] and all(b['state']=='bound' for b in value.get('restriction_bindings',[]))
    def add(text,kind,rows,fields,rule,**extra):
        d=dict(dimension=kind,state='partial' if extra.get('hypothetical') else 'recorded',text=text,garment_ids=[g['id'] for n,g in rows],evidence_refs=[f'item{n}.{f}' for n,g in rows for f in fields if known(n,g,f)],rule=rule,display=True,**extra);value['dimensions'].append(d);return d
    def advice(text,row,dimension,fields,reason,**extra):
        n,g=row
        if not safe or g['id'] in protected:return
        value['advice']=[dict(text=text,reason=reason,dimension=dimension,garment_ids=[g['id']],evidence_refs=[f'item{n}.{f}' for f in fields if known(n,g,f)],hypothetical=True,verified_alternative=False,policy_version=POLICY_VERSION,**extra)];value['improvement']=text
    style_goals=[t for t in request.get('appearance_targets',[]) if t.get('style') and t['direction'] in ('more','less')]
    if style_goals and safe:
        # Reuse the established style-advice policy before generic pattern
        # options can override it. The actual request and facts are unchanged.
        result=natural.evaluate(scoped,inventory,refs,data,reference_binder=reference.bind)
        value['advice']=result['advice'];value['improvement']=result['improvement'];value['overall']=result['overall']
    allowed=None
    for source,m in meanings:
        if m.get('advice_selectors'):
            rows,error=reference.bind(m['advice_selectors'],inventory,refs)
            if error:value['clarifications'].append(dict(text=error,source=source));safe=False
            else:allowed={g['id'] for n,g in rows}
    if allowed is not None:
        value['advice']=[a for a in value['advice'] if set(a['garment_ids'])<=allowed]
        if value['advice']:value['improvement']=' '.join(a['text'] for a in value['advice'])
        elif safe:
            candidates=[(n,g) for n,g in enumerate(inventory,1) if g['id'] in allowed and g['id'] not in protected and known(n,g,'pattern') and g['pattern']['values']!=['plain']]
            if candidates:
                n,g=candidates[0];advice('You do not have to change your '+natural.name(g)+'. If you want a simpler pattern mix, consider '+('plain ' if natural.plural(g) else 'a plain ')+natural.name(g)+'.',(n,g),'pattern',('category','pattern'),'Requested change scope and existing plain-counterpart option',proposed_pattern='plain')
            else:value['improvement']='No specific change to the piece you asked about is justified by these facts.'
    # Generic existential requirements must never be described as universal.
    for row in assessment['requirements']:
        if row['role']=='all_selected' and row['quantifier']=='exists' and len(row['predicates'])==1:
            p=row['predicates'][0]
            if p['attribute']=='pattern' and len(p['values'])==1:
                target=p['values'][0];text=('At least one garment must be '+target+'. ')+('None of the checked pieces meets that pattern requirement.' if row['truth'] is False else 'At least one checked piece meets it.' if row['truth'] is True else 'Some garment patterns are uncertain, so I cannot finish this check.')
                for d in value['dimensions']:
                    if d.get('requirement_identity')==row['identity_sha256']:d['text']=text
                if row['truth'] is False:value['improvement']='To meet this requirement, one suitable '+target+' garment is enough; you did not require every piece to be '+target+'.'
    for row in assessment['requirements']:
        if len(row['predicates'])==2 and row['quantifier']=='exists':
            cats=[p for p in row['predicates'] if p['attribute']=='category'];attributes=[p for p in row['predicates'] if p['attribute'] in ('sleeve_length','sleeve_state')]
            if len(cats)==1 and len(attributes)==1 and len(cats[0]['values'])==1:
                p=attributes[0];matches=[(n,g) for n,g in enumerate(inventory,1) if f'item{n}' in row['applicable_items'] and known(n,g,'category')==cats[0]['values'] and known(n,g,p['attribute'])]
                if len(matches)==1:
                    n,g=matches[0];actual=natural.join(known(n,g,p['attribute']));description=('sleeves '+actual.replace('_',' ') if p['attribute']=='sleeve_state' else actual.replace('_','-')+' sleeves')
                    text='Your '+natural.name(g)+' has '+description+'. '+('That meets your sleeve requirement.' if row['truth'] is True else 'That does not meet the sleeve condition you gave.' if row['truth'] is False else 'The full requirement still needs clarification.')
                    for d in value['dimensions']:
                        if d.get('requirement_identity')==row['identity_sha256']:d['text']=text
    constraint_improvement=value['improvement']
    for source,m in meanings:
        kind=m.get('kind')
        if kind=='acceptance':
            rows,error=reference.bind(m['selectors'],inventory,refs)
            if not error and any(r['optional'] for r in assessment['requirements']):
                text='Your preference is optional, and you explicitly said '+natural.join(natural.name(g) for n,g in rows)+' with these details '+('are' if len(rows)>1 or natural.plural(rows[0][1]) else 'is')+' acceptable too.'
                add(text,'requirements',rows,('category','pattern'),'explicit_acceptable_preference_alternative',optional=True)
                value['overall']='Your preferred option is not the only one you accept; this outfit can stay.';value['improvement']='No change is required by that preference.';value['advice']=[]
            elif error:value['clarifications'].append(dict(text=error,source=source))
        if kind=='contribution':
            rows,error=reference.bind(m['focus_selectors'],inventory,refs)
            others=[(n,g) for n,g in enumerate(inventory,1) if g['id'] not in {h['id'] for _,h in rows} and known(n,g,'pattern') and g['pattern']['values']!=['plain']]
            if not error and rows and all(known(n,g,'pattern') for n,g in rows):
                text='Your '+natural.join(natural.name(g) for n,g in rows)+(' contribute' if len(rows)>1 or natural.plural(rows[0][1]) else ' contributes')+' a pattern, but it is not the only factor: your '+natural.join(natural.name(g) for n,g in others)+(' add' if len(others)>1 or natural.plural(others[0][1]) else ' adds')+' another print.' if others else 'Your '+natural.join(natural.name(g) for n,g in rows)+(' supply' if len(rows)>1 or natural.plural(rows[0][1]) else ' supplies')+' the checked pattern; I cannot measure its visual prominence from pattern labels.'
                add(text,'pattern',rows+others,('category','pattern'),'whole_outfit_pattern_contribution_not_causal_ranking');value['overall']=text
        if kind=='colour_link' and m.get('colour_focus'):
            from .review_colour import family
            for focus in m['colour_focus']:
                wanted=family(focus['value']);rows=[(n,g) for n,g in enumerate(inventory,1) if known(n,g,'colours') and any(family(c)==wanted for c in g['colours']['values'])]
                if wanted and len(rows)>=2:
                    value['overall']='Yes, the related '+focus['value']+' tones in your '+natural.join(natural.name(g) for n,g in rows)+' can help connect the pieces.'
                    value['colour_focus_binding']=dict(source=focus['source'],garment_ids=[g['id'] for n,g in rows],evidence_refs=[f'item{n}.colours' for n,g in rows],exact_primary_colour_claim=False)
        if kind=='alternative':
            proposals=m['proposals'];focus,error=reference.bind(m.get('focus_selectors',[]),inventory,refs)
            if not error and len(proposals)==1:
                p=proposals[0];plain=any(a['attribute']=='pattern' and a['value']=='plain' for a in p['reference_attributes'])
                if plain and focus and any(known(n,g,'pattern') and g['pattern']['values']!=['plain'] for n,g in focus):
                    text='A plain '+(p['category'] or ('top' if p['role']=='upper' else 'piece')).replace('_',' ')+' would give your '+natural.join(natural.name(g) for n,g in focus)+' a plain counterpart and make the pattern mix simpler. That does not prove it would look better to you.'
                    add(text,'pattern',focus,('category','pattern'),'hypothetical_plain_counterpart_not_owned_garment',hypothetical=True,proposed=deepcopy(p));value['overall']=text;value['improvement']='Consider that option only if you want fewer competing prints.';value['advice']=[]
                else:value['clarifications'].append(dict(text='I cannot judge that proposed alternative from the available pattern details. It has not been added to your confirmed outfit.',source=source));value['advice']=[]
            else:value['clarifications'].append(dict(text=error or 'Which current piece would you pair with the proposed alternative?',source=source));value['advice']=[]
        preserve=m.get('preserve')
        if preserve and preserve['kind']=='garments' and len(protected)==len(inventory) and safe:
            value['advice']=[];value['overall']='Keeping both pieces also keeps their current pattern and style combination.' if len(inventory)==2 else 'Keeping these pieces preserves their current combination.'
            pattern_goal=any(t.get('kind')=='pattern' and t['direction']=='less' or t.get('value')=='cleaner' for t in request.get('appearance_targets',[]))
            value['improvement']='I cannot make the pattern mix simpler by changing a garment while all those garments must stay. Pattern size and placement have not been checked.' if pattern_goal else 'All the checked pieces must stay. I cannot justify a clothing replacement for your appearance goal, or infer that changing how they are worn would achieve it.'
        if preserve and preserve['kind']=='attributes':
            attrs=preserve['attributes'];rows=list(enumerate(inventory,1))
            if 'colours' in attrs:
                add('You want to keep the current colours. Any different garment suggested here would still need to be checked against that restriction.','preservation',rows,('colours',),'explicit_attribute_preservation',source=source)
                pattern_goal=any(t.get('value')=='cleaner' or t.get('kind')=='pattern' and t['direction']=='less' for t in request.get('appearance_targets',[]))
                if safe and pattern_goal:
                    candidates=[(n,g) for n,g in rows if g['id'] not in protected and known(n,g,'colours') and known(n,g,'pattern') and g['pattern']['values']!=['plain']]
                    if candidates:
                        n,g=next(((n,g) for n,g in candidates if g['role']=='lower'),candidates[0])
                        advice('If by cleaner you mean fewer competing prints, look for '+('plain ' if natural.plural(g) else 'a plain ')+natural.name(g)+' in the same '+natural.join(g['colours']['values'])+' colours. Availability and the new garment would still need checking.',(n,g),'pattern',('category','pattern','colours'),'Conditional simpler-pattern option with explicit palette preservation',preserved_attributes=['colours'],preserved_values=deepcopy(g['colours']['values']),proposed_pattern='plain')
            else:
                value['advice']=[];value['improvement']='You asked to preserve '+natural.join(attrs)+'. I have not verified an alternative that preserves those attributes.'
            value['advice']=[a for a in value['advice'] if set(attrs)<=set(a.get('preserved_attributes',[]))]
            if not value['advice']:value['improvement']='You asked to preserve '+natural.join(attrs)+'. I cannot verify a change that preserves those attributes from the current details.'
            elif 'colours' in attrs and pattern_goal:value['overall']='The current colours can stay; a cleaner look needs a more specific direction.'
        if m.get('decision') and safe and allowed is None and not request.get('appearance_targets'):
            value['overall']='A clothing change is optional. The different prints create a busier mix; keep it if that is the look you want.' if any(d.get('relation')=='potentially_busy' for d in value['dimensions']) else 'These facts do not establish that you need to change the outfit.'
    for target in request.get('appearance_targets',[]):
        if target.get('kind')=='professional':
            rows=[(n,g) for n,g in enumerate(inventory,1) if known(n,g,'category') and known(n,g,'style')]
            choices=[(n,g) for n,g in rows if g['id'] not in protected and (allowed is None or g['id'] in allowed)]
            if safe and choices:
                n,g=next(((n,g) for n,g in choices if not set(g['style']['values']) & set(policies.POLICY['academic_presenter'])),choices[0])
                option=next((style for style in policies.POLICY['academic_presenter'] if style not in g['style']['values']),None)
                if option:
                    category='shirt' if g['role']=='upper' else 'trousers' if g['role']=='lower' else g['category'];text='For a more professional direction, consider '+('' if category in ('trousers','shorts','jeans') else 'a ')+option.replace('_','-')+' '+category.replace('_',' ')+' while keeping '+natural.join('your '+natural.name(h) for h in inventory if h['id'] in protected)+'.' if protected else 'For a more professional direction, consider '+option.replace('_','-')+' styling for your '+natural.name(g)+'.'
                    advice(text,(n,g),'appearance_target',('category','style'),'Explicit professional goal; existing formal/smart-casual appearance options',proposed_style=option,proposed_category=category)
            value['overall']='You want a more professional look'+(' while keeping your '+natural.join(natural.name(g) for g in inventory if g['id'] in protected) if protected else '')+'.'
        if target['direction']=='excessive':
            event=request['occasions'][-1]['interpretation'] if request['occasions'] else None
            checked_styles=[s.replace('_','-') for n,g in enumerate(inventory,1) for s in known(n,g,'style') or []]
            text=('The checked styles are '+natural.join(checked_styles)+'. Whether that is too '+('formal' if target.get('style')=='formal' else 'casual')+' depends on the actual setting; an occasion name does not supply a dress code.') if checked_styles else 'The garment styles are Unknown, so I cannot judge how formal or casual this looks.'
            add(text,'occasion' if event else 'style',[(n,g) for n,g in enumerate(inventory,1) if known(n,g,'style')],('style',),'explicit_relative_formality_question',source=target['source']);value['overall']=text
            if not any(i['kind'] in ('improvement','coordination_improvement','style_transformation') for i in request['intents']):value['advice']=[];value['improvement']='No clothing change is established by these style labels alone. Consider how relaxed or formal you want the actual situation to feel.'
            if event and event['context']=='review.interview':value['overall']='You are '+('conducting' if event['role']=='interviewer' else 'taking part in')+' an interview; its type is not specified. '+text
    if any(m.get('relative_contribution') for _,m in meanings):
        patterns=any(d.get('relation')=='potentially_busy' and d['dimension']=='pattern' for d in value['dimensions'])
        colours=any(d['dimension']=='colour' and d['state']=='mixed' for d in value['dimensions'])
        value['overall']='The print mix and the colours can both contribute to a busier look.' if patterns and colours else 'The checked patterns create a busier mix; the known colours do not establish another problem.' if patterns else 'The colours create contrast, but a competing print mix is not established.' if colours else 'The checked details do not establish which factor, if any, makes this outfit look busy.'
        value['limitations'].append('Pattern and colour labels cannot establish which contributes more visually; print scale, colour placement and coverage are not known.')
        d=add('I cannot tell which contributes more visually from these labels; print scale, colour placement and coverage are not known.','visual_complexity',list(enumerate(inventory,1)),('pattern','colours'),'relative_visual_prominence_unassessable');d['state']='unresolved'
    for r in partial_roles:value['clarifications'].append(dict(text='Will you give the presentation or attend it? Your appearance goal and keep restriction are still applied.',source=r['source']))
    if partial_roles:
        value['dimensions']=[d for d in value['dimensions'] if d['dimension']!='occasion']
    if partial_roles:value['limitations'].append('The presentation role is unresolved; the styling option does not establish event suitability.')
    for d in value['dimensions']:
        if d['dimension']=='occasion' and any(o['interpretation']['context']=='review.interview' and o['interpretation']['role']=='interviewer' for o in request['occasions']):
            d['text']=d['text'].replace('You are being interviewed.','You are conducting the interview.').replace('For a job interview, check any employer guidance before deciding how formal to dress.','The interview type and its expected tone are not specified.')
    # Permission-only siblings do not request unrelated appearance comparisons.
    kinds={i['kind'] for i in request['intents']}
    if kinds and kinds<={'clothing_requirement','desired_appearance','requirement_check'}:
        value['dimensions']=[d for d in value['dimensions'] if d['dimension']=='requirements'];value['advice']=[]
    conflicts=[r for r in assessment['requirements'] if not r['optional'] and r['truth'] is False]
    unknown=[r for r in assessment['requirements'] if not r['optional'] and r['truth'] is None]
    if conflicts or unknown:
        value['overall']='Your outfit does not meet a mandatory clothing requirement.' if conflicts else 'I cannot finish checking every mandatory clothing requirement.'
        value['advice']=[];value['improvement']=constraint_improvement
    elif scoped['request']['unresolved']:
        value['overall']='I can answer part of your question; another part needs clarification.';value['advice']=[]
    optional_sources={tuple((c['source'][k] for k in ('field','start','end'))) for c in request.get('components',[]) if c['speech_act']=='preference'}
    for c in value['clarifications']:
        source=c.get('source',{});key=tuple(source.get(k) for k in ('field','start','end'))
        if key in optional_sources and any(r['kind']=='requirement' and r['source']==source for r in request['unresolved']):
            old=c['text'];c['text']='Which garment should this preference apply to? It remains optional; I have not turned it into a requirement.'
            value['improvement']=value['improvement'].replace(old,c['text'])
    # Present one clarification once, retaining every contributing source.
    unique={}
    for c in value['clarifications']:
        key=' '.join(c['text'].lower().split())
        if key not in unique:unique[key]=deepcopy(c);unique[key]['source_refs']=[c.get('source')]
        elif c.get('source') not in unique[key]['source_refs']:unique[key]['source_refs'].append(c.get('source'))
    value['clarifications']=list(unique.values())
    for key in ('overall','improvement'):
        value[key]=value[key].replace('more smart casual','smarter, smart-casual').replace(' These are options to look for, not items I know you own.','')
    for a in value['advice']:
        a['text']=a['text'].replace('more smart casual','smarter, smart-casual')
        if a['reason']=='Explicit style goal or presenter appearance contrast' and len(a['garment_ids'])==1 and any(t.get('style')=='smart_casual' and t['direction']=='more' for t in style_goals):
            n,g=byid[a['garment_ids'][0]]
            if g['role']=='upper' and known(n,g,'style'):
                replacement='For a smarter look, consider a smart-casual shirt instead of your '+natural.join(known(n,g,'style')).replace('_','-')+' '+natural.name(g)+'.'
                value['improvement']=value['improvement'].replace(a['text'],replacement);a['text']=replacement
    if value['advice'] and not any('not confirmed wardrobe items' in s for s in value['limitations']):value['limitations'].append('Suggested alternatives are possibilities to consider, not confirmed wardrobe items.')
    for d in value['dimensions']:
        if d['text']==value['overall']:d['display']=False
    for a in value['advice']:a['policy_version']=POLICY_VERSION
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    return value


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    value=review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=CompiledReviewClause,requirement_reader=review_conditions)
    value['presentation']['explanation']=' '.join(d['text'] for d in value['review_assessment']['appearance_evaluation']['dimensions'] if d.get('display') is not False)
    return value
