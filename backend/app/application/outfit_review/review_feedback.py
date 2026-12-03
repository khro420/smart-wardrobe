"""Separate review questions, source facts, context guidance and hard conditions.

Reuses existing E14/E15 comparison, E6 relationships, 18-context appearance
registry and requirement comparator. No recognition, ranking or numeric scores.
"""
from copy import deepcopy
import json
from . import review_request as language, requirement_coverage as coverage
from . import review_requirements
from .partial_appearance import colour_links
from .attribute_applicability import applicable

VERSION='active-review-request-feedback-1.2.0'


def outfit_findings(inventory,refs,layers):
    """Bounded whole-inventory facts, not new fashion/occasion eligibility rules."""
    known=[(n,g) for n,g in enumerate(inventory,1) if refs[f'item{n}.category']['state']=='confirmed' and refs[f'item{n}.role']['state']=='confirmed']
    roles={g['role'] for _,g in known}
    complete='one_piece' in roles or {'upper','lower'}<=roles
    names=[g['category'].replace('_',' ') for _,g in known]
    findings=[]
    if names:
        findings.append(dict(kind='combination',state='recorded',text='Your outfit combines '+', '.join(names)+'.',
            garment_ids=[g['id'] for _,g in known],evidence_refs=[f'item{n}.{f}' for n,_ in known for f in ('category','role')],
            base_combination_recorded=complete,suitability=None))
    colours=[(n,g) for n,g in known if g['colours']['state']=='observed' and 'multicoloured' not in g['colours']['values']]
    for index,(n,left) in enumerate(colours):
        for m,right in colours[index+1:]:
            a,b=set(left['colours']['values']),set(right['colours']['values'])
            shared=sorted(a&b);different=sorted(a^b)
            if not shared and not different:continue
            text=(', '.join(shared).capitalize()+(' is' if len(shared)==1 else ' are')+' recorded in the '+left['category'].replace('_',' ')+' and '+right['category'].replace('_',' ')+'. ') if shared else ''
            if different:text+=('The other recorded colours differ: '+', '.join(different)+'.')
            findings.append(dict(kind='colour_relationship',state='recorded',text=text.strip(),garment_ids=[left['id'],right['id']],evidence_refs=[f'item{n}.colours',f'item{m}.colours'],aesthetic_verdict=None))
    styles=[(n,g) for n,g in known if g['style']['state']=='observed' and g['style']['values']]
    if len(styles)>=2:
        groups={tuple(sorted(g['style']['values'])) for _,g in styles}
        text=('These pieces share '+', '.join(next(iter(groups)))+' style labels.' if len(groups)==1 else 'These pieces have different style labels; an intentional mix is not automatically a mismatch.')
        findings.append(dict(kind='style_relationship',state='recorded',text=text,garment_ids=[g['id'] for _,g in styles],evidence_refs=[f'item{n}.style' for n,_ in styles],complete=len(styles)==len(inventory),aesthetic_verdict=None))
    patterns=[(n,g) for n,g in known if g['pattern']['state']=='observed' and g['pattern']['values']]
    if len(patterns)>=2:
        shared=set.intersection(*(set(g['pattern']['values']) for _,g in patterns))
        text=('The recorded patterns share '+', '.join(sorted(shared))+'.' if shared else 'The pieces have different recorded patterns; that alone does not establish a clash.')
        findings.append(dict(kind='pattern_relationship',state='recorded',text=text,garment_ids=[g['id'] for _,g in patterns],evidence_refs=[f'item{n}.pattern' for n,_ in patterns],aesthetic_verdict=None))
    by_id={g['id']:g for g in inventory}
    for layer in layers:
        if layer.get('wearer_confirmed') is True and layer['over'] in by_id and layer['under'] in by_id:
            findings.append(dict(kind='layering',state='recorded',text=by_id[layer['over']]['category'].replace('_',' ')+' is worn over '+by_id[layer['under']]['category'].replace('_',' ')+'.',garment_ids=[layer['over'],layer['under']],evidence_refs=[],source='explicit_user_layer_confirmation'))
    return findings


