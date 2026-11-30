"""Inactive 1.3.3 generation revision: advice belongs to its own relationship.

The historical compact reader, score rubric and requirement adapter are unchanged.
Translation preserves every judgment and action; invalid proposals are rejected.
"""
from copy import deepcopy
import json
from typing import Literal
from pydantic import Field
from .contract import Frozen, Digest
from . import assessment_v133 as compact, assessment_v13 as reader, assessment_v131 as explained

VERSION = 'outfit-review-linked-advice-judgments-1.0.0'
FEEDBACK_VERSION = compact.FEEDBACK_VERSION
GENERATION_CONTRACT = 'outfit-review-relationship-generation-1.5.0'
ADAPTER = 'outfit-review-linked-advice-adapter-1.0.0'
PRESENTATION = 'outfit-review-relationship-presentation-1.4.0'
prepare = compact.prepare


class Relationship(reader.Relationship):
    advice: Literal['none','preserve','repeat_palette','simplify','align_explicit_request','explore_layer_change']


class Dimension(compact.Dimension):
    relationships: tuple[Relationship, ...] = Field(max_length=2)


class Judgments(Frozen):
    version: Literal['outfit-review-linked-advice-judgments-1.0.0']
    input_sha256: Digest
    dimensions: tuple[Dimension, ...] = Field(min_length=4, max_length=4)


def _source(confirmation, occasion):
    return compact.coverage.digest(dict(generation=GENERATION_CONTRACT, compact_input_sha256=compact._context(confirmation,occasion)[3]))


def request_payload(confirmation, occasion):
    payload = compact.request_payload(confirmation,occasion)
    payload.update(version=VERSION,generation_contract=GENERATION_CONTRACT,input_sha256=_source(confirmation,occasion),
        advice_binding='Each optional advice action belongs to its containing relationship. Use none if no useful action; at most two non-none actions across the whole outfit.',
        reasoning_order=['Distinguish confirmed attributes and independently compared requirements from subjective fashion effects.',
                         'Consider the actual activity, role and explicit visual criterion; internal coherence is a separate question.',
                         'Select a defensible relationship and goal, then its significance and anchor, or abstain.',
                         'Attach advice only to a relationship you actually selected; do not invent one to obtain advice.'])
    if len(json.dumps(payload,ensure_ascii=False).encode())>14000:
        raise ValueError('Linked-advice input exceeds existing context budget')
    return payload


def _allowed_actions(r, name, occasion):
    actions=['none']
    if r['effect'] in reader.POSITIVE:
        actions.append('preserve')
        if name=='colour_coordination':actions.append('repeat_palette')
    if r['effect']=='competition':actions.append('simplify')
    if (name=='occasion_suitability' and r['effect']=='purpose_tension' and r['goal']=='explicit_dress_code'
            and (occasion.dress_code or occasion.formality)):
        actions.append('align_explicit_request')
    if name=='pattern_layering' and r['mechanism']=='layer_order' and any(x.startswith('layer') for x in r['basis']):
        actions.append('explore_layer_change')
    return actions


def _generation_relationship(template, name, occasion):
    """Finite branches bind action to this actual effect, goal and evidence.

    No reference index is emitted by Qwen. The original semantic reader still
    checks all translated actions; this schema is not the trust boundary.
    """
    variants=[]
    def choice(action, **filters):
        branch=deepcopy(template);props=branch['properties']
        for field,allowed in filters.items():
            possible=props[field].get('enum',[props[field].get('const')])
            values=[x for x in possible if x in allowed]
            if not values:return
            props[field]={'enum':values}
        props['advice']={'const':action};branch['required'].append('advice');variants.append(branch)
    choice('none')
    choice('preserve',effect=reader.POSITIVE)
    if name=='colour_coordination':choice('repeat_palette',effect=reader.POSITIVE)
    choice('simplify',effect={'competition'})
    if name=='occasion_suitability' and (occasion.dress_code or occasion.formality):
        choice('align_explicit_request',effect={'purpose_tension'},goal={'explicit_dress_code'})
    basis=template['properties']['basis'].get('const',[])
    if name=='pattern_layering' and any(ref.startswith('layer') for ref in basis):
        choice('explore_layer_change',mechanism={'layer_order'})
    return {'anyOf':variants}


