"""Practical presentation over verified facts and unchanged bounded policies."""
from . import review_feedback_v144 as parent,review_feedback,review_request_v125 as language,review_conditions,review_reference
from .review_feedback_v141 import name,join

VERSION='active-review-request-feedback-1.4.5'
POLICY_VERSION='review-appearance-heuristics-1.3.1'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,human_validated=False,
    scope='Natural presentation, generic-category restraint, exact confirmed UI conditions; no new fashion rules')


def evaluate(assessment,inventory,refs,data):
    value=parent.evaluate(assessment,inventory,refs,data);request=assessment['request']
    generic=[g for g in inventory if g['category']=='top']
    unclear_keep=any(b['state']=='unresolved' for b in value.get('restriction_bindings',[]))
    if generic and unclear_keep:
        text='The garment you want to keep is confirmed only as Top. Is it a shirt, T-shirt or another kind of top? Check its clothing type before I suggest changing other pieces.'
        value['clarifications'].append(dict(text=text,source=next(b['source'] for b in value['restriction_bindings'] if b['state']=='unresolved')))
        value.update(improvement=text,advice=[])
    for c in value.get('clarifications',[]):
        if generic and ('Which garment' in c['text'] or 'cannot identify' in c['text']):
            c['text']='The upper garment is confirmed only as Top. Is it a shirt, T-shirt or another kind of top? Check the clothing type before I apply a more specific request.'
    if generic and value.get('clarifications') and ('Which garment' in value['improvement'] or 'cannot identify' in value['improvement']):value['improvement']=join(c['text'] for c in value['clarifications'])
    for r in assessment['requirements']:
        targets=[p for p in r['predicates'] if p['attribute']=='pattern']
        cats=[p for p in r['predicates'] if p['attribute']=='category']
        if r['truth'] is False and len(targets)==1 and len(cats)==1 and generic:
            relevant=[(n,g) for n,g in enumerate(inventory,1) if g in generic and f'item{n}' in r['applicable_items'] and review_reference.fact(n,g,'pattern',refs)]
            desired={review_reference.normalize('pattern',v) for v in targets[0]['values']}
            for n,g in relevant:
                if not set(g['pattern']['values']) & desired:
                    text='Your top is '+join(g['pattern']['values'])+', so it does not meet the '+join(desired)+'-pattern part of your '+join(cats[0]['values'])+' requirement. Its exact clothing type is still unconfirmed.'
                    for d in value['dimensions']:
                        if d.get('requirement_identity')==r['identity_sha256']:d['text']=text
                    value['improvement']='Check the clothing type and the pattern when choosing a piece for this requirement. I have not assumed that Top means Shirt.'
    # A factual single-piece/layer answer must not inherit the older generic
    # lack-of-information heading. No new aesthetic judgment is introduced.
    safe=not request['unresolved'] and not any(not r['optional'] and r['truth'] is not True for r in assessment['requirements']) and not value.get('clarifications')
    if safe:
        layer=next((d for d in value['dimensions'] if d['dimension']=='layering' and d['state']=='recorded'),None)
        single=next((d for d in value['dimensions'] if d['dimension']=='recorded_scope'),None)
        if layer and all(i['kind']=='layering_relationship' for i in request['intents']):
            value['overall']=layer['text'];value['improvement']='That confirms the wearing order. It does not establish fit or whether the layers look good together.'
        elif single and len(inventory)==1:
            value['overall']=single['text'];value['improvement']='There is no second confirmed piece to compare. I have not assumed that any other garment is present.'
        elif not value['dimensions'] and any(i['kind']=='general_appearance' for i in request['intents']):
            missing=[]
            for n,g in enumerate(inventory,1):
                for field,label in [('colours','colours'),('style','style'),('pattern','pattern')]:
                    if not review_reference.fact(n,g,field,refs):missing.append('the '+label+' of your '+name(g))
            if missing:
                text='I cannot assess the full combination because '+join(missing)+' '+('are' if len(missing)>1 else 'is')+' unknown or uncertain.'
                value['clarifications'].append(dict(text=text,source=request['intents'][0]['source']))
                value['improvement']='Check those details if you can; leave them Unknown if you are unsure. I cannot justify a clothing change from the current information.'
    replacements={
        'a clash is not established':'that does not mean the patterns clash',
        'A clash is not established':'That does not mean the patterns clash',
        'under the existing neutral-colour convention':'with a neutral base',
        'complementary families on the existing hue ring':'contrasting colours',
        'on the existing hue ring':'in their colour relationship',
        'different, non-neighbouring hue families':'different colour directions',
        'Confirmed':'Checked',
        'Pattern size, density and placement have not been checked.':'I cannot judge the pattern sizes or placement from these details.',
        'Their placement within the prints is not recorded.':'I cannot tell where those colours sit within the prints.',
        'colour-name level':'colour level',
        'The current colour combination does not need fixing.':'These colours already work together.',
    }
    def prose(text):
        for old,new in replacements.items():text=text.replace(old,new)
        return text
    for d in value['dimensions']:
        if d['dimension']=='colour':
            # Internal projection retains normalization evidence. No need to
            # explain semantic family-count bookkeeping to the wearer.
            import re
            d['text']=re.sub(r' (?:Olive and green on your .+? are overlapping green-family labels|Related labels on your .+? overlap at family level), so they have not been counted as separate accent families\.','',d['text'])
        if d['dimension']=='pattern' and d.get('relation')=='potentially_busy':
            ids=set(d['patterned_ids']);items=[g for g in inventory if g['id'] in ids]
            sentence=join('your '+join(g['pattern']['values'])+' '+name(g) for g in items)
            sentence=sentence[:1].upper()+sentence[1:]
            d['text']=d['text'].replace(sentence+' combine different patterns. That can create a busier look;',sentence+' create a busier look;')
        d['text']=prose(d['text'])
    value['overall']=prose(value['overall']);value['improvement']=prose(value['improvement'])
    for c in value.get('clarifications',[]):c['text']=prose(c['text'])
    for a in value['advice']:a.update(text=prose(a['text']),policy_version=POLICY_VERSION)
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    return value


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    return review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=parent.parent.base.parent.CompiledReviewClause,requirement_reader=review_conditions)