def _inventory(result,data):
    refs=deepcopy(result['assessment']['fixture_references'])
    inventory=result['assessment']['inventory']
    for n,g in enumerate(data['garments'],1):
        for field in ('sleeve_length','sleeve_state'):
            fact=g.get(field)
            if fact and applicable(field,g['role']) is True:
                refs[f'item{n}.{field}']=dict(kind='visual',state='confirmed' if fact['state']=='observed' else fact['state'],
                    value=fact['values'],garment_ids=[g['id']],origin='authenticated_user_inventory_confirmation')
    return dict(inventory=[dict(alias=f'item{n}',id=g['id'],label=g['category'].replace('_',' ')) for n,g in enumerate(inventory,1)],
        facts={key:ref['value'] for key,ref in refs.items() if ref['state']=='confirmed'},
        references=refs,confirmation_sha256=coverage.digest(data['garments']))


def _requirement_results(request,c,projections=None,*,clause_model=None,requirement_reader=None):
    from .occasion import Occasion
    comparator=requirement_reader or review_requirements
    records=[]
    for clause in request['clauses']:
        source=clause['source'];document=clause['document'];raw=request['sources'][source['field']]
        encoded=json.dumps(dict(source={k:source[k] for k in ('start','end','text')},request=document['request'],
            hard_intent=document.get('hard_intent'),optional=document.get('optional')),sort_keys=True)
        occasion=(clause_model or Occasion)(original_text=raw,context='review_request',role='unspecified',dress_code=None,formality=None,
            grammar=document.get('grammar_version','existing_typed_compiler'),interpretation_sha256=document.get('revision') or coverage.digest(document),requirements=(encoded,))
        catalog=comparator.catalog(occasion,c)
        if projections is not None:projections.append(catalog)
        for entry in catalog['requirements']:
            truth,reason=comparator.comparison(entry,c)
            record={**entry,'source':{**entry['source'],'field':source['field']},'truth':truth,'reason':reason,
                'disposition':'unresolved' if truth is None else 'supported_alignment' if truth else 'supported_conflict'}
            record['text']=_explain_requirement(record,c)
            if clause.get('question_kind')=='confirmed_inventory_presence_not_wearer_obligation':
                record['assessment_purpose']='inventory_question'
                record['text']=('The confirmed outfit contains the clothing details in your question' if truth is True else 'The confirmed outfit does not contain the clothing details in your question' if truth is False else 'The confirmed information cannot settle the clothing details in your question')+': '+source['text']+'. This question is not a requirement to change clothes.'
            records.append(record)
    # Conditions encoded with the occasion are just as authoritative as those
    # in the separate requirements box. Preserve complete OR/negated groups.
    for event in request['occasions']:
        value=event['interpretation']
        if not (value.get('requirements') or value.get('dress_code') or value.get('formality')):continue
        from .activity_occasion import ActivityOccasion
        reader=ActivityOccasion if value['version']=='outfit-review-occasion-1.1.0' else Occasion
        if value['version']=='outfit-review-shared-occasion-1.0.0':
            from .shared_occasion_adapter import SharedReviewOccasion
            reader=SharedReviewOccasion
        # Stored interpretations are JSON: strict tuple fields must be read
        # through the versioned JSON reader, retaining its identity validation.
        model=reader.model_validate_json(json.dumps(value))
        catalog=comparator.catalog(model,c)
        if projections is not None:projections.append(catalog)
        for entry in catalog['requirements']:
            truth,reason=comparator.comparison(entry,c)
            record={**entry,'source':{**entry['source'],'field':event['source']['field']},'truth':truth,'reason':reason,
                'disposition':'unresolved' if truth is None else 'supported_alignment' if truth else 'supported_conflict'}
            record['text']=_explain_requirement(record,c);records.append(record)
    return records


