"""Natural deterministic feedback over existing assessments and source facts.

No model prose, new compatibility scores, garment evidence or dress codes.
Historical 1.4 remains unchanged; advice options are explicitly hypothetical.
"""
from copy import deepcopy
from . import review_feedback_v14 as parent,review_feedback,review_request_v121 as language,review_requirement_source

VERSION='active-review-request-feedback-1.4.1'
POLICY_VERSION='review-appearance-heuristics-1.1.1'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,
    basis='Owner-authorized practical deterministic advice and natural presentation, 28 November 2026',
    advice='Conditional category/style options from confirmed mismatch or explicit improvement goal; no owned alternatives assumed',human_validated=False)

def join(values):
    values=list(dict.fromkeys(values))
    return values[0] if len(values)==1 else ', '.join(values[:-1])+' and '+values[-1] if values else 'these clothes'

def name(g):return g['category'].replace('_',' ').replace('t shirt','T-shirt')
def plural(g):return g['category'] in ('shorts','trousers','jeans','socks')
def subject(g):return 'Your '+name(g)
def be(g):return 'are' if plural(g) else 'is'
def values(g,f):return g.get(f,{}).get('values',[])
def pretty(v):return v.replace('_',' ')

def evaluate(assessment,inventory,refs,data,*,reference_binder=None,requirement_text=None):
    bind=reference_binder or parent._bind
    original=parent.evaluate(assessment,inventory,refs,data,reference_binder=reference_binder);value=deepcopy(original)
    request=assessment['request'];kinds={r['kind'] for r in request['intents'] if r['covered']}
    known=lambda n,g,f:parent._known(n,g,f,refs)
    by_id={g['id']:(n,g) for n,g in enumerate(inventory,1)}
    def members(row):return [by_id[i] for i in row['garment_ids'] if i in by_id]
    def styled(rows):return [(n,g) for n,g in rows if known(n,g,'style') and values(g,'style')]
    def descriptions(rows,field):return join(subject(g).lower()+' '+be(g)+' '+join(map(pretty,values(g,field))) for n,g in rows)
    dimensions=value['dimensions'];advice=[];clarifications=[]
    protected={g for r in value.get('restriction_bindings',[]) if r['state']=='bound' for g in r['garment_ids']}
    requirement_by_id={r['identity_sha256']:r for r in assessment['requirements']}
    hard=[r for r in assessment['requirements'] if not r['optional']]
    conflicts=[r for r in hard if r['truth'] is False];unknown=[r for r in hard if r['truth'] is None]
    unsafe=unknown or conflicts or any(r['kind'] not in ('appearance_scope','unevaluated_semantics') for r in request['unresolved']) or any(r['state']=='unresolved' for r in value.get('restriction_bindings',[]))
    allowed_ids=set(by_id)
    scoped_targets=[t['scope'] for t in request.get('appearance_targets',[]) if t.get('scope',{}).get('kind')=='members']
    scopes=scoped_targets or [s for s in request.get('comparison_scopes',[]) if s['kind']=='selected_members' and set(s['kinds']) & {'improvement','coordination_improvement','style_transformation'}]
    if scopes:
        allowed_ids=set()
        for scope in scopes:
            selected,error=bind(scope['selectors'],inventory,refs)
            if error:unsafe=True
            else:allowed_ids.update(g['id'] for n,g in selected)
    def suggest(text,rows,reason,dimension='style',fields=('category','style'),option=None):
        rows=[(n,g) for n,g in rows if g['id'] not in protected and g['id'] in allowed_ids]
        if unsafe or hard or not rows:return
        refs_used=[f'item{n}.{f}' for n,g in rows for f in fields if known(n,g,f)]
        advice.append(dict(text=text,reason=reason,dimension=dimension,garment_ids=[g['id'] for n,g in rows],evidence_refs=refs_used,
            hypothetical=True,verified_alternative=False,policy_version=POLICY_VERSION,proposed_category=option))
    def required_text(row):
        if requirement_text:
            text=requirement_text(row,inventory,refs,data)
            if text is not None:return text
        targets=[p for p in row['predicates'] if p['attribute'] not in ('category',)]
        cats=[p for p in row['predicates'] if p['attribute']=='category']
        relevant=[by_id[refs[k]['garment_ids'][0]] for k in row['evidence_refs'] if k in refs and refs[k]['garment_ids'] and refs[k]['garment_ids'][0] in by_id]
        relevant=list({g['id']:(n,g) for n,g in relevant}.values())
        alternatives=lambda p:(' and ' if p['operator']=='contains_all' else ' or ').join(('collared' if v else 'not collared') if p['attribute']=='construction_collared' and type(v) is bool else (p['attribute'].replace('construction_','') if v else 'not '+p['attribute'].replace('construction_','')) if type(v) is bool else pretty(v) for v in p['values'])
        label=join([alternatives(p) for p in cats]) if cats else join(name(g) for n,g in relevant)
        detail=join(alternatives(p) for p in targets)
        if row['truth'] is None:
            attrs=join({'construction_collared':'collar','construction_structured':'structure','construction_tailored':'tailoring'}.get(p['attribute'],p['attribute'].replace('palette_colour','colour').replace('_',' ')) for p in targets) if targets else 'clothing type'
            return 'I cannot check '+('your preference' if row['optional'] else 'this requirement')+' yet: the '+attrs+' of the '+label+' '+('is' if len(targets)<2 else 'are')+' not verified. Leave anything you cannot check as Unknown.'
        if row['optional'] and row['truth'] is False and len(targets)==1 and targets[0]['attribute']=='palette_colour' and len(relevant)==1 and known(*relevant[0],'colours'):
            n,g=relevant[0]
            return subject(g)+' '+be(g)+' '+join(values(g,'colours'))+' rather than '+detail+'. '+detail.capitalize()+' is your preference, not a requirement.'
        if row['quantifier']=='none':
            requested=(detail+' ' if detail else '')+label
            return ('Your outfit includes '+requested+', but you asked not to wear it.' if row['truth'] is False else 'Your outfit meets your request to avoid '+requested+'.')
        if row['truth'] is True:
            if row['quantifier']=='all_present':return ('Your preference is met: ' if row['optional'] else 'Your requirement is met: ')+'all the applicable pieces have '+detail+'.'
            return ('Your preference is met: ' if row['optional'] else 'This meets your requirement: ')+('the '+label+' '+('include' if label.endswith('s') else 'includes')+' '+detail if detail else 'your outfit includes '+label)+'.'
        return ('Your preference is not met' if row['optional'] else 'This does not meet your requirement')+': you asked for '+(detail+' ' if detail else '')+label+'. Check that request before choosing a change.'

    for row in dimensions:
        kind=row['dimension'];rows=members(row);items=styled(rows)
        if kind=='requirements':
            requirement=requirement_by_id.get(row.get('requirement_identity'))
            if requirement:row['text']=required_text(requirement)
        elif kind=='colour' and row['state']=='positive' and rows:
            colours=join(c for n,g in rows for c in values(g,'colours'))
            row['text']=colours.capitalize()+' work well together here.'
            if len(set(c for n,g in rows for c in values(g,'colours')))==1:row['text']='The shared '+colours+' ties these pieces together.'
            if not row.get('complete',True):row['text']+=' I can only compare the pieces whose colours you checked.'
        elif kind=='colour' and row['state']=='mixed':row['text']='These colours make a stronger contrast. That can be intentional; it does not automatically mean they clash.'
        elif kind=='colour' and row['state']=='unresolved':row['text']='I need the colours of at least two pieces to compare them. Possible colours are not treated as certain.'
        elif kind=='style' and len(items)>=2:
            row['text']=descriptions(items,'style').capitalize()+'. '
            same=len({tuple(values(g,'style')) for n,g in items})==1
            row['text']+=('They share a consistent style.' if same else 'The styles are different but can work together.' if row['state']=='positive' else 'That creates a style contrast, which can be intentional.')
            if not row.get('complete',True):row['text']+=' The styles of the other pieces are still Unknown.'
        elif kind=='style':row['text']='Check the styles of the pieces you want compared; I cannot judge the whole mix from one known style.'
        elif kind=='pattern':
            if row['rule']=='plain_pattern_counterpart':
                patterned=[g for n,g in rows if values(g,'pattern')!=['plain']]
                row['text']='The plain pieces keep the outfit simple.' if not patterned else 'The plain pieces let the pattern on your '+join(name(g) for g in patterned)+' stand out.'
            elif row['state']=='unresolved':row['text']='You have more than one pattern. Their sizes and placement are not clear, so I would not call this a clash.'
        elif kind=='appearance_target':
            target=next((t for t in request.get('appearance_targets',[]) if t.get('source')==row.get('source')),None)
            if target:row['text']='You want '+('a '+pretty(target['value'])+' look.' if target['direction']=='absolute' else 'a '+target['direction']+' '+pretty(target['value'])+' look.')
        elif kind=='preservation':row['text']='Keep your '+join(name(by_id[i][1]) for i in row['garment_ids'])+', as you requested.'
        elif kind=='layering' and row['state']=='recorded' and len(rows)==2:row['text']='Your '+name(rows[0][1])+' is worn over your '+name(rows[1][1])+'.'
        elif kind=='layering':row['text']='Which piece is worn over which? I have not guessed the layer order.'
        elif kind=='recorded_scope':row['text']='This review covers only your '+join(name(g) for n,g in rows)+'.'

    occasion=next((d for d in dimensions if d['dimension']=='occasion'),None)
    event=request['occasions'][-1]['interpretation'] if request['occasions'] else None
    all_styled=styled(list(enumerate(inventory,1)))
    base=[(n,g) for n,g in all_styled if g['role'] in ('upper','lower','one_piece','outerwear')]
    complete=bool(base) and all(known(n,g,'style') and known(n,g,'category') for n,g in enumerate(inventory,1) if g['role'] in ('upper','lower','one_piece','outerwear'))
    professional=[(n,g) for n,g in base if set(values(g,'style')) & {'formal','smart_casual'}]
    relaxed=[(n,g) for n,g in base if set(values(g,'style')) & {'casual','sporty','streetwear'} and not set(values(g,'style')) & {'formal','smart_casual'}]
    if occasion and event:
        context=event['context'];role=event['role']
        if context=='academic.presentation' and role=='presenter' and complete:
            if relaxed:
                occasion['text']=('Your '+join(name(g) for n,g in professional)+' helps create a professional look. ' if professional else '')+'Your '+join(name(g) for n,g in relaxed)+' '+('give' if len(relaxed)>1 or plural(relaxed[0][1]) else 'gives')+' the outfit a relaxed feel, which may be too casual for giving a presentation.'
            else:occasion['text']='Your formal or smart-casual pieces are a good starting point for a professional presentation look.'
        elif context in parent.POLICY['flexible_social'] or event.get('activity_class')=='social_activity':
            occasion['text']='This can work for a relaxed social outing. A mix of styles does not have to be a problem; consider the tone of your actual plans.' if complete else 'For this social outing, I can comment on the styles you checked. The rest of the outfit is still uncertain.'
        elif context=='academic.presentation' and role=='attendee':occasion['text']='You are attending rather than presenting. Consider how relaxed or professional the event is; no specific dress code has been supplied.'
        elif context in parent.POLICY['sensitive']:occasion['text']='For '+('this interview' if 'interview' in context else 'this wedding')+', the expected level of formality matters. Check any instructions you were given; I have not assumed a dress code.'
        elif context=='review.academic_activity':occasion['text']='This is an educational event, not necessarily a formal presentation. Use the outfit observations below and any instructions you were given.'
        elif event.get('activity_class')=='athletic_activity':occasion['text']='The sporty styling fits an athletic look.' if occasion['state']=='positive' else 'You are watching rather than playing, so a sporty outfit is a choice, not a requirement.' if role=='spectator' else 'These styles are not consistently sporty. That describes the look, not comfort, grip or sports performance.'
        elif occasion['state']=='positive':occasion['text']='These styles are a reasonable match for the occasion you described.'
        elif occasion['state'] in ('mixed','tension'):occasion['text']='These styles may be a less natural match for the look of this occasion. That is styling guidance, not a rule about what is allowed.'
        else:occasion['text']='The occasion is understood, but I need more relevant style information to judge the match.'

    directions=[t for t in request.get('appearance_targets',[]) if t.get('style')]
    goal=next((t['style'] for t in directions if t['direction']=='more'),None)
    if goal is None:
        less=next((t['style'] for t in directions if t['direction']=='less'),None)
        goal='casual' if less=='formal' else None
    presenter=bool(event and event['context']=='academic.presentation' and event['role']=='presenter')
    if presenter and complete and relaxed and not goal:goal='smart_casual'
    # Suggestions use only existing style values and observed category roles;
    # they are options to consider, never claims about wardrobe availability.
    if goal:
        ordered=sorted(base,key=lambda item:0 if item[1]['role']=='lower' and goal in ('formal','smart_casual') else 1)
        for n,g in ordered:
            if g['id'] in protected or g['id'] not in allowed_ids or goal in values(g,'style'):continue
            category='shirt' if g['role']=='upper' and goal in ('formal','smart_casual','classic') else 't_shirt' if g['role']=='upper' and goal in ('casual','sporty') else 'trousers' if g['role']=='lower' and goal in ('formal','smart_casual','classic') else g['category']
            if category not in review_requirement_source.source.CATEGORIES:continue
            label=category.replace('_',' ').replace('t shirt','T-shirt')
            option_text=('a smarter shirt' if category=='shirt' and goal in ('formal','smart_casual') else ('a ' if category not in ('trousers','shorts','jeans') else '')+pretty(goal)+' '+label)
            suggest('For a '+('more ' if directions else '')+pretty(goal)+' look, consider '+option_text+' instead of your '+name(g)+'.',[(n,g)],'Explicit style goal or presenter appearance contrast','appearance_target',option=category)
            break
    elif kinds & {'improvement','coordination_improvement'}:
        style=next((d for d in dimensions if d['dimension']=='style'),None)
        if style and len(all_styled)>=2 and len({tuple(values(g,'style')) for n,g in all_styled})>1:
            anchor=next(((n,g) for n,g in all_styled if g['id'] in protected),None) or next(((n,g) for n,g in all_styled if g['role']=='lower'),all_styled[-1])
            n,g=next(((n,g) for n,g in all_styled if g['id']!=anchor[1]['id'] and g['id'] not in protected),anchor)
            if g['id']!=anchor[1]['id']:
                aim='casual' if set(values(anchor[1],'style')) & {'casual','sporty'} else values(anchor[1],'style')[0]
                category='t_shirt' if g['role']=='upper' and aim=='casual' else 'shirt' if g['role']=='upper' else 'trousers' if g['role']=='lower' else g['category']
                suggest('For a more consistent look, you could pair your '+name(anchor[1])+' with '+('a ' if category not in ('trousers','shorts') else '')+pretty(aim)+' '+category.replace('_',' ').replace('t shirt','T-shirt')+'.',[(n,g)],'Explicit coordination goal and differing known styles',option=category)
        if not advice:
            for row in dimensions:
                if row['dimension']=='colour' and row['state']=='mixed':suggest('If you want a quieter colour mix, try a neutral-coloured version of one piece and keep the other colours.',members(row),'Requested improvement and existing colour-contrast finding','colour',('colours',))
                if row['dimension']=='pattern' and row['state']=='unresolved' and len(members(row))>=2:suggest('For a simpler pattern mix, try a plain version of one piece. You can also keep the mix if you like the contrast.',members(row),'Requested improvement and multiple known patterns','pattern',('pattern',))

    for row in assessment['requirements']:
        if not row['optional'] or row['truth'] is not False:continue
        preds=[p for p in row['predicates'] if p['attribute']=='palette_colour'];cats=[p for p in row['predicates'] if p['attribute']=='category']
        if len(preds)==1 and len(preds[0]['values'])==1 and len(cats)==1 and len(cats[0]['values'])==1:
            matching=[(n,g) for n,g in enumerate(inventory,1) if g['category']==cats[0]['values'][0] and known(n,g,'category') and known(n,g,'colours')]
            if matching:suggest('If you still prefer '+pretty(preds[0]['values'][0])+', consider '+pretty(preds[0]['values'][0])+' '+name(matching[0][1])+'.',matching,'Explicit unmet optional colour preference','requirements',('category','colours'),matching[0][1]['category'])

    colour=next((d for d in dimensions if d['dimension']=='colour'),None);style=next((d for d in dimensions if d['dimension']=='style'),None);pattern=next((d for d in dimensions if d['dimension']=='pattern'),None)
    unmet=[r for r in assessment['requirements'] if r['optional'] and r['truth'] is False]
    if conflicts:value['overall']='Your outfit does not meet one of your clothing requirements.'
    elif unknown:value['overall']='I cannot check every clothing requirement yet.'
    elif request['unresolved']:value['overall']='I can answer part of your question; one detail still needs clarifying.'
    elif unmet and not kinds & {'general_appearance','occasion_appearance','colour_coordination','style_relationship','improvement'}:value['overall']=required_text(unmet[0])
    elif goal and directions:value['overall']='You can try a more '+pretty(goal)+' look while keeping your '+join(name(by_id[i][1]) for i in protected)+'.' if protected else 'Here are options for a more '+pretty(goal)+' look.'
    elif presenter and complete:value['overall']='Your outfit may be a little too casual for giving a presentation.' if relaxed else 'This is a good starting point for a professional presentation look.'
    elif occasion and event and event.get('activity_class')=='athletic_activity':value['overall']='You are watching, so a sporty look is optional.' if event['role']=='spectator' else 'This works for a sporty look for your activity.' if occasion['state']=='positive' else 'This looks more formal than sporty for your activity.' if occasion['state']=='tension' else 'I can describe the outfit, but the athletic style match is still uncertain.'
    elif occasion and event and (event['context'] in parent.POLICY['flexible_social'] or event.get('activity_class')=='social_activity') and complete:value['overall']='This combination can work for a relaxed outing.'
    elif occasion and event and event['context'] in parent.POLICY['sensitive']:value['overall']='Your smarter pieces are a reasonable starting point; check the expected look.' if professional else 'Check the expected look for this occasion before relying on the relaxed outfit.'
    elif occasion and occasion['state']=='positive':value['overall']='This is a reasonable look for the occasion you described.'
    elif kinds=={'colour_coordination'} and colour and colour['state']=='positive':value['overall']='Yes, these colours work well together.'
    elif kinds=={'style_relationship'} and style:value['overall']=('The styles work together for a relaxed look.' if any(set(values(g,'style')) & {'casual','sporty'} for n,g in all_styled) else 'These styles work well together.') if style['state']=='positive' else 'The styles contrast, but that can be intentional.' if style['state']=='mixed' else 'I need a little more style information to compare these pieces.'
    elif colour and colour['state']=='positive' and style and style['state']=='positive':value['overall']='This combination works for a relaxed look.' if any(set(values(g,'style')) & {'casual','sporty'} for n,g in all_styled) else 'These pieces work well together.'
    elif style and style['state']=='mixed':value['overall']='Your clothes have contrasting styles; that can be intentional.'
    elif pattern and kinds=={'pattern_relationship'}:value['overall']='The patterns work well together.' if pattern['state']=='positive' else 'I need more detail before judging this pattern mix.'
    elif hard and all(r['truth'] is True for r in hard):value['overall']='Your outfit meets the clothing requirements you gave.'
    elif any(d['state']=='positive' for d in dimensions):value['overall']='These pieces have details that work together.'
    else:value['overall']='I need a little more information for this part of your question.'

    for row in request['unresolved']:
        reason=row['reason'].rstrip('. ')
        text=('Which pieces do you mean? Name the garments you want compared.' if row['kind']=='garment_reference' else
              'Do you mean required or preferred? I have not treated should as a requirement.' if row['kind']=='requirement' and 'strength' in reason else
              'Those requirements conflict. Which one should this review follow?' if row['kind'] in ('requirement_conflict','target_conflict') else
              'I cannot judge physical fit or measurements from these clothing details.' if row['kind']=='unsupported' and 'fit' in reason.lower() else
              'I can review how your clothes look, but I cannot carry out purchases or other external actions.' if row['kind']=='unsupported_action' else
              'Please clarify this part: '+row['source']['text']+'. '+reason+'.')
        clarifications.append(dict(text=text,source=deepcopy(row['source']),reason=row['reason']))
    for row in unknown:clarifications.append(dict(text=required_text(row),source=deepcopy(row['source']),requirement_identity=row['identity_sha256']))
    if conflicts:value['improvement']=join(required_text(r) for r in conflicts)+' Check the requirement before changing clothes.'
    elif unknown:value['improvement']='Check the relevant garment detail if you can; otherwise leave it Unknown. Do not rely on a complete requirement check yet.'
    elif hard and directions:value['improvement']='Keep the clothing requirements you gave. Any styling change needs to meet those too; I have not checked an alternative against them.'
    elif advice:
        value['improvement']=' '.join(a['text'] for a in advice[:2])+' These are options to look for, not items I know you own.'
        if protected and goal:value['improvement']+=' Your '+join(name(by_id[i][1]) for i in protected)+' will still give the outfit '+('a sporty touch.' if any('sporty' in values(by_id[i][1],'style') for i in protected) else 'their current style.')
    elif request['unresolved']:value['improvement']=join(c['text'] for c in clarifications)
    elif protected and directions:value['improvement']='Keep your '+join(name(by_id[i][1]) for i in protected)+'. The other pieces already support the style you asked for; I do not have enough detail to suggest another change.'
    elif unmet:value['improvement']='That preference is optional, so you can keep this outfit if you like it.'
    elif any(d['state']=='unresolved' for d in dimensions):value['improvement']='Check the missing detail if you can. You can leave it Unknown rather than guess.'
    else:value['improvement']='You can keep this combination. There is no need to change something just for the sake of it.'
    # Collapse duplicate goal/keep descriptions into the verdict and advice;
    # keep structured internal findings and all source/evidence references.
    for d in dimensions:d['display']=d['dimension'] not in ('appearance_target','preservation') and d['text']!=value['overall']
    limits=['This is styling guidance, not a check of dress-code acceptance, safety, fit or comfort.']
    if any(g['colours']['state']!='observed' for g in inventory):limits.append('Some colours are uncertain; possible colours have not been treated as certain.')
    if any(g['style']['state']!='observed' for g in inventory):limits.append('Some styles are Unknown, so the style comparison covers only the pieces you checked.')
    value.update(version=POLICY_VERSION,parent_policy_sha256=original['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY,advice=advice,clarifications=clarifications,limitations=limits)
    return value

def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    return review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=parent.parent.CompiledReviewClause,requirement_reader=review_requirement_source)
