"""Reviewer-only qualitative conventions, not universal fashion or safety rules.

Reuses the existing pinned compatibility policy and existing context result.
No ranking, preference changes, NLP, image interpretation or numerical scores.
Every judgment is attached to confirmed member evidence; Unknown is not a penalty.
"""
from .requirement_coverage import digest
from app.development.mixed_wardrobe.fashion_policy import policy as fashion_policy, POLICY_SHA256, pair_value

VERSION='review-appearance-heuristics-1.0.0'
POLICY=dict(version=VERSION,compatibility_policy_sha256=POLICY_SHA256,
    conventions=['neutral_or_repeated_colours','existing_hue_ring_relationships','existing_style_adjacency',
                 'plain_pattern_counterpart','multiple_patterns_need_scale_and_intent',
                 'confirmed_sporty_base_matches_athletic_appearance','existing_context_guidelines'],
    precedence='mandatory_conflict_then_unresolved_request_then_appearance',
    missing='no_penalty_or_invented_values',scope='subjective_appearance_not_compliance_or_function',human_validated=False)


def evaluate(assessment,inventory,refs,data,*,requested_dimensions=None):
    rules=fashion_policy();request=assessment['request'];kinds={i['kind'] for i in request['intents'] if i['covered']}
    narrow=bool(kinds) and kinds<= {'colour_coordination','style_relationship'}
    full=not narrow if requested_dimensions is None else 'general' in requested_dimensions
    def wants(dimension,kind):
        return full or (kind in kinds if requested_dimensions is None else dimension in requested_dimensions)
    dimensions=[];advice=[];limits=[]
    def confirmed(n,g,field):
        ref=refs.get(f'item{n}.{field}',{})
        value=g.get(field)
        values=value.get('values') if isinstance(value,dict) else [value]
        return (ref.get('state')=='confirmed' and ref.get('garment_ids')==[g['id']] and ref.get('value')==values
                and (not isinstance(value,dict) or value.get('state')=='observed'))
    def rows(field):
        return [(n,g) for n,g in enumerate(inventory,1) if confirmed(n,g,field) and g[field]['values'] and 'multicoloured' not in g[field]['values']]
    def add(kind,state,text,items=(),fields=(),rule=None,**extra):
        value=dict(dimension=kind,state=state,text=text,garment_ids=[g['id'] for _,g in items],
                   evidence_refs=[f'item{n}.{field}' for n,g in items for field in fields if confirmed(n,g,field)],rule=rule,**extra)
        dimensions.append(value);return value
    def suggestion(text,reason,dimension,items=(),fields=()):
        advice.append(dict(text=text,reason=reason,dimension=dimension,garment_ids=[g['id'] for _,g in items],
                           evidence_refs=[f'item{n}.{field}' for n,_ in items for field in fields],hypothetical=True,verified_alternative=False))
    hard=[r for r in assessment['requirements'] if not r['optional']]
    conflicts=[r for r in hard if r['truth'] is False];unknown=[r for r in hard if r['truth'] is None]
    requirements=assessment['requirements']
    for row in requirements:
        projected=add('requirements','unresolved' if row['truth'] is None else 'positive' if row['truth'] else 'tension',row['text'],
            rule='independent_typed_requirement_comparison',optional=row['optional'],requirement_identity=row['identity_sha256'])
        projected['evidence_refs']=row['evidence_refs'];projected['source']=row['source']
        projected['garment_ids']=sorted({gid for key in row['evidence_refs'] for gid in refs.get(key,{}).get('garment_ids',[])})
    if wants('occasion','occasion_appearance'):
        events=request['occasions'];context=assessment.get('context')
        base=[(n,g) for n,g in enumerate(inventory,1) if g['role'] in ('upper','lower','one_piece','outerwear')]
        role_uncertain=any(g['role']=='unknown' or not confirmed(n,g,'role') for n,g in enumerate(inventory,1))
        roles={g['role'] for n,g in base if confirmed(n,g,'category') and confirmed(n,g,'role')}
        complete=('one_piece' in roles or {'upper','lower'}<=roles) and not role_uncertain and all(confirmed(n,g,'category') for n,g in base)
        styled=[(n,g) for n,g in base if confirmed(n,g,'style') and len(g['style']['values'])==1]
        other_styled=[(n,g) for n,g in enumerate(inventory,1) if g['role'] not in ('upper','lower','one_piece','outerwear') and confirmed(n,g,'style') and g['style']['values']]
        other_sport_compatible=all(pair_value('style','sporty',v.replace('_',' '))>=.75 for _,g in other_styled for v in g['style']['values'])
        safe_events=events and not any('event meanings' in r['reason'] or r['source']['field']=='occasion' for r in request['unresolved'])
        if safe_events:
            event=events[-1]['interpretation'];activity=(event.get('activity') or {}).get('text') or event['original_text']
            sport=event.get('activity_class')=='athletic_activity' and event['role'] in ('participant','player')
            if sport and complete and len(styled)==len(base) and all(g['style']['values']==['sporty'] for _,g in styled) and other_sport_compatible:
                add('occasion','positive','Yes—the confirmed sporty styling of these pieces works for the athletic appearance of '+activity+'.',base,('category','role','style'),
                    'confirmed_sporty_base_matches_athletic_appearance',appearance_only=True)
            elif sport and complete and len(styled)==len(base) and all(g['style']['values']==['sporty'] for _,g in styled):
                add('occasion','mixed','The base clothes have a sporty direction, but another confirmed piece has a contrasting style. The athletic appearance is not consistent across all the known pieces.',
                    [*base,*other_styled],('category','role','style'),'confirmed_sporty_base_matches_athletic_appearance',appearance_only=True)
            elif sport and complete and len(styled)==len(base) and all(g['style']['values']==['formal'] for _,g in styled):
                add('occasion','tension','These pieces read as formal rather than athletic, which creates an appearance mismatch with '+activity+'.',base,('category','role','style'),
                    'confirmed_sporty_base_matches_athletic_appearance',appearance_only=True)
                suggestion('If an athletic look is your aim, reconsider the formal styling of the confirmed pieces. Check any actual event requirements before choosing an alternative.',
                           'Confirmed formal styling contrasts with the stated athletic activity','occasion',base,('style',))
            elif context and context['state'] in ('alignment','tension'):
                row=add('occasion','positive' if context['state']=='alignment' else 'tension',context['text'],rule='existing_context_guideline',appearance_only=True,
                        source_policy=context['policy'])
                row['evidence_refs']=context['evidence_refs'];row['garment_ids']=context['garment_ids']
                if context['state']=='tension':suggestion('If you want to follow this occasion’s appearance guideline, reconsider the pieces whose confirmed style labels fall outside it. This is not a venue requirement.',
                    'Confirmed style contrast with the existing provisional context guideline','occasion',styled,('style',))
            else:
                add('occasion','unresolved','The occasion is understood, but the confirmed styles or category scope do not yet support a full appearance match.',styled,('style',),
                    'insufficient_occasion_appearance_evidence',appearance_only=True)
        elif events or 'occasion_appearance' in kinds:
            add('occasion','unresolved','Clarify the activity and your role before relying on an occasion judgment.',rule='source_ambiguity_preserved')
    if wants('colour','colour_coordination'):
        colours=rows('colours');complete=len(colours)==len(inventory)
        if len(colours)>=2:
            sets=[set(g['colours']['values']) for _,g in colours];all_colours=set.union(*sets)
            neutral=set(rules['neutral_colours']);accents=all_colours-neutral
            shared={c for c in all_colours if sum(c in s for s in sets)>1}
            if not accents:
                text='The confirmed neutral colours form a cohesive base under the neutral-colour convention.';state='positive';rule='neutral_or_repeated_colours'
            elif len(accents)==1 and all_colours&neutral:
                text='Using '+' and '.join(sorted(all_colours&neutral))+' alongside '+next(iter(accents))+' follows the neutral-and-accent guideline for colour coordination.';state='positive';rule='neutral_or_repeated_colours'
            elif len(all_colours)==1:
                text='The repeated '+next(iter(all_colours))+' gives the pieces colour continuity.';state='positive';rule='neutral_or_repeated_colours'
            else:
                names=sorted(accents);pairs=[pair_value('colour',a,b) for i,a in enumerate(names) for b in names[i+1:]]
                if pairs and all(p is not None and p>=.75 for p in pairs):
                    text='The accent colours are neighbouring or complementary families, which can work as an intentional contrast.';state='positive'
                elif any(p is not None and p<.75 for p in pairs):
                    text='The accent colours create a stronger contrast under this convention. That may be intentional; it is not proof of a clash.';state='mixed'
                    if 'improvement' in kinds:suggestion('For a quieter colour combination, you could try one neutral-coloured piece alongside the accents. This is a hypothetical option, not a wardrobe recommendation.',
                        'Several accent families create stronger contrast under the existing hue convention','colour',colours,('colours',))
                else:text='These colour families are outside the bounded hue comparison; their compatibility is unresolved.';state='unresolved'
                rule='existing_hue_ring_relationships'
            if shared and len(all_colours)>1:text+=' Repeated '+', '.join(sorted(shared))+' helps link the pieces visually.'
            if not complete:text+=' This covers only the pieces with confirmed colours.'
            add('colour',state,text,colours,('colours',),rule,complete=complete)
        elif 'colour_coordination' in kinds:add('colour','unresolved','Confirm colours for at least two pieces to compare their coordination; uncertain colours have not been guessed.',colours,('colours',),'missing_colour_evidence',complete=False)
    if wants('style','style_relationship'):
        styles=rows('style');complete=len(styles)==len(inventory)
        if len(styles)>=2:
            sets=[{s.replace('_',' ') for s in g['style']['values']} for _,g in styles]
            pairs=[pair_value('style',a,b) for i,left in enumerate(sets) for right in sets[i+1:] for a in left for b in right]
            same=all(s==sets[0] and len(s)==1 for s in sets)
            if same:text='The shared '+next(iter(sets[0]))+' styling makes these pieces read as a consistent outfit.';state='positive'
            elif pairs and all(p>=.75 for p in pairs):text='The styles differ but have related appearance directions, so the mix can remain coherent.';state='positive'
            else:
                text='The styles create a stronger contrast rather than one uniform direction. Whether that works depends on the look you want.';state='mixed'
                if data['style_goal']=='continuity' or 'improvement' in kinds:
                    suggestion('If you want a more consistent style, focus on the piece with a different confirmed style label. Consider an alternative only after checking what you actually own.',
                        'Non-adjacent confirmed style labels, with a consistency/improvement goal','style',styles,('style',))
            if not complete:text+=' Other pieces have unconfirmed styles, so this is a partial comparison.'
            add('style',state,text,styles,('style',),'existing_style_adjacency',complete=complete)
        elif 'style_relationship' in kinds:add('style','unresolved','The style relationship remains open because fewer than two pieces have confirmed styles.',styles,('style',),'missing_style_evidence',complete=False)
    if wants('pattern','pattern_relationship'):
        patterns=rows('pattern');complete=len(patterns)==len(inventory)
        if len(patterns)>=2 and all(len(g['pattern']['values'])==1 for _,g in patterns):
            plain=[(n,g) for n,g in patterns if g['pattern']['values']==['plain']];patterned=[(n,g) for n,g in patterns if g['pattern']['values']!=['plain']]
            if plain and len(patterned)==1:
                text='Pairing the plain '+', '.join(g['category'].replace('_',' ') for _,g in plain)+' with the patterned '+patterned[0][1]['category'].replace('_',' ')+' gives the pattern a quieter counterpart.';state='positive';rule='plain_pattern_counterpart'
            elif not patterned:text='The plain pieces keep the pattern combination simple, without competing prints.';state='positive';rule='plain_pattern_counterpart'
            else:
                text='Multiple patterns may compete for attention, but their scale and placement are not confirmed. A clash is not established.';state='unresolved';rule='multiple_patterns_need_scale_and_intent'
                if 'improvement' in kinds:suggestion('If you want a quieter pattern mix, one plain piece is a possible option. Keeping the current mix is also reasonable if the contrast is intentional.',
                    'Multiple confirmed patterns; scale and desired contrast remain unknown','pattern',patterns,('pattern',))
            if not complete:text+=' Pattern details for other pieces remain unconfirmed.'
            add('pattern',state,text,patterns,('pattern','category'),rule,complete=complete)
    if conflicts:
        overall='A stated requirement conflicts with the confirmed outfit'
        improvement=' '.join(dict.fromkeys(r['text'] for r in conflicts))+' Reconsider the conflicting piece against the actual requirement before choosing a change; no replacement has been verified.'
    elif request['unresolved'] or unknown:
        overall='A partial review; some request details need clarification'
        material=any(p.get('attribute')=='material' for r in unknown for p in r['predicates'])
        improvement=('Check the garment label for the requested material if it is available; otherwise keep the material unresolved. Other stated clothing conditions still need their own evidence.' if material else
                     'Clarify the unresolved part of your request or confirm the relevant garment details before relying on a complete assessment.')
    else:
        relevant=[d for d in dimensions if d['dimension']!='requirements']
        occasion=next((d for d in relevant if d['dimension']=='occasion'),None)
        positives=[d for d in relevant if d['state']=='positive'];tensions=[d for d in relevant if d['state']=='tension']
        if occasion and occasion['state']=='positive' and not tensions:
            overall='Yes—this works as an appearance choice for your stated activity or occasion'
        elif tensions:overall='The outfit has an appearance mismatch to consider'
        elif positives and not occasion:overall='The confirmed details work together under these appearance guidelines'
        elif hard and all(r['truth'] is True for r in hard) and not occasion:overall='The confirmed details meet your stated clothing requirement'
        elif positives:overall='The combination has supported strengths; the occasion match is still open'
        else:overall='There is not enough confirmed information for an appearance judgment yet'
        if advice:improvement=' '.join(dict.fromkeys(a['text'] for a in advice))
        elif positives and not tensions:improvement='No major appearance change is needed for the criteria assessed. Keep the combination if it matches the look you want.'
        else:improvement='Confirm the specific unknown detail relevant to your question; you do not need to fill every optional attribute.'
        if any(r['truth'] is True for r in hard) and any(a['dimension']=='occasion' for a in advice):
            advice=[a for a in advice if a['dimension']!='occasion']
            improvement='Your explicit clothing requirement takes priority over the general occasion guideline. Keep that requirement and clarify any competing appearance aim before changing clothes.'
        unmet_optional=[r for r in requirements if r['optional'] and r['truth'] is False]
        if unmet_optional:
            overall+='; your optional preference is not met'
            improvement='If the optional preference still matters to you, use it when considering a change. It is not a mandatory failure, and no alternative garment is assumed available.'
    if full and not any(g['role']=='footwear' for g in inventory) and not (data.get('preview_options') or {}).get('footwear_outside_review'):
        limits.append('Footwear is not recorded, so it is outside this appearance assessment. Include it only if you want it assessed.')
    for row in request['unresolved']:
        limits.append('“'+row['source']['text']+'”: '+row['reason'])
    limits.append('These are explainable styling conventions, not universal fashion rules or verified dress-code, safety, comfort or performance judgments.')
    if unknown:limits.append('Some explicit conditions cannot be established from the confirmed evidence; Unknown is not a conflict.')
    return dict(version=VERSION,policy_sha256=digest(POLICY),source_policy=POLICY,dimensions=dimensions,advice=advice,
                overall=overall,improvement=improvement,limitations=list(dict.fromkeys(limits)),scores=None,
                confirmed_inventory_unchanged=True,publication='appearance_guidance_not_independent_human_validation')