def _explain_requirement(record,c):
    label='Optional preference' if record['optional'] else 'Requirement'
    targets=', '.join('/'.join(str(v).lower() if isinstance(v,bool) else v for v in p.get('values',[])) for p in record['predicates'])
    if targets:label+=' ('+('avoid matching ' if record['quantifier']=='none' else '')+targets+')'
    source=record['source']['text']
    if record['truth'] is None:
        return label+' “'+source+'” cannot yet be checked from the confirmed details. Missing or unsupported evidence does not mean the outfit fails it.'
    names={i['alias']:i['label'] for i in c['inventory']}
    details=[]
    for ref in record['evidence_refs']:
        alias,field=ref.split('.')
        if field!='role':details.append(names[alias]+' ('+', '.join(c['facts'][ref])+')')
    effect='aligns with' if record['truth'] else 'conflicts with'
    return label+' “'+source+'” '+effect+' the confirmed details'+(': '+', '.join(details) if details else '')+'. This does not certify event compliance.'


def context_guidance(event,inventory):
    """Project only already approved simple style predicates; do not bypass
    complex evidence contracts or invent a dress code for a broad activity."""
    from app.application.recommendation.context_policy_registry import ContextPolicyRegistry
    registry=ContextPolicyRegistry.load(bundle_id='context_18_v1')
    binding=registry.binding_for(event['context'])
    empty=dict(state='unresolved',policy=None,evidence_refs=[],garment_ids=[],text=None)
    if not binding:return empty
    if event['role'] not in binding.roles:return empty
    predicates=[p for p in binding.predicates if p.dress_code is None and (p.role is None or p.role==event['role'])]
    # Owner appearance observations, source qualification and unknown negative
    # declarations cannot be reconstructed from category names. Fail closed.
    if len(predicates)!=1 or predicates[0].operator not in ('saved_style_in','reviewed_style_in','reviewed_style_equals'):
        return empty
    rule=predicates[0];allowed=rule.value if isinstance(rule.value,tuple) else (rule.value,)
    allowed={s.replace(' ','_') for s in allowed}
    rows=[(n,g) for n,g in enumerate(inventory,1) if g['role'] in ('upper','lower','one_piece','outerwear')]
    known=[(n,g) for n,g in rows if g['style']['state']=='observed' and len(g['style']['values'])==1]
    outside=[g for _,g in known if g['style']['values'][0] not in allowed]
    state='partial' if len(known)!=len(rows) or not rows or any(g['role']=='unknown' for g in inventory) else 'tension' if outside else 'alignment'
    labels=', '.join(sorted(s.replace('_',' ') for s in allowed))
    text=('Your confirmed style labels fit the existing '+labels+' appearance guideline for this occasion.' if state=='alignment' else
        'Some confirmed style labels fall outside the limited '+labels+' appearance guideline; this alone does not make the outfit unsuitable.' if state=='tension' else
        'The existing appearance guideline uses '+labels+' style labels; some relevant garment styles are not confirmed.')
    return dict(state=state,policy=dict(registry=registry.version,sha256=registry.hash,binding=binding.identifier,predicate=rule.identifier),
        evidence_refs=[f'item{n}.style' for n,_ in known],garment_ids=[g['id'] for _,g in known],text=text,
        inferred_requirement=False,venue_compliance=False)


