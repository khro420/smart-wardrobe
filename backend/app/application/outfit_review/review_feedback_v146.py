"""Concise source-bound wording; inherited decisions, advice gates and scores."""
import re
from . import review_feedback_v145 as parent,review_request_v126 as language,review_feedback,review_reference
from .review_feedback_v141 import name,join,plural
VERSION='active-review-request-feedback-1.4.6'
POLICY_VERSION='review-appearance-heuristics-1.3.2'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,human_validated=False,
    scope='Conditional-occasion framing and concise grammatical presentation; inherited fashion decisions unchanged')


def evaluate(assessment,inventory,refs,data):
    value=parent.evaluate(assessment,inventory,refs,data);request=assessment['request']
    byid={g['id']:(n,g) for n,g in enumerate(inventory,1)}
    professional=[g for n,g in enumerate(inventory,1) if set(review_reference.fact(n,g,'style',refs) or []) & {'formal','smart_casual'} and g['role'] in ('upper','lower','outerwear','one_piece')]
    for d in value['dimensions']:
        old=d['text']
        if d['dimension']=='occasion' and professional:
            subject='Your '+join(name(g) for g in professional)
            display='Your smarter pieces' if len({name(g) for g in professional})<len(professional) else subject
            d['text']=d['text'].replace(subject+' helps create a professional look.',display+(' help' if len(professional)>1 or plural(professional[0]) else ' helps')+' create a professional look.')
        if d['dimension']=='colour':
            d['text']=d['text'].replace('include contrasting colours. They create a contrasting colour direction that can be intentional, rather than automatically clashing.','create contrast, which can be intentional.')
            d['text']=d['text'].replace('form a restrained neutral base. Neutral colours can work together without competing hue families.','form a simple neutral base.')
        if d['dimension']=='pattern' and d.get('relation')=='potentially_busy':
            rows=[byid[i] for i in d['patterned_ids'] if i in byid]
            description=join('your '+join(review_reference.fact(n,g,'pattern',refs) or [])+' '+name(g) for n,g in rows)
            if len(rows)>=2:
                text=description[:1].upper()+description[1:]+' create a busier look. Mixing prints can be intentional.'
                links=[]
                for link in d.get('colour_links',[]):
                    members=[byid[i][1] for i in link['garment_ids'] if i in byid]
                    if link['shared_names']:
                        note='The shared '+join(link['shared_names'])+' can link your '+join(name(g) for g in members)+'.'
                    else:
                        tones=join(v for group in link['shared_families'] for v in group)
                        note='Related '+tones+' tones can link your '+join(name(g) for g in members)+'.'
                    if note not in links:links.append(note)
                text+=' '+' '.join(links) if links else ''
                text+=' Pattern sizes and placement are not known.'
                # Preserve missing members rather than making the finding full.
                missing=re.search(r' The pattern of .+ remains Unknown; this finding covers only the checked pieces\.',old)
                if missing:text+=missing.group()
                d['text']=text
        if old!=d['text']:d['previous_presentation_text']=old
    professional_reason='Conditional professional appearance option from confirmed relaxed styling'
    for advice in value['advice']:
        old=advice['text']
        if advice['reason']==professional_reason and len(advice['garment_ids'])==1:
            n,g=byid[advice['garment_ids'][0]];option=advice.get('proposed_category')
            target='a smart-casual shirt' if option=='shirt' else 'smarter trousers' if option=='trousers' else None
            if target:
                styles=review_reference.fact(n,g,'style',refs) or []
                current=(styles[0].replace('_','-')+' ' if len(styles)==1 else '')+name(g)
                advice['text']='If a smarter look is expected, consider '+target+' instead of your '+current+'. Check any instructions for the occasion.'
        else:
            advice['text']=advice['text'].replace('To address this pattern condition, consider ','To meet that pattern requirement, consider ')
            for _,g in [byid[i] for i in advice['garment_ids'] if i in byid]:
                if not plural(g):
                    for pattern in ('plain','striped','checked','floral','graphic','patterned'):
                        advice['text']=advice['text'].replace('consider '+pattern+' '+name(g)+'.','consider a '+pattern+' '+name(g)+'.')
            for sentence in (' This is an option to look for, not a garment I know you own.',' A replacement still needs your confirmation.'):
                advice['text']=advice['text'].replace(sentence,'')
        if old!=advice['text']:
            advice['previous_presentation_text']=old
            value['improvement']=value['improvement'].replace(old,advice['text'])
        advice['policy_version']=POLICY_VERSION
    if value['advice']:
        for sentence in (' These are options to look for, not items I know you own.',' This is an option to consider, not an item I know you own.'):
            value['improvement']=value['improvement'].replace(sentence,'')
        note='Suggested alternatives are possibilities to consider, not confirmed wardrobe items.'
        if note not in value['limitations']:value['limitations'].append(note)
    for clarification in value.get('clarifications',[]):
        if any(r['kind']=='conditional' and r['source']==clarification.get('source') for r in request['unresolved']):
            old=clarification['text']
            clarification['text']='Are you describing an occasion or a possible clothing change? State the occasion and your role separately, and keep any clothing requirement explicit.'
            value['improvement']=value['improvement'].replace(old,clarification['text'])
    if any(o.get('framing',{}).get('kind')=='conditional_occasion_question' for o in request['occasions']):
        overall=value['overall'];value['overall']='For that situation, '+(overall[:1].lower()+overall[1:] if not overall.startswith('I ') else overall)
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    return value


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    return review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=parent.parent.parent.base.parent.CompiledReviewClause,requirement_reader=parent.review_conditions)
