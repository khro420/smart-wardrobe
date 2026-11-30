"""Bounded reference, occasion and limitation corrections; historical readers retained."""
from copy import deepcopy
import colorsys
from . import review_feedback_v141 as parent,review_feedback_v14 as base,review_feedback,review_request_v122 as language,review_requirement_v122
from .colour_naming import RULES
from app.domain.value_objects.attribute_conditions import ANCHORS

VERSION='active-review-request-feedback-1.4.2'
POLICY_VERSION='review-appearance-heuristics-1.1.2'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,human_validated=False,
    basis='Versioned diverse-outfit correction: descriptive reference families from existing anchors/hue bands; conditional professional options; no requirement colour relaxation',
    references_only=True,requirements='exact comparator unchanged except category-free sleeve role coverage')


def family(value):
    """Existing exact anchors + existing hue bands, no new shade vocabulary."""
    # Existing naming has exactly one explicit shade branch: dark blue -> navy.
    # Other anchor hues (for example brown/red) are distinct named colours,
    # not evidence of a broader reference relationship.
    if value!='navy':return value
    anchors=[hex for hex,name in ANCHORS.items() if name==value]
    if len(anchors)!=1:return value
    rgb=tuple(int(anchors[0][i:i+2],16)/255 for i in (1,3,5));h,l,s=colorsys.rgb_to_hls(*rgb)
    if s<RULES['chromatic_min_saturation']:return value
    bands=[name for name,ranges in RULES['hue_bands'].items() if any(lo<=h*360<=hi for lo,hi in ranges)]
    return bands[0] if len(bands)==1 else value


def bind(selectors,inventory,refs,attributes=(),*,family_reader=None):
    colour_family=family_reader or family
    selected=[]
    for selector in selectors:
        # A plural-form category such as jeans denotes one physical item unless
        # a group is explicitly requested. Broader shade matching must be unique.
        direct,error=base._bind([selector],inventory,refs,attributes)
        if not error and len(direct)==1:selected.extend(direct);continue
        attrs=[*selector.get('reference_attributes',[]),*attributes]
        colours=[a for a in attrs if a['attribute']=='primary_colour']
        shades=[a for a in attrs if a['attribute']=='reference_shade']
        if not colours:return [],'Which piece do you mean? Identify the garment you want reviewed.'
        candidates=[];uncertain=False
        stripped=deepcopy(selector);stripped['reference_attributes']=[a for a in attrs if a['attribute'] not in ('primary_colour','reference_shade')];stripped['plural']=True
        for n,g in enumerate(inventory,1):
            field='category' if selector.get('category') else 'role'
            if not base._known(n,g,field,refs):uncertain=True;continue
            if g[field]!=(selector.get('category') or selector['role']):continue
            if any(not base._known(n,g,a['attribute'],refs) for a in stripped['reference_attributes'] if a['attribute'] in ('style','pattern')):uncertain=True;continue
            possible,e=base._bind([stripped],[g],{('item1.'+k.split('.',1)[1]):v for k,v in refs.items() if k.startswith(f'item{n}.')})
            if e:continue
            if not base._known(n,g,'colours',refs) or not g['colours']['values'] or 'multicoloured' in g['colours']['values']:uncertain=True;continue
            if shades and not (all(s['value']=='dark' for s in shades) and all(a['value']=='blue' for a in colours) and 'navy' in g['colours']['values']):uncertain=True;continue
            if all(any(a['value']==c or a['value']==colour_family(c) for c in g['colours']['values']) for a in colours):candidates.append((n,g))
        if len(candidates)!=1 or uncertain:return [],'Which piece do you mean? Its colour or identity is uncertain, or more than one piece could match.'
        selected.extend(candidates)
    return list({g['id']:(n,g) for n,g in selected}.values()),None


