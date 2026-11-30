"""Pattern findings and practical, source-bound options; no new fashion scores."""
from copy import deepcopy
from . import review_feedback_v143 as parent,review_feedback,review_request_v124 as language,review_requirement_v122,review_pattern,review_reference
from .review_feedback_v141 import name,join

VERSION='active-review-request-feedback-1.4.4'
POLICY_VERSION='review-appearance-heuristics-1.3.0'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,pattern_policy_sha256=review_pattern.POLICY_SHA,
    reference_aliases=review_reference.ALIASES,human_validated=False,requirement_comparator_unchanged=True)


def evaluate(assessment,inventory,refs,data):
    request=assessment['request'];scoped=deepcopy(assessment)
    scoped['request']['appearance_targets']=[t for t in request.get('appearance_targets',[]) if t.get('kind')!='pattern']
    value=parent.evaluate(scoped,inventory,refs,data,reference_binder=review_reference.bind)
    kinds={i['kind'] for i in request['intents'] if i['covered']}
    hard=[r for r in assessment['requirements'] if not r['optional']];unsafe=bool(hard or request['unresolved'])
    old_patterns=[r for r in value['dimensions'] if r['dimension']=='pattern']
    pattern_only=bool(kinds & {'pattern_relationship','pattern_improvement'}) and not kinds & {'general_appearance','colour_coordination','style_relationship','occasion_appearance','visual_complexity'}
    if pattern_only:value['dimensions']=[d for d in value['dimensions'] if d['dimension'] in ('pattern','requirements','preservation','layering')]
    errors=[];selected=[];scope=None
    scopes=[s for s in request.get('comparison_scopes',[]) if s['kind']=='selected_members']
    for scope in scopes:
        members,error=review_reference.bind(scope['selectors'],inventory,refs)
        if error:errors.append(dict(text=error,source=deepcopy(scope['source'])))
        else:selected.extend(members)
    if not scopes:selected=list(enumerate(inventory,1))
    selected=list({g['id']:(n,g) for n,g in selected}.values())
    pattern=None
    if not errors and (old_patterns or kinds & {'pattern_relationship','pattern_improvement','visual_complexity'}):
        subrefs={f'item{j}.'+k.split('.',1)[1]:deepcopy(v) for j,(n,g) in enumerate(selected,1) for k,v in refs.items() if k.startswith(f'item{n}.')}
        pattern=review_pattern.evaluate([g for n,g in selected],subrefs);aliases={f'item{j}':f'item{n}' for j,(n,g) in enumerate(selected,1)}
        remap=lambda k:aliases[k.split('.')[0]]+'.'+k.split('.',1)[1]
        pattern['evidence_refs']=[remap(k) for k in pattern['evidence_refs']]
        for link in pattern['colour_links']:link['evidence_refs']=[remap(k) for k in link['evidence_refs']]
        if scope:pattern['comparison_scope']=deepcopy(scope)
        value['dimensions']=[d for d in value['dimensions'] if d['dimension']!='pattern'];value['dimensions'].append(pattern)
        wanted={p for i in request['intents'] for p in i.get('pattern_types',[])}
        actual={p for n,g in selected for p in review_reference.fact(n,g,'pattern',refs) or []}
        if wanted-actual:
            pattern.update(state='unresolved',text='Your checked inventory does not establish all the pattern types you named. Do you mean these recorded garments or a different combination?',relation='requested_pattern_types_unverified')
    if errors:
        value['dimensions']=[d for d in value['dimensions'] if d['rule']!='source_member_reference_unresolved']
        value['clarifications']=list({language.digest(r):r for r in errors}.values())
        if not any(not r['optional'] and r['truth'] is False for r in hard):value['overall']='I cannot identify every garment you asked about yet.'
        value['improvement']=' '.join(e['text'] for e in value['clarifications']);value['advice']=[]
    protected={i for b in value.get('restriction_bindings',[]) if b['state']=='bound' for i in b['garment_ids']}
    safe=not unsafe and not errors and all(b['state']=='bound' for b in value.get('restriction_bindings',[]))
    if pattern and not hard and not request['unresolved'] and not errors:
        if not request['occasions'] and (pattern_only or pattern['state']=='mixed' or kinds & {'pattern_improvement','visual_complexity'}):
            value['overall']=('This pattern mix can look busy; that does not make it a clash.' if pattern['state']=='mixed' else 'These pieces keep the pattern combination simple.' if pattern['relation'] in ('simple','plain_counterpart') else 'The repeated pattern can link these pieces.' if pattern['relation']=='repeated' else 'There is only one selected piece, so no pattern mix is established.' if pattern['relation']=='single_piece' else 'I can discuss the checked pieces, but some pattern details are still unknown.')
        if pattern['state']=='mixed' and safe and not(value['advice'] and request['occasions']):
            choices=[(n,g) for n,g in selected if g['id'] in pattern['patterned_ids'] and g['id'] not in protected and review_reference.fact(n,g,'category',refs)]
            if choices:
                n,g=next(((n,g) for n,g in choices if g['role']=='lower'),choices[0])
                text='If you want a simpler pattern mix, consider '+('plain '+name(g) if name(g) in ('trousers','shorts','jeans') else 'a plain '+name(g))+'.'
                if protected:text+=' Keep your '+join(name(h) for h in inventory if h['id'] in protected)+', as requested.'
                text+=' This is an option to look for, not a garment I know you own.'
                value['advice']=[dict(text=text,reason='Confirmed multiple patterned garments; conditional simpler-pattern option',dimension='pattern',garment_ids=[g['id']],evidence_refs=[f'item{n}.category',f'item{n}.pattern'],hypothetical=True,verified_alternative=False,proposed_pattern='plain',policy_version=POLICY_VERSION)]
                value['improvement']=text
            elif protected:value['improvement']='You asked to keep these pieces. Pattern mixing can be intentional; I have not proposed changing a protected garment.'
        elif pattern_only or kinds & {'pattern_improvement','visual_complexity'}:
            value['advice']=[];value['improvement']='No pattern change is needed for a simpler mix.' if pattern['state']=='positive' else 'Confirm the specific garment pattern if possible; leave it Unknown if you cannot check it.'
    for row in assessment['requirements']:
        result=parent._requirement_text(row,inventory,refs,attribute='pattern',field='pattern')
        if not result:continue
        text,(n,g),target=result
        if row['optional']:text='You prefer '+target+' '+name(g)+', but your '+name(g)+' '+parent.natural.be(g)+' '+join(g['pattern']['values'])+'. This is optional, not mandatory.'
        elif not parent.natural.plural(g):text=text.replace('wear '+target+' '+name(g),'wear a '+target+' '+name(g))
        for d in value['dimensions']:
            if d.get('requirement_identity')==row['identity_sha256']:d.update(text=text,display=True)
        if len(assessment['requirements'])==1 and not request['unresolved'] and not errors:
            if row['optional']:value['overall']='Your '+target+' '+name(g)+' preference is not met; it is optional.'
            if g['id'] not in protected and all(b['state']=='bound' for b in value.get('restriction_bindings',[])):
                value['improvement']=('If you still want that preference, consider ' if row['optional'] else 'To address this pattern condition, consider ')+target+' '+name(g)+'. A replacement still needs your confirmation.'
                value['advice']=[dict(text=value['improvement'],reason='Single exact category/pattern condition',dimension='requirements',garment_ids=[g['id']],evidence_refs=[f'item{n}.category',f'item{n}.pattern'],hypothetical=True,verified_alternative=False,policy_version=POLICY_VERSION)]
            else:value['improvement']='You asked to keep this garment, so no replacement is suggested. Decide which goal should take priority.'
    for a in value['advice']:a['policy_version']=POLICY_VERSION
    unsupported=[r for r in request['unresolved'] if r['kind']=='unsupported_pattern_condition']
    if unsupported:
        text='I can retain the '+join(v for r in unsupported for v in r['pattern_names'])+' label, but cannot verify that exact clothing condition with the current requirement vocabulary. I have not substituted another print or changed whether it is required or preferred.'
        value['improvement']=text
        for c in value['clarifications']:
            if any(c.get('source')==r['source'] for r in unsupported):c['text']=text
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],source_policy=POLICY,policy_sha256=language.digest(POLICY))
    return value


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    return review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=parent.base.parent.CompiledReviewClause,requirement_reader=review_requirement_v122)
