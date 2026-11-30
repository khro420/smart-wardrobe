"""Versioned confirmed-palette feedback; no recommender or extraction changes."""
from copy import deepcopy
from . import review_feedback_v142 as parent,review_feedback_v141 as natural,review_feedback_v14 as base,review_feedback,review_request_v123 as language,review_requirement_v122,review_colour

VERSION='active-review-request-feedback-1.4.3'
POLICY_VERSION='review-appearance-heuristics-1.2.0'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,colour_policy_sha256=review_colour.POLICY_SHA,
    basis='Owner-authorized complete colour feedback correction; shared pinned hue/neutral policy plus explicit reviewer UI-name adapter',
    exact_requirements_unchanged=True,primary_from_unordered_palette=False,human_validated=False)


def bind(selectors,inventory,refs,attributes=()):return parent.bind(selectors,inventory,refs,attributes,family_reader=review_colour.family)


def _requirement_text(row,inventory,refs,*,attribute='palette_colour',field='colours'):
    cats=[p for p in row['predicates'] if p['attribute']=='category'];colours=[p for p in row['predicates'] if p['attribute']==attribute]
    if row['truth'] is not False or row['quantifier']!='exists' or len(row['predicates'])!=2 or len(cats)!=1 or len(colours)!=1 or len(cats[0]['values'])!=1 or len(colours[0]['values'])!=1:return None
    matches=[(n,g) for n,g in enumerate(inventory,1) if f'item{n}' in row['applicable_items'] and g['category']==cats[0]['values'][0] and base._known(n,g,'category',refs) and base._known(n,g,field,refs)]
    if len(matches)!=1:return None
    n,g=matches[0];target=colours[0]['values'][0];names=natural.join(g[field]['values']);label=natural.name(g)
    text='Your '+label+' '+natural.be(g)+' '+names+', '+('rather than the '+target+' you prefer.' if row['optional'] else 'but you need to wear '+target+' '+label+'.')
    return text,(n,g),target