def sleeve_text(row,inventory,refs,data):
    if row['optional'] or row['quantifier']!='exists' or len(row['predicates'])!=1 or row['predicates'][0]['attribute']!='sleeve_length':return None
    p=row['predicates'][0];pretty={'wrist-length':'long sleeves','short':'short sleeves','sleeveless':'no sleeves','elbow-length':'elbow-length sleeves'}
    target=parent.join(pretty.get(v,v) for v in p['values'])
    if row['truth'] is None:return 'I cannot verify your '+target+' requirement from the checked sleeve details and worn state. Check the relevant garment if possible; otherwise leave it Unknown.'
    if row['truth'] is True:return 'Your outfit includes a garment with '+target+', so it meets this sleeve-length requirement. This does not verify exposed coverage or dress-code acceptance.'
    items=[(n,g) for n,g in enumerate(inventory,1) if f'item{n}' in row['applicable_items'] and refs.get(f'item{n}.sleeve_length',{}).get('state')=='confirmed']
    parts=[parent.subject(g).lower()+' '+parent.be(g)+' '+('sleeveless' if refs[f'item{n}.sleeve_length']['value']==['sleeveless'] else 'short-sleeved' if refs[f'item{n}.sleeve_length']['value']==['short'] else 'not recorded with '+target) for n,g in items]
    detail=parent.join(parts) if parts else ''
    return (detail.capitalize()+', so this does not meet your '+target+' requirement.') if detail else 'No confirmed garment meets your '+target+' requirement.'


