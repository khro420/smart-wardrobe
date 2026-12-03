"""Precise positive verdicts, category clarification and concise conditional advice."""
from collections import defaultdict
from . import review_feedback_v161 as previous, review_reference
from .review_feedback_v141 import join, name

VERSION = 'active-review-request-feedback-1.6.2'


def category_clarifications(result):
    assessment = result['review_assessment']
    inventory = result['assessment']['inventory']
    refs = assessment['evidence_references']
    messages = {}
    for requirement in assessment['requirements']:
        if requirement['truth'] is not None:
            continue
        targets = {v for p in requirement['predicates'] if p['attribute']=='category' for v in p['values']}
        if not targets & {'shirt','t_shirt','jersey','sweater'}:
            continue
        generic = [(n,g) for n,g in enumerate(inventory,1)
                   if review_reference.fact(n,g,'category',refs)==['top']
                   and review_reference.fact(n,g,'role',refs)==['upper']]
        if not generic:
            continue
        descriptions = []
        for n,g in generic:
            colours = review_reference.fact(n,g,'colours',refs)
            descriptions.append(('The '+join(colours)+' colour of your Top is confirmed. ' if colours else
                                 'Your Top colour is still Unknown. ')+
                                'Its specific clothing type is not established. Confirm whether it is a '+
                                join(sorted(targets))+' if you can, otherwise keep Top.')
        messages[requirement['identity_sha256']] = ' '.join(descriptions)
    return messages


def advice_text(advice):
    groups = defaultdict(list)
    for item in advice:
        if item.get('kind') != 'conditional_objective_option':
            groups[None].append(item['text'])
            continue
        groups[(item['target'], item['changed_attribute'])].append(item)
    sentences = []
    for key, items in groups.items():
        if key is None:
            sentences.extend(items)
            continue
        target, field = key
        if target == 'intentional_contrast':
            labels = ' or '.join(item['garment_label'] for item in items)
            sentences.append('To create the '+('colour' if field=='colours' else 'style')+
                             ' difference you want, try a different '+('colour' if field=='colours' else 'style')+
                             ' for one piece, such as your '+labels+
                             ', keeping the other pieces as your reference.')
        else:
            sentences.append('For the '+target.replace('_',' ')+' look, consider '+
                             join(item['garment_label'] for item in items)+' with that styling.')
    if any(item.get('kind')=='conditional_objective_option' for item in advice):
        sentences.append('Keep your required details. These are possible clothing options to reassess, with no verified alternatives or guaranteed suitability.')
    return ' '.join(sentences)


def _build(record, candidate, baseline, data, image_sha):
    result = previous._build(record,candidate,baseline,data,image_sha)
    assessment = result['review_assessment']
    evaluation = assessment['appearance_evaluation']
    presentation = result['presentation']
    rows = assessment['objective_outcomes']
    hard = [r for r in assessment['requirements'] if not r['optional'] and r.get('assessment_purpose')!='inventory_question']
    if (rows and any(r['state']=='alignment' for r in rows)
            and all(r['state'] in ('alignment','recorded_relationship') for r in rows)
            and not assessment['request']['unresolved'] and all(r['truth'] is True for r in hard)):
        evaluation['overall'] = presentation['summary'] = 'Your confirmed outfit matches the assessed goals.'
        presentation['improvement'] = 'No clothing change is needed for the goals supported by these confirmed details.'
    messages = category_clarifications(result)
    for row in assessment['requirements']:
        if row['identity_sha256'] in messages:
            row['text'] = messages[row['identity_sha256']]
    for row in [*evaluation['dimensions'], *evaluation.get('clarifications',[])]:
        if row.get('requirement_identity') in messages:
            row['text'] = messages[row['requirement_identity']]
    if messages:
        presentation['improvement'] = ' '.join(messages.values())
    inventory = result['assessment']['inventory']
    refs = assessment['evidence_references']
    for item in evaluation['advice']:
        if item.get('kind')=='conditional_objective_option':
            g = next(g for g in inventory if g['id']==item['garment_ids'][0])
            n = inventory.index(g)+1
            colours = review_reference.fact(n,g,'colours',refs)
            item['garment_label'] = (join(colours)+' ' if colours and 'multicoloured' not in colours else '')+name(g)
    if evaluation['advice']:
        presentation['improvement'] = advice_text(evaluation['advice'])
    # Preserve the existing optional sports category advice only when every
    # requirement is established, with its original policy and source binding.
    if not evaluation['advice'] and not hard and not assessment['request']['unresolved'] and not messages:
        original = previous.previous.baseline.evaluate(assessment,inventory,refs,data)
        sports = [a for a in original.get('advice',[])
                  if a.get('kind')=='optional_activity_category']
        if sports:
            evaluation['advice'] = sports
            presentation['improvement'] = advice_text(sports)
    presentation['explanation'] = ' '.join(d['text'] for d in evaluation['dimensions'] if d.get('display') is not False)
    evaluation['improvement'] = presentation['improvement']
    result['version'] = assessment['version'] = VERSION
    return result


def build(record,candidate,baseline,data,image_sha,**kwargs):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_build(record,candidate,baseline,data,image_sha))