def evaluate(assessment,inventory,refs,data,*,reference_binder=None):
    resolver=reference_binder or bind
    # The parent handles all established context/style/requirement semantics.
    # Relative colour directions are not saved-style targets for that reader.
    scoped=deepcopy(assessment);scoped['request']['appearance_targets']=[t for t in assessment['request'].get('appearance_targets',[]) if t.get('kind')!='colour']
    value=parent.evaluate(scoped,inventory,refs,data,reference_binder=resolver)
    request=assessment['request'];kinds={i['kind'] for i in request['intents'] if i['covered']}
    hard=[r for r in assessment['requirements'] if not r['optional']];conflicts=[r for r in hard if r['truth'] is False]
    unknown=[r for r in hard if r['truth'] is None];unsafe=bool(hard or request['unresolved'])
    source_errors=any(d['rule']=='source_member_reference_unresolved' for d in value['dimensions'])
    colour_rows=[d for d in value['dimensions'] if d['dimension']=='colour']
    old_colour_unresolved=any(d['state']=='unresolved' for d in colour_rows)
    wants_colour=bool(colour_rows or kinds & {'colour_coordination','colour_preference'})
    # Explicit colour-only components must not accidentally route generic
    # coordination_improvement into style/pattern criticism.
    explicit_other=any(i['kind'] in ('general_appearance','style_relationship','pattern_relationship','style_transformation','layering_relationship') for i in request['intents'] if i['covered'])
    colour_focused=bool(kinds & {'colour_coordination','colour_preference'}) and not explicit_other
    if colour_focused:
        value['dimensions']=[d for d in value['dimensions'] if d['dimension'] in ('colour','occasion','requirements','preservation')]
        value['advice']=[a for a in value['advice'] if a['dimension'] in ('colour','requirements')]
        value.setdefault('routing',{})['colour_focus']=True
        value['limitations']=[s for s in value['limitations'] if not s.startswith(('Some styles are Unknown','Some colours are uncertain'))]
    colours=[]
    if wants_colour and not source_errors:
        scopes=[s for s in request.get('comparison_scopes',[]) if s['kind']=='selected_members' and set(s['kinds']) & {'general_appearance','colour_coordination','coordination_improvement'}]
        selected=[];scope=None
        if scopes:
            for scope in scopes:
                members,error=resolver(scope['selectors'],inventory,refs)
                if error:source_errors=True;break
                selected.extend(members)
            selected=list({g['id']:(n,g) for n,g in selected}.values())
        else:selected=list(enumerate(inventory,1))
        if not source_errors:
            subrefs={f'item{index}.'+key.split('.',1)[1]:deepcopy(ref) for index,(n,g) in enumerate(selected,1) for key,ref in refs.items() if key.startswith(f'item{n}.')}
            row=review_colour.evaluate([g for n,g in selected],subrefs)
            aliases={f'item{index}':f'item{n}' for index,(n,g) in enumerate(selected,1)}
            def alias(key):return aliases.get(key.split('.')[0],key.split('.')[0])+'.'+key.split('.',1)[1]
            row['evidence_refs']=[alias(k) for k in row['evidence_refs']]
            for p in row['projection']:p['evidence_ref']=alias(p['evidence_ref'])
            if scope:row['comparison_scope']=deepcopy(scope)
            value['dimensions']=[d for d in value['dimensions'] if d['dimension']!='colour'];value['dimensions'].insert(0,row);colours=[row]
    colour=colours[0] if colours else None
    requests={i.get('relationship') for i in request['intents'] if i['kind']=='colour_coordination' and i.get('relationship')}
    if colour:
        if requests & {'brightness','balance','similarity','contrast','amount'}:
            notes=[]
            if 'brightness' in requests:notes.append('Colour names alone do not establish brightness or saturation, so I cannot tell whether the pieces are too bright together.')
            if 'balance' in requests:notes.append('Colour placement and area coverage are not recorded, so visual balance is not fully assessable.')
            if 'similarity' in requests:notes.append('Related colours can repeat intentionally; whether they are too similar depends on your desired look, not a required clothing rule.')
            if requests & {'contrast','amount'}:notes.append('Exact contrast and visual busyness also depend on shade intensity, placement and coverage, which are not established by these names.')
            colour['text']+=' '+' '.join(notes);colour['requested_precision_assessment']=None
            if 'contrast' in requests and colour['state']=='positive':colour['text']+=' These family relationships do not establish a colour clash.'
        other_concerns=any(d['dimension']!='colour' and d['state'] in ('mixed','tension','unresolved') for d in value['dimensions'])
        if (colour_focused or old_colour_unresolved and not other_concerns) and not conflicts and not unknown and not request['unresolved'] and not request['occasions']:
            value['overall']=('These colours can work as an earthy combination.' if colour['relation']=='earthy' else 'These colours have a compatible neutral base.' if colour['relation'] in ('neutral_base','neutral_accent') else 'These colours share a related direction.' if colour['relation'] in ('related','analogous') else 'These colours create contrast, which can be intentional.' if colour['state']=='mixed' else 'The colour names are confirmed, but a full comparison is still limited.')
            if requests & {'brightness','balance'}:value['overall']='I can compare the colour families, but not exact '+('brightness.' if 'brightness' in requests else 'visual balance.')
            elif 'contrast' in requests and colour['state']=='positive':value['overall']='No colour-family clash is established here; exact contrast is not measured.'
        if not unsafe and not source_errors and colour['complete'] and colour['state'] in ('positive','mixed'):
            if colour_focused:value['improvement']='This combination already has a clear colour direction; a change is optional.' if colour['state']=='positive' else 'Keep the contrast if it is intentional; a quieter palette is an optional direction.'
            elif old_colour_unresolved and not value['advice'] and not any(d['state']=='unresolved' for d in value['dimensions']):value['improvement']='You can keep this colour combination if it matches the look you want.'
    protected={i for r in value.get('restriction_bindings',[]) if r['state']=='bound' for i in r['garment_ids']}
    unresolved_keep=any(r['state']!='bound' for r in value.get('restriction_bindings',[]))
    safe=not unsafe and not source_errors and not unresolved_keep
    def suggestion(text,n,g,reason,target=None):
        if not safe or g['id'] in protected or not base._known(n,g,'category',refs) or not base._known(n,g,'colours',refs):return
        value['advice']=[dict(text=text,reason=reason,dimension='colour',garment_ids=[g['id']],
            evidence_refs=[f'item{n}.category',f'item{n}.colours'],hypothetical=True,verified_alternative=False,
            proposed_colour=target,policy_version=POLICY_VERSION)]
        value['improvement']=text
    preferences=[t for t in request.get('appearance_targets',[]) if t.get('kind')=='colour']
    for preference in preferences:
        scope=preference['scope'];selected,error=resolver(scope['selectors'],inventory,refs) if scope['kind']=='members' else (list(enumerate(inventory,1)),None)
        direction=preference['value'];label=natural.join(natural.name(g) for n,g in selected)
        text='Your preference is for '+direction+' '+('colours for your '+label if selected else 'colours')+'. It is optional, not a mandatory colour requirement.'
        limit='Colour names do not establish exact lightness or saturation, so I have not measured this preference against your current garment.'
        value['dimensions'].append(dict(dimension='colour_preference',state='recorded_preference',text=text+' '+limit,source=deepcopy(preference['source']),garment_ids=[g['id'] for n,g in selected],evidence_refs=[f'item{n}.colours' for n,g in selected if base._known(n,g,'colours',refs)],rule='source_bound_relative_colour_preference',mandatory=False,display=True,truth=None))
        if not conflicts and not unknown:value['overall']='Your '+direction+' colour preference is recorded; it is not a requirement.'
        if error:value['improvement']='Which garment should the colour preference apply to? Its identity is not certain.'
        elif selected and safe:
            n,g=next(((n,g) for n,g in selected if g['id'] not in protected and base._known(n,g,'colours',refs)),(None,None))
            if g:
                option={'darker':'navy or a deeper green','lighter':'white or a lighter shade of the current colour','brighter':'a brighter shade of a colour you like','more muted':'a more muted shade of a current colour','less colourful':'a neutral-coloured alternative','less colorful':'a neutral-coloured alternative','more neutral':'a neutral colour such as white, grey or navy'}.get(direction)
                if option:suggestion('If you still prefer '+direction+' colours, you could try '+option+' for your '+natural.name(g)+'. This is an option to look for; it has not been measured against your current garment.',n,g,'Explicit optional relative colour direction')
    improve=bool(kinds & {'improvement','coordination_improvement'}) and colour_focused
    if improve and colour and colour['complete'] and safe:
        selected_ids=set(colour['garment_ids']);candidates=[(n,g) for n,g in enumerate(inventory,1) if g['id'] in selected_ids and g['id'] not in protected and base._known(n,g,'colours',refs)]
        if candidates:
            n,g=next(((n,g) for n,g in candidates if g['role']=='upper'),candidates[0])
            # Existing shared neutral options, without inventing wardrobe stock.
            options=[c for c in review_colour.policy()['neutral_colours'] if c in review_colour.COLOURS and c not in g['colours']['values']]
            options=[v for v in ('white','navy','grey') if v in options]
            if options:
                opening='The current colour combination does not need fixing. ' if colour['state']=='positive' else ''
                keep=' Keep your '+natural.join(natural.name(x) for x in inventory if x['id'] in protected)+'.' if protected else ''
                suggestion(opening+'If you want '+('variation' if colour['state']=='positive' else 'a quieter colour mix')+', consider '+' or '.join(options[:2])+' for your '+natural.name(g)+'.'+keep+' This is a hypothetical alternative, not a garment I know you own.',n,g,'Requested colour improvement with a confirmed palette; optional neutral alternative',options[0])
    # Preserve all comparator results and scope; change only grounded prose and
    # one simple hypothetical option when no sibling condition could conflict.
    for row in assessment['requirements']:
        result=_requirement_text(row,inventory,refs)
        if result is None:continue
        text,(n,g),target=result
        for d in value['dimensions']:
            if d.get('requirement_identity')==row['identity_sha256']:d.update(text=text,display=True)
        if not row['optional'] and len(hard)==1 and len(assessment['requirements'])==1 and not request['unresolved']:
            if g['id'] not in protected and not unresolved_keep:
                value['improvement']='Consider '+('a '+target+' pair' if natural.plural(g) else 'a '+target+' '+natural.name(g))+' instead. The colour and clothing type match this stated condition; a replacement still needs your confirmation.'
                value['advice']=[dict(text=value['improvement'],reason='Single exact category-and-palette requirement conflict',dimension='requirements',garment_ids=[g['id']],evidence_refs=[f'item{n}.category',f'item{n}.colours'],hypothetical=True,verified_alternative=False,proposed_colour=target,policy_version=POLICY_VERSION)]
            else:value['improvement']='You asked to keep this garment, so I have not suggested replacing it. Decide which of your conflicting goals should take priority.'
    if colour and colour['state']=='unresolved' and not preferences and not conflicts and not unknown:
        value['improvement']='Check the specific missing or uncertain colour detail if possible; leave it Unknown rather than guess.' if any(not r['confirmed'] for r in colour['projection']) else 'The named colours are retained. Shade intensity or component hues would be needed for a more precise judgment.'
    unsupported=[r for r in request['unresolved'] if r['kind']=='unsupported_colour_condition']
    if unsupported:
        text='I cannot verify this exact colour condition with the current requirement vocabulary: '+natural.join(v for r in unsupported for v in r['colour_names'])+'. Your stated condition is retained; I have not substituted a broader colour family.'
        value['improvement']=text
        for c in value['clarifications']:
            if any(c.get('source')==r['source'] for r in unsupported):c['text']=text
    for a in value['advice']:a['policy_version']=POLICY_VERSION
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    return value


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    return review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=base.parent.CompiledReviewClause,requirement_reader=review_requirement_v122)