def evaluate(assessment,inventory,refs,data,*,reference_binder=None):
    value=parent.evaluate(assessment,inventory,refs,data,reference_binder=reference_binder or bind,requirement_text=sleeve_text)
    request=assessment['request'];dimensions=value['dimensions'];byid={g['id']:(n,g) for n,g in enumerate(inventory,1)}
    hard=[r for r in assessment['requirements'] if not r['optional']]
    safe=not request['unresolved'] and not hard and all(b['state']=='bound' for b in value.get('restriction_bindings',[]))
    protected={i for b in value.get('restriction_bindings',[]) for i in b['garment_ids']}
    unresolved_scopes=[d for d in dimensions if d['rule']=='source_member_reference_unresolved']
    if unresolved_scopes:
        for d in unresolved_scopes:d.update(text='Which garments do you mean? Check the colour and identify the intended pieces before comparing them.',display=False)
        value.update(overall='I cannot identify every garment you asked about yet.',improvement='Which garments do you mean? Check their colours and select the intended pieces.',advice=[])
        value['clarifications']=[dict(text=value['improvement'],source=unresolved_scopes[0]['source'])]
    for d in dimensions:
        if d['dimension']=='pattern' and d['state']=='unresolved' and d['rule']!='source_member_reference_unresolved':
            items=[byid[i] for i in d['garment_ids'] if i in byid]
            patterned=[g for n,g in items if base._known(n,g,'pattern',refs) and any(p!='plain' for p in g['pattern']['values'])]
            if len(patterned)<2:d['text']='There is not enough confirmed pattern information for this comparison.'
        if d['dimension']=='recorded_scope' and not d['garment_ids']:d.update(text='The requested garment selection is unresolved.',display=False)
        if d['dimension']=='appearance_target':d['text']=d['text'].replace('more smart casual','smarter, smart-casual')
    event=request['occasions'][-1]['interpretation'] if request['occasions'] else None
    occasion=next((d for d in dimensions if d['dimension']=='occasion'),None)
    styled=[(n,g) for n,g in enumerate(inventory,1) if g['role'] in ('upper','lower','outerwear','one_piece') and base._known(n,g,'style',refs)]
    relaxed=[(n,g) for n,g in styled if set(g['style']['values']) & {'casual','sporty','streetwear'} and not set(g['style']['values']) & {'formal','smart_casual'}]
    if event and event['context']=='review.interview':
        text='You are being interviewed. The setting is not specified, so I have not assumed an employment dress code. For a job interview, check any employer guidance before deciding how formal to dress.'
        if not occasion:
            occasion=dict(dimension='occasion',state='context_dependent',text=text,garment_ids=[g['id'] for n,g in styled],evidence_refs=[f'item{n}.style' for n,g in styled],rule='interview_type_unverified')
            dimensions.insert(0,occasion)
        else:occasion.update(text=text,state='context_dependent')
        if safe:value['overall']='Consider the interview setting before deciding how smart to dress.'
    if occasion and event and event['context'] in base.POLICY['flexible_social'] and len(styled)>=2:
        same=len({tuple(g['style']['values']) for n,g in styled})==1
        if same:occasion['text']='The shared '+parent.join(styled[0][1]['style']['values'])+' styling can work for '+('a relaxed date' if event['context']=='social.date' else 'a relaxed outing')+'. Check any specific plans or instructions; no dress code is assumed.'
    professional=bool(event and (event['context'] in ('professional.job_interview','professional.office_day','review.interview') or event['context']=='academic.presentation' and event['role']=='presenter'))
    if safe and professional and relaxed:
        choices=[(n,g) for n,g in relaxed if g['id'] not in protected]
        if choices:
            n,g=next(((n,g) for n,g in choices if g['role']=='upper'),choices[0])
            option='shirt' if g['role']=='upper' else 'trousers' if g['role']=='lower' else None
            if option:
                text='If a smarter look is expected, consider '+('a button-down or smart-casual shirt' if option=='shirt' else 'smarter trousers')+' instead of your '+parent.name(g)+'. Check '+('employer-provided guidance' if event['context']=='professional.job_interview' else 'the actual occasion guidance')+' first; this does not mean your current clothes are universally unsuitable.'
                value['advice']=[dict(text=text,reason='Conditional professional appearance option from confirmed relaxed styling',dimension='occasion',garment_ids=[g['id']],evidence_refs=[f'item{n}.category',f'item{n}.style'],hypothetical=True,verified_alternative=False,proposed_category=option,policy_version=POLICY_VERSION)]
                value['improvement']=text+' This is an option to consider, not an item I know you own.'
                if event['context']=='professional.office_day':value['overall']='Your clothes coordinate, but check the expected look for your workplace.'
    if safe and event and event['context']=='ceremony.wedding':value['improvement']='Check the invitation or host guidance before deciding whether to change anything. A wedding alone does not establish a particular dress code.'
    for key in ('overall','improvement'):
        value[key]=value[key].replace('a more smart casual look','a smarter, smart-casual look').replace('a more formal look','a more formal look')
    for r in hard:
        if r['truth'] is False:value['improvement']='Check the actual requirement before choosing a change. No replacement has been checked against it.'
    properties=[r for r in request['unresolved'] if r['kind']=='unsupported_property']
    messages={
        'material':"I cannot reliably tell the fabric composition from these clothing details. Check the garment's care label to find out whether it contains cotton, polyester or another fibre.",
        'measurement':'Exact garment measurements are not recorded. Measure the garment or check its size chart; I cannot determine them from appearance.',
        'fit':'I cannot verify physical fit from these clothing details. Check how the garment fits when worn; a saved style label does not establish fit.',
        'thickness':'Fabric thickness is not verified. Check the garment itself or its product information.',
        'comfort':'Comfort is not established by these clothing details. Your own experience wearing the garment is needed.',
        'weather':'Weather protection is not verified. Check the product specifications and actual conditions before relying on it.',
        'performance':'Sports performance, grip and protective properties are not verified by this appearance review. Check the relevant product evidence.',
    }
    natural={'conditional':'Which clothing conditions apply to this outfit now? I cannot evaluate an if-then clothing rule.',
        'requirement':'Which garment detail is required, and which is only preferred? Please state the condition directly.',
        'event_role':'What is the occasion, and will you be taking part, presenting, attending or interviewing?',
        'appearance_scope':'Which clothing detail or outfit relationship would you like me to assess?',
        'unevaluated_semantics':'Could you rephrase the part of your outfit question that is unclear?',
        'attribute_lookup':'Which recorded garment detail do you want to check?',
        'model_unavailable':'The local language interpretation is unavailable. Please try again when it is ready.'}
    for c in value['clarifications']:
        r=next((r for r in request['unresolved'] if r['source']==c.get('source')),None)
        if r:c['text']=messages[r['property']] if r['kind']=='unsupported_property' else natural.get(r['kind'],c['text'])
    if properties:
        independent=bool(request['intents'])
        text=' '.join(dict.fromkeys(messages[r['property']] for r in properties))
        if not independent:
            value.update(overall=text,improvement='',advice=[],dimensions=[],clarifications=[])
        else:value['improvement']=text
    elif request['unresolved']:
        value['improvement']=' '.join(dict.fromkeys(c['text'] for c in value['clarifications']))
        if not request['intents']:value['overall']='I need one detail clarified before I can answer.'
    for d in value['dimensions']:d['display']=d.get('display',True) and d['text']!=value['overall']
    for a in value['advice']:a['policy_version']=POLICY_VERSION
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],source_policy=POLICY,policy_sha256=language.digest(POLICY))
    return value


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    return review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=base.parent.CompiledReviewClause,requirement_reader=review_requirement_v122)