def build(record,candidate,baseline,data,image_sha,*,request_reader=None,assessment_version=None,appearance_reader=None,compiled_clause_model=None,requirement_reader=None):
    from app.development.outfit_review_pilot.occasion_view import real_feedback
    result=deepcopy(real_feedback(record,candidate,baseline,data,image_sha))
    if result is None:return None
    reader=request_reader or language
    version=assessment_version or VERSION
    result['version']=version
    request=reader.interpret(data['goal'],data['occasion'],data['requirements'])
    reader.validate(request,dict(goal=data['goal'],occasion=data['occasion'],requirements=data['requirements']))
    c=_inventory(result,data);inventory=result['assessment']['inventory'];refs=c['references']
    projections=[]
    requirements=_requirement_results(request,c,projections,clause_model=compiled_clause_model,requirement_reader=requirement_reader)
    links=colour_links(result);events=request['occasions']
    extension=dict(version=version,request=request,requirements=requirements,requirement_projections=projections,context=None,category_signal=None,
        style_relationship=None,colour_links=links,suggestions=[],overall_suitability=None,evidence_references=refs)
    result['review_assessment']=extension
    extension['outfit_findings']=findings=outfit_findings(inventory,refs,data['layers'])
    why=[];limits=['This is appearance feedback. Safety, comfort, performance and venue compliance have not been verified.']
    suggestions=extension['suggestions'];unresolved=request['unresolved']
    mandatory_conflicts=[r for r in requirements if not r['optional'] and r['truth'] is False]
    mandatory_unknown=[r for r in requirements if not r['optional'] and r['truth'] is None]
    for row in requirements:why.append(row['text'])
    original=result['assessment']['styling_assessment']
    comparison=result['assessment']['appearance_comparison']
    if comparison['target_style'] and comparison['truth'] in (True,False):
        why.insert(0,result['presentation']['explanation'])
    elif comparison['target_style']:
        limits.append('The explicitly selected appearance target still needs relevant confirmed garment styles; Unknown does not establish a mismatch.')
    if mandatory_conflicts or original=='recorded_requirement_mismatch':
        verdict='A stated requirement conflicts with the confirmed details'
        suggestions.append(dict(kind='requirement_check',text='Check the stated requirement before changing clothes. Recheck the specific conflicting garment details; no replacement has been verified.',
            reason='Independently compared explicit requirement conflict',requirements=[r['identity_sha256'] for r in mandatory_conflicts],
            evidence_refs=sorted({key for r in mandatory_conflicts for key in r['evidence_refs']})))
    elif mandatory_unknown or unresolved:
        verdict='A partial review; some request details need clarification'
    else:verdict='A partial appearance review'
    missing={}
    for row in mandatory_unknown:
        for predicate in row['predicates']:
            field,_=coverage._field(predicate)
            if field not in ('style','pattern','colours','sleeve_length'):continue
            for alias in row['applicable_items']:
                key=alias+'.'+field
                if key not in c['facts']:
                    item=next(i for i in c['inventory'] if i['alias']==alias)
                    missing.setdefault(field,[]).append(item)
    for field,items in missing.items():
        items=list({i['id']:i for i in items}.values())
        suggestions.append(dict(kind='clarify_attribute',attribute=field,garment_ids=[i['id'] for i in items],evidence_refs=[],
            text='If you can check it, confirm the '+field.replace('_',' ')+' of the '+', '.join(i['label'] for i in items)+'; otherwise keep it Unknown.',
            reason='An explicit condition needs a confirmed attribute, not a model guess'))
    if events and not any(r['source']['field']=='occasion' or 'event meanings' in r['reason'] for r in unresolved):
        event=events[-1]['interpretation']
        context=context_guidance(event,inventory);extension['context']=context
        if context['text']:why.append(context['text'])
        else:
            activity=(event.get('activity') or {}).get('text') or event['original_text']
            why.append('For “'+activity+'”, the clothing combination and recorded attributes can be described, but category names alone do not establish the full appearance match. Any specific clothing requirement should be checked separately.')
        jerseys=[(n,g) for n,g in enumerate(inventory,1) if g['category']=='jersey' and g['role']=='upper'
            and refs[f'item{n}.category']['state']=='confirmed']
        if event.get('activity_class')=='athletic_activity' and event['role'] in ('participant','player') and jerseys:
            extension['category_signal']=dict(rule='confirmed-jersey-active-sport-cue-1.0.0',garment_ids=[g['id'] for _,g in jerseys],
                evidence_refs=[f'item{n}.category' for n,_ in jerseys],whole_outfit_judgment=False)
            why.append('The confirmed jersey provides a sporty appearance cue relevant to participating in this activity. Other garments and physical suitability are not established by that category alone.')
            if not mandatory_conflicts and not mandatory_unknown and not unresolved and original!='recorded_requirement_mismatch':verdict='A sporty appearance cue, with limits'
    # Describe the complete combination even when a category is generic or
    # style is Unknown. Do not promote generic categories into athletic labels.
    for finding in findings:why.append(finding['text'])
    if findings and not mandatory_conflicts and not mandatory_unknown and not unresolved and original!='recorded_requirement_mismatch' and extension['category_signal'] is None:
        verdict='Your outfit combination, with an appearance check still open'
        if extension['context'] and extension['context']['state']=='alignment':verdict='The recorded appearance fits the occasion guideline'
    if any(f['kind']=='colour_relationship' for f in findings):
        limits.append('Shared or different colours describe the combination; they do not prove harmony or a clash.')
    kinds={i['kind'] for i in request['intents'] if i['covered']}
    if 'colour_coordination' in kinds or data['palette_goal']=='coordination':
        missing=[g for g in inventory if g['colours']['state']!='observed']
        if missing:
            names=', '.join(g['category'].replace('_',' ') for g in missing)
            suggestions.append(dict(kind='clarify_colour',garment_ids=[g['id'] for g in missing],evidence_refs=[],
                text='Confirm the colours of the '+names+' if you can; otherwise leave them Unknown.',reason='Requested colour comparison lacks confirmed garment-specific colours'))
        why.append('Confirmed colour links and differences describe the combination; they do not by themselves establish harmony or a clash.')
    known=[(n,g) for n,g in enumerate(inventory,1) if g['style']['state']=='observed' and g['style']['values']]
    if 'style_relationship' in kinds or data['style_goal']!='not_requested':
        groups={tuple(sorted(g['style']['values'])) for _,g in known}
        complete=len(known)==len(inventory)
        text=('The confirmed garments share '+', '.join(next(iter(groups)))+' saved style labels.' if complete and len(groups)==1 else
            'The confirmed garments have differing style labels. Mixing styles is not automatically a problem.' if complete else
            'Some garment styles are Unknown, so the complete style relationship remains unresolved.')
        extension['style_relationship']=dict(text=text,evidence_refs=[f'item{n}.style' for n,_ in known],garment_ids=[g['id'] for _,g in known],aesthetic_verdict=None)
        why.append(text)
    if unresolved:
        details=[]
        for entry in unresolved:
            snippet=entry['source']['text'];detail=snippet+' — '+entry['reason']
            if detail not in details:details.append(detail)
        limits.extend(details)
        if not mandatory_conflicts:suggestions.append(dict(kind='clarify_request',text='Clarify the unresolved part of your request before relying on a complete verdict.',sources=[r['source'] for r in unresolved],evidence_refs=[]))
    if mandatory_unknown:limits.append('Some explicit clothing conditions cannot be established from the confirmed visual attributes; Unknown is not a conflict.')
    if any(g['colours']['state']!='observed' for g in inventory):limits.append('Some colours remain Unknown or uncertain; possible values have not been treated as confirmed.')
    if not why:why.append('Your confirmed garment details are recorded, but no supported appearance or requirement comparison is established yet.')
    if not suggestions:
        improvement='No specific clothing change is justified by the available evidence.'
        if events and not extension['category_signal'] and extension['context'] and extension['context']['state']=='unresolved':
            improvement='To make the occasion check more specific, add any clothing requirement you were actually given. You can also review the visible colour and style suggestions; leave anything you cannot verify Unknown.'
        elif events and extension['context'] and extension['context']['state']=='partial':
            improvement='If you can identify the appearance you want or the styles of these pieces, add that detail to make the occasion comparison more specific. You do not need to fill every optional field.'
        if 'improvement' in kinds:improvement+=' No alternative garment has been verified, so I cannot recommend a replacement.'
    else:improvement=' '.join(dict.fromkeys(s['text'] for s in suggestions))
    result['presentation']=dict(summary=verdict,explanation=' '.join(dict.fromkeys(why)),improvement=improvement,
        uncertainties=list(dict.fromkeys(limits)),colour_note=None,appearance_only=True,synthetic=False)
    from .appearance_evaluation import evaluate
    evaluation=(appearance_reader or evaluate)(extension,inventory,refs,data)
    extension['appearance_evaluation']=evaluation
    result['presentation']=dict(summary=evaluation['overall'],
        explanation=' '.join(d['text'] for d in evaluation['dimensions']),improvement=evaluation['improvement'],
        uncertainties=evaluation['limitations'],colour_note=None,appearance_only=True,synthetic=False)
    return result
