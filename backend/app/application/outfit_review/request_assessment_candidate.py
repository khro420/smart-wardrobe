"""Versioned assessment 1.3; historical 1.2 dispatch remains available.

Routes requested dimensions without reinterpreting mandatory conditions. Uses
the unchanged appearance conventions, category comparator and context registry.
"""
from copy import deepcopy
from typing import Annotated,Literal
from pydantic import Field
from . import review_request_candidate as language, review_feedback, appearance_evaluation
from .occasion import Occasion

VERSION=language.ASSESSMENT_VERSION


class CompiledReviewClause(Occasion):
    """Internal typed compiler envelope, not an untrusted occasion sentence.

    Match the existing review source limit (3000) and compiled-document limit
    (98304). Keep the complete hard/optional proof; never truncate to fit the
    legacy 1600-character occasion-string transport. The old DTO is unchanged.
    """
    version:Literal['compiled-review-clause-1.0.0']='compiled-review-clause-1.0.0'
    original_text:Annotated[str,Field(min_length=1,max_length=3000)]
    requirements:tuple[Annotated[str,Field(min_length=1,max_length=98304)],...]=Field(max_length=1)


def evaluate(assessment,inventory,refs,data,*,requested_dimensions=None):
    request=assessment['request']
    kinds={r['kind'] for r in request['intents'] if r['covered']}
    dimensions=set()
    for kind,dimension in [('colour_coordination','colour'),('style_relationship','style'),('occasion_appearance','occasion')]:
        if kind in kinds:dimensions.add(dimension)
    if 'style_transformation' in kinds:dimensions.add('style')
    elif 'improvement' in kinds:dimensions.add('general')
    # A general review with an interpreted event retains the 1.2 appearance
    # dimensions. A pure colour/style question plus a condition stays narrow.
    if 'occasion_appearance' in kinds:dimensions.add('general')
    if requested_dimensions is not None:dimensions=set(requested_dimensions)
    value=appearance_evaluation.evaluate(assessment,inventory,refs,data,requested_dimensions=dimensions)
    value['routing']=dict(request_version=request['version'],requested_dimensions=sorted(dimensions),
                          requirements_always_evaluated=True)
    academic=next((e for e in request['occasions'] if e['interpretation']['context']=='academic.presentation' and e['interpretation']['role']=='unspecified'),None)
    if academic:
        row=next((d for d in value['dimensions'] if d['dimension']=='occasion'),None)
        if row:
            row['text']='The academic presentation context is understood. Its existing appearance guidance depends on whether you are giving or attending the presentation; no institutional dress code has been inferred.'
    clarifications=[]
    for row in request['unresolved']:
        text=row['reason']
        if 'role' in text.lower() or 'participant' in text.lower():
            text='Are you giving this presentation or attending it?' if any(e['interpretation']['context']=='academic.presentation' for e in request['occasions']) else 'Which activity will you do, and will you participate or attend/watch?'
        else:
            text='Please clarify “'+row['source']['text']+'”: '+text+'. State the clothing condition or action you mean explicitly.'
        clarifications.append(dict(text=text,source=deepcopy(row['source']),reason=row['reason']))
    for row in assessment['requirements']:
        if row['truth'] is not None or row['optional']:continue
        material=any(p.get('attribute')=='material' for p in row['predicates'])
        text=('Can you verify the requested material from the garment label? Keep it Unknown if you cannot.' if material else
              'Confirm the garment details needed to check “'+row['source']['text']+'”; leave anything you cannot verify Unknown.')
        clarifications.append(dict(text=text,source=deepcopy(row['source']),requirement_identity=row['identity_sha256']))
    value['clarifications']=clarifications
    conflicts=[r for r in assessment['requirements'] if not r['optional'] and r['truth'] is False]
    mandatory_style=any(not r['optional'] and any(p.get('attribute')=='style' for p in r['predicates']) for r in assessment['requirements'])
    for target in request.get('appearance_targets',[]):
        goal=target['style'];direction=target['direction']
        known=[(n,g) for n,g in enumerate(inventory,1) if g['style']['state']=='observed' and
               refs.get(f'item{n}.style',{}).get('state')=='confirmed' and
               refs[f'item{n}.style'].get('garment_ids')==[g['id']] and refs[f'item{n}.style'].get('value')==g['style']['values']]
        current=sorted({s for _,g in known for s in g['style']['values']})
        row=dict(dimension='appearance_target',state='recorded_goal',text='You want a '+direction+' '+goal.replace('_',' ')+' appearance. '+
                 ('The confirmed style labels are '+', '.join(s.replace('_',' ') for s in current)+'.' if current else 'The current styles are not confirmed.'),
                 garment_ids=[g['id'] for _,g in known],evidence_refs=[f'item{n}.style' for n,_ in known],source=deepcopy(target['source']),
                 rule='source_bound_relative_appearance_goal',mandatory=False)
        value['dimensions'].append(row)
        # A relative direction is not a mandatory style label. Conditional
        # presentation options need a recorded reason and cannot override hard
        # requirements or manufacture an available replacement.
        casual_direction=direction=='more' and goal=='casual' or direction=='less' and goal=='formal'
        if casual_direction and 'formal' in current and not conflicts and not clarifications and not mandatory_style:
            suggestions=[]
            for n,g in known:
                if 'formal' not in g['style']['values']:continue
                length=refs.get(f'item{n}.sleeve_length',{});state=refs.get(f'item{n}.sleeve_state',{})
                if g['role']=='upper' and all(r.get('state')=='confirmed' and r.get('garment_ids')==[g['id']] for r in (length,state)) and length.get('value')==['long'] and state.get('value')==['not_rolled']:
                    suggestions.append(dict(text='For a more casual presentation, you could try rolling the confirmed long sleeves of the '+g['category'].replace('_',' ')+', if appropriate and possible for that garment. This is an optional styling experiment, not a guaranteed effect.',
                        evidence_refs=[f'item{n}.style',f'item{n}.sleeve_length',f'item{n}.sleeve_state'],garment_ids=[g['id']],
                        reason='Explicit casual direction and confirmed formal upper with long, unrolled sleeves',dimension='appearance_target',hypothetical=True,verified_alternative=False))
                if g['category']=='trousers':
                    suggestions.append(dict(text='You could also explore trousers with a more casual style as a hypothetical alternative to the confirmed formal trousers. No available replacement or occasion compliance has been verified.',
                        evidence_refs=[f'item{n}.category',f'item{n}.style'],garment_ids=[g['id']],reason='Explicit casual direction contrasts with the confirmed formal trousers',dimension='appearance_target',hypothetical=True,verified_alternative=False))
            value['advice'].extend(suggestions)
            value['overall']='The current formal styling differs from the more casual direction you want'
            value['improvement']=' '.join(s['text'] for s in suggestions) if suggestions else 'Consider how to reduce the confirmed formal styling for your stated goal; no specific change is established by the available garment details.'
        elif mandatory_style and not conflicts and not clarifications:
            value['overall']='Your style direction and mandatory clothing requirement both need to be respected'
            value['improvement']='Keep the mandatory style requirement. Clarify how far you want to change the appearance before choosing a change; no alternative has been verified against both aims.'
        elif not conflicts and not clarifications:
            value['overall']='Your appearance direction is recorded; a specific change is not yet established'
            value['improvement']='No particular clothing change can be justified from the confirmed attributes for this relative style direction.'
    if conflicts:
        value['improvement']='Check that the stated requirement is still what you intend. If it is, reconsider the conflicting garment against it; no replacement has been verified.'
    elif clarifications:
        value['improvement']=' '.join(dict.fromkeys(c['text'] for c in clarifications))
    # A colour-only review answers the question directly using named evidence.
    if dimensions=={'colour'} and not clarifications and not conflicts:
        colour=next((d for d in value['dimensions'] if d['dimension']=='colour'),None)
        if colour and colour['state']=='positive' and colour.get('complete'):
            names=sorted({v for g in inventory for v in g['colours']['values'] if g['colours']['state']=='observed'})
            value['overall']='Yes—the confirmed '+ ' and '.join(names)+' colours coordinate under the stated appearance convention'
    return value


def build(record,candidate,baseline,data,image_sha):
    return review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=language,
                                 assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=CompiledReviewClause)