def decoding_schema(confirmation, occasion):
    parent=compact.decoding_schema(confirmation,occasion)
    schema=Judgments.model_json_schema();schema['$defs'].update(parent['$defs'])
    schema['properties']['input_sha256']={'const':_source(confirmation,occasion)}
    slots=deepcopy(parent['properties']['dimensions'])
    def convert(node,name):
        if isinstance(node,dict):
            if {'effect','mechanism','goal','significance','basis'}<=set(node.get('properties',{})):
                return _generation_relationship(node,name,occasion)
            return {k:convert(v,name) for k,v in node.items()}
        if isinstance(node,list):return [convert(v,name) for v in node]
        return node
    slots['prefixItems']=[convert(slot,name) for slot,name in zip(slots['prefixItems'],reader.base.DIMENSIONS)]
    schema['properties']['dimensions']=slots
    return schema


SYSTEM_PROMPT = compact.SYSTEM_PROMPT[:compact.SYSTEM_PROMPT.index('No hidden clothes,')].replace(
    'four dimension judgments and optional advice','four dimension judgments with relationship-attached optional advice') + """
Output revision: no top-level advice array, dimension reference or relationship
index. Each selected relationship contains advice: none or one permitted action
for THAT relationship. Empty relationships mean no advice for that dimension.
At most TWO non-none actions across the whole outfit. Never add a relationship
solely to justify advice. None is valid even for a supported concern.

No hidden clothes, fabrics, physical fit, comfort, performance, safety or unstated
dress code. Proposed changes are hypothetical, not observations or owned items.
Preserve applies to a strength; repeat_palette to a positive colour relationship;
simplify to actual competition; align_explicit_request to a selected explicit
purpose tension; explore_layer_change to an actual confirmed layer-order judgment.

The requirement comparisons are verified recorded-value comparisons, not ratings.
Consider their relevance to the ACTUAL purpose and role before choosing an occasion
relationship. A coherent outfit can fail a stated visual criterion. You may choose
a supported purpose tension without scoring the complete occasion; if you cannot
justify even that relationship, abstain and leave advice none. Independent factual
conflict remains visible separately. Do not convert it automatically into a number.
The same separation applies to other scoped visual criteria, not only dress codes.

For each aesthetic proposal distinguish: confirmed facts -> relationship -> effect
on the selected goal. Different colours alone establish neither competition nor
beneficial contrast. Do not invent dominance, relative area, brightness, measured
attention or a preferred styling goal from unordered colour names. A balance concern
needs a defensible aesthetic interpretation of the supplied evidence beyond merely
listing differences. If you cannot support that effect, omit the concern or abstain.
Mixing styles can be deliberate; uniformity is not an unstated user requirement.
Use your pretrained reasoning, not a colour-count penalty or an assumed event rule.
No positive/negative pair or advice is required to sound balanced. Use a second
relationship only for a genuinely distinct insight and its own substantive basis.
"""


def to_compact_proposal(confirmation,occasion,raw):
    if len(raw.encode())>65536:raise ValueError('Oversized linked-advice proposal')
    def unique(pairs):
        out={}
        for key,value in pairs:
            if key in out:raise ValueError('Duplicate linked-advice field')
            out[key]=value
        return out
    json.loads(raw,object_pairs_hook=unique)
    proposal=Judgments.model_validate_json(raw)
    if proposal.input_sha256!=_source(confirmation,occasion):raise ValueError('Wrong linked-advice confirmed input')
    if tuple(d.dimension for d in proposal.dimensions)!=reader.base.DIMENSIONS:
        raise ValueError('Four ordered unique linked-advice dimensions required')
    dimensions=[];advice=[]
    for d in proposal.dimensions:
        relationships=[]
        for index,r in enumerate(d.relationships):
            value=r.model_dump(mode='json');action=value.pop('advice')
            if action not in _allowed_actions(value,d.dimension,occasion):
                raise ValueError('Attached advice is unsupported by its containing relationship')
            relationships.append(value)
            if action!='none':advice.append(dict(dimension=d.dimension,relationship=index,action=action))
        dimensions.append(dict(dimension=d.dimension,anchor=d.anchor,relationships=relationships))
    # Enforce the existing whole-outfit budget; never drop an excess action.
    if len(advice)>2:raise ValueError('At most two supported advice actions per outfit')
    return dict(version=compact.VERSION,input_sha256=compact._context(confirmation,occasion)[3],dimensions=dimensions,advice=advice)


