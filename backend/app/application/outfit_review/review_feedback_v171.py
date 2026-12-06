"""Typed, evidence-specific current feedback; the 1.7.0 builder stays frozen."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from . import review_feedback_v17 as previous, review_reference as reference
from .review_feedback_v141 import join, name
from app.application.nlp.specialist_clarification import specialist_interview

VERSION='active-review-request-feedback-1.7.1'
POLICY_VERSION='review-consolidated-appearance-1.0.1'
STALE_OCCASION='Colour or style coordination does not settle the unanswered occasion-suitability question. No event dress code or required replacement has been inferred.'


def ordinary_interview(request):
    return any(d.get('kind')=='provisional_interview_convention'
        for e in request.get('occasions',[]) for d in e['interpretation'].get('shared_proposal',{}).get('analysis',{}).get('context_details',[]))


def label(n,g,refs):
    colours=reference.fact(n,g,'colours',refs)
    return (join(colours)+' ' if colours and 'multicoloured' not in colours else '')+name(g)


def missing_details(result):
    """Information to establish a typed unknown, never a new garment prediction."""
    assessment=result['review_assessment'];refs=assessment['evidence_references'];inventory=result['assessment']['inventory']
    needed={}
    def need(n,g,field):
        values=reference.fact(n,g,field,refs)
        if not values or field in ('category','role') and values==['unknown'] or field=='colours' and 'multicoloured' in values:
            needed.setdefault(field,[]).append((n,g))
    for row in assessment['objective_outcomes']:
        if row['state']!='unresolved':continue
        fields=('style',) if row['objective'] in ('appearance','dress_code','style_goal') else ('colours',) if row['objective']=='palette_goal' else ()
        if row['objective']=='occasion':
            missing=row.get('unresolved_inputs',{})
            for n,g in enumerate(inventory,1):
                if g['id'] in missing.get('garment_style_ids',[]):need(n,g,'style')
                if g['id'] in missing.get('garment_identity_ids',[]):need(n,g,'category')
        else:
            if row['objective'] in ('style_goal','palette_goal') and len(inventory)<2:
                continue  # One piece needs a second piece, not invented attributes.
            for n,g in enumerate(inventory,1):
                if g['id'] not in row.get('garment_ids',[g['id']]):continue
                need(n,g,'role')
                for f in fields:need(n,g,f)
    aliases={'primary_colour':'colours','palette_colour':'colours'}
    for r in assessment['requirements']:
        if r['truth'] is not None:continue
        for n,g in enumerate(inventory,1):
            if f'item{n}' not in r.get('applicable_items',[]):continue
            for predicate in r['predicates']:need(n,g,aliases.get(predicate['attribute'],predicate['attribute']))
            if r.get('scope_uncertain'):need(n,g,'role')
    messages=[];records=[]
    titles={'colours':'colours','style':'style','role':'wearing role','category':'clothing type','sleeve_length':'sleeve length','sleeve_state':'sleeve position'}
    for field,garments in needed.items():
        garments=list({g['id']:(n,g)for n,g in garments}.values())
        def garment_label(n,g):
            if g['category']=='unknown':return 'clothing item '+str(n)
            if sum(other['category']==g['category']for other in inventory)>1:return name(g)+' (item '+str(n)+')'
            return name(g)
        target=join('your '+garment_label(n,g)for n,g in garments)
        messages.append('Confirm the '+titles.get(field,field.replace('_',' '))+' of '+target+' if you can.')
        records.extend(dict(garment_id=g['id'],attribute=field,evidence_ref=f'item{n}.{field}')for n,g in garments)
    return messages,records


def concise_options(result):
    """Keep the old advice eligibility and protection gates; format its options."""
    a=result['review_assessment'];e=a['appearance_evaluation'];inventory=result['assessment']['inventory'];refs=a['evidence_references']
    hard=[r for r in a['requirements'] if not r['optional'] and r.get('assessment_purpose')!='inventory_question']
    sentences=[];seen=set();chosen=[]
    for option in e['advice']:
        if option.get('kind')!='conditional_objective_option':
            sentences.append(option['text']);chosen.append(option);continue
        target,field=option['target'],option['changed_attribute'];key=(target,field)
        if target=='intentional_contrast' and key in seen:continue
        seen.add(key)
        g=next(g for g in inventory if g['id']==option['garment_ids'][0]);n=inventory.index(g)+1
        current=label(n,g,refs);styles=reference.fact(n,g,'style',refs)
        if target=='intentional_contrast':
            text='For the '+('colour' if field=='colours' else 'style')+' contrast you want, consider the same type of '+name(g)+' in a different '+('colour' if field=='colours' else 'style')+' instead of your '+current+'.'
        else:
            styled=(join(s.replace('_',' ')for s in styles)+' ' if styles else '')+current
            text='Consider '+target.replace('_',' ')+' '+current+' instead of your '+styled+'.'
        changing={gid for proposed in e['advice']if proposed.get('changed_attribute')==field and proposed.get('target')==target for gid in proposed['garment_ids']}
        kept=[other for k,other in enumerate(inventory,1)if other['id']!=g['id'] and other['id'] not in changing and reference.fact(k,other,'category',refs)]
        if target=='intentional_contrast':kept=[other for k,other in enumerate(inventory,1)if other['id']!=g['id'] and reference.fact(k,other,'category',refs)]
        # State preservation of the existing reference, never guarantee a new pair.
        if kept:text+=' Keep your current '+join(name(other)for other in kept)+' as the reference.'
        relevant=[r for r in hard if f'item{n}' in r.get('applicable_items',[])]
        extra=sorted({p['attribute'].replace('_',' ')for r in relevant for p in r['predicates']if p['attribute'] not in ('category','primary_colour','palette_colour','style')})
        if extra:text+=' Keep the required '+join(extra)+' details too.'
        if hard and any(p['operator'] not in ('in','contains_any') or r.get('quantifier') in ('none','not_all') for r in hard for p in r['predicates']):
            text+=' Keep all stated exclusions and requirements when choosing an option.'
        chosen.append(dict(option,text=text,garment_label=current))
        sentences.append(text)
    if chosen and any(o.get('kind')=='conditional_objective_option'for o in chosen):
        sentences.append('These are options to look for, not verified items in your wardrobe; reassess the full outfit afterward.')
    return chosen,' '.join(dict.fromkeys(sentences))


def refine(original):
    result=deepcopy(original);a=result['review_assessment'];e=a['appearance_evaluation'];p=result['presentation']
    request=a['request'];inventory=result['assessment']['inventory'];refs=a['evidence_references']
    ordinary=ordinary_interview(request)
    for d in e['dimensions']:
        if d.get('objective')=='occasion' and ordinary:
            d['text']=d['text'].replace('job interview','interview').replace('Job interview','Interview')
        if d['dimension']=='colour' and d.get('relation')=='neutral_base':
            colours=list(dict.fromkeys(v for n,g in enumerate(inventory,1)for v in reference.fact(n,g,'colours',refs) or []))
            if colours:
                noun=join(colours);d['text']=noun[0].upper()+noun[1:]+(' forms' if len(colours)==1 else ' form')+' a simple neutral base.'
                repeated=[v for v in colours if sum(v in (reference.fact(n,g,'colours',refs)or [])for n,g in enumerate(inventory,1))>1]
                if repeated:d['text']+=' Repeated '+join(repeated)+' links the pieces at the colour level.'
    # objective_outcomes is a separate deep copy in some archived wire results.
    for collection in (a['objective_outcomes'],e.get('objective_outcomes',[])):
        for row in collection:
            if ordinary and row['objective']=='occasion':row['text']=row['text'].replace('job interview','interview').replace('Job interview','Interview')
    occasions=[d for d in a['objective_outcomes']if d['objective']=='occasion']
    confirmed_styles=all(reference.fact(n,g,'style',refs)for n,g in enumerate(inventory,1))
    limits=[]
    for text in e['limitations']:
        if text==STALE_OCCASION:continue
        if confirmed_styles and 'using saved labels, which may be unreviewed' in text:
            text='This uses your confirmed garment labels and a project appearance convention, not independently validated fashion judgment or verified event compliance.'
        limits.append(text)
    if occasions:
        if all(d['state']=='alignment'for d in occasions):limits.append("Your outfit matches the suggested appearance, but the event's actual dress code has not been verified.")
        elif any(d['state']=='unresolved'for d in occasions):limits.append('Occasion appearance remains unresolved where confirmed evidence is missing; actual event clothing instructions are also unverified.')
        elif any(d['state']=='tension'for d in occasions):limits.append('The recorded styles differ from the suggested appearance; that does not establish a breach of the actual dress code.')
    specialist=[]
    for r in request['unresolved']:
        if r['kind'] not in ('event_role','appearance_scope'):continue
        detail=specialist_interview(r.get('source',{}).get('text',''))
        if detail:specialist.append((r,detail))
    if specialist:
        source_keys={(r['source'].get('field'),r['source'].get('start'),r['source'].get('end'))for r,d in specialist}
        for cl in e.get('clarifications',[]):
            s=cl.get('source',{});key=(s.get('field'),s.get('start'),s.get('end'))
            if key in source_keys:cl['text']=next(d['question']for r,d in specialist if r['source']==s)
        # Same unsupported source should ask once; keep all typed unresolved rows.
        seen=set();e['clarifications']=[cl for cl in e.get('clarifications',[])if not(cl['text'] in seen or seen.add(cl['text']))]
        p['improvement']=' '.join(dict.fromkeys(d['question']for r,d in specialist))
        limits.append('Specialist interview suitability is not assessed by the ordinary interview convention. Any supported explicit clothing conditions are assessed separately.')
    messages,missing=missing_details(result);e['missing_information']=missing
    hard=[r for r in a['requirements']if not r['optional'] and r.get('assessment_purpose')!='inventory_question']
    if messages and not any(r['truth'] is False for r in hard) and not request['unresolved']:
        p['improvement']=' '.join(messages)+' Keep any detail you cannot establish Unknown.'
        for clarification in e.get('clarifications',[]):
            if clarification.get('kind')=='occasion_suitability':clarification['text']=p['improvement']
    elif not messages and not request['unresolved'] and len(inventory)<2 and any(r['state']=='unresolved' and r['objective'] in ('style_goal','palette_goal') for r in a['objective_outcomes']):
        p['improvement']='Add another garment you actually want compared; one piece alone does not establish a colour or style relationship.'
    elif not request['unresolved'] and e['advice']:
        e['advice'],p['improvement']=concise_options(result)
    p['explanation']=' '.join(d['text']for d in e['dimensions']if d.get('display')is not False)
    p['uncertainties']=e['limitations']=list(dict.fromkeys(limits))
    e['improvement']=p['improvement']
    result['version']=a['version']=VERSION
    policy=dict(version=POLICY_VERSION,parent_policy_sha256=e['policy_sha256'],human_validated=False,
        implementation_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        clarification_sha256=sha256(Path(__file__).parents[1].joinpath('nlp/specialist_clarification.py').read_bytes()).hexdigest(),
        basis='Presentation over unchanged typed outcomes, existing advice eligibility and confirmed evidence')
    e.update(version=POLICY_VERSION,source_policy=policy,parent_policy_sha256=e['policy_sha256'],policy_sha256=previous.language.digest(policy))
    return result


def _build(record,candidate,baseline,data,image_sha):
    return refine(previous._build(record,candidate,baseline,data,image_sha))


def build(record,candidate,baseline,data,image_sha,**kwargs):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_build(record,candidate,baseline,data,image_sha))