def _explanation(r,name,c,occasion):
    if name=='occasion_suitability':
        meaning='an appearance tension' if r['effect']=='purpose_tension' else 'an appearance connection'
        return f'The AI selected {meaning} for {explained._purpose(occasion)}. This is its appearance judgment, not verification of venue compliance or physical suitability.'
    names=explained._names(r,c)
    lens={'visual_continuity':'a visually connected look','deliberate_contrast':'deliberate contrast','focal_balance':'a clear visual focus'}[r['goal']]
    if r['effect']=='competition':
        return f'The AI proposes a possible balance tradeoff between {names}, if {lens} is your aim. This is a subjective interpretation; colour or style differences alone do not establish competition.'
    if r['mechanism']=='repetition':
        field={'colour_coordination':'colours','style_consistency':'style','pattern_layering':'pattern'}[name]
        refs=[x for x in r['basis'] if x.endswith('.'+field)]
        common=sorted(set.intersection(*(set(c['facts'][x]) for x in refs)))
        return f'The shared {" / ".join(common).replace("_"," ")} in {names} is the cited link. The AI reads that repetition as helpful for {lens}; it is not imposing uniformity as a rule.'
    if r['mechanism']=='layer_order':return explained._explain(r,name,c,occasion)
    effect='beneficial contrast' if r['effect']=='intentional_contrast' else 'a coherent combination'
    source='confirmed differences among' if r['mechanism']=='contrast' or r['effect']=='intentional_contrast' else 'recorded appearance combination of'
    return f'The AI reads the {source} {names} as {effect} for {lens}. That effect is a styling interpretation, not a consequence of colour count or different labels alone.'


def assess(confirmation,occasion,raw,run):
    mapped=to_compact_proposal(confirmation,occasion,raw)
    result=compact.assess(confirmation,occasion,json.dumps(mapped),run)
    c=result['reasoning_catalog'];records=result['requirement_coverage']['decisions']
    for d,section in zip(result['rubric']['dimensions'],result['sections']):
        insights=[_explanation(d['relationships'][g[0]],d['name'],c,occasion) for g in result['display_relationship_groups'][d['name']]]
        if d['name']=='occasion_suitability':
            # Keep the verified factual comparison distinct from Qwen's selected
            # subjective relationship (or refusal to judge). No forced score.
            parts=[]
            for record in records:
                factual=compact.coverage.explain(record,c)
                if record.get('uncertainty_origin'):
                    factual=factual.replace('the AI did not establish a defensible comparison; this does not mean garment evidence is missing',
                        'the recorded appearance directions do not settle this comparison; no alignment or conflict is established')
                parts.append('Independent requirement comparison: '+factual)
            if insights:parts.append('AI occasion interpretation: '+' '.join(insights))
            if d['score'] is None:
                reason=next(x['reason'] for x in result['abstentions'] if x['dimension']==d['name'])
                parts.append('No complete AI occasion rating. '+compact.historical._abstention_text(d,reason,c,occasion,records))
            text=' '.join(parts) if parts else d['explanation']
        else:
            text=' '.join(insights)
            if d['score'] is None:
                text=('Limited AI insight; no complete rating. '+text+' '+d['explanation']) if insights else d['explanation']
        d['explanation']=text;section['text']=text
    # Raw linked proposal and mapped advice positions are both retained. Older
    # canonical results, every relationship/anchor and all score values survive.
    result.update(raw_judgments=raw,proposal_contract=VERSION,generation_contract=GENERATION_CONTRACT,
                  presentation_version=PRESENTATION,compact_proposal=mapped,
                  linked_advice_adapter=dict(version=ADAPTER,mapped_sha256=compact.coverage.digest(mapped),
                      rule='Positions are derived from containing relationships; no judgments/actions are dropped or repaired'))
    for d in result['rubric']['dimensions']:
        if d['score'] is None and d['relationships']:
            prefix={'colour_coordination':'Colour:','style_consistency':'Style:','pattern_layering':'Pattern/layering:','occasion_suitability':'Occasion:'}[d['name']]
            for field in ('strengths','potential_improvements'):
                result[field]=[('Limited insight — '+s) if s.startswith(prefix) else s for s in result[field]]
    return result
