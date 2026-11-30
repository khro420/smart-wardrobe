"""Executable offline soft wishes/alternatives over the unchanged hard kernel.

No routes or activation. Inputs are already interpreted, source-bound wishes;
this selector does not infer wish priorities or turn prose into trusted facts.
"""
from copy import deepcopy
from fractions import Fraction as F
from app.domain.value_objects.attribute_conditions import AttributeConditions,digest
from app.development.mixed_wardrobe import core,context_selection
from app.application.recommendation.quality_policy import QualityRanking,QualityFashion
from app.application.recommendation.request_local_bounded_ranking import T_BUDGET,COMPONENT_BUDGET

VERSION='offline-soft-selection-0.1.0'

def validate(wishes):
    if type(wishes) is not list or len(wishes)>4:raise ValueError('At most four explicit wishes')
    if len({w['id'] for w in wishes})!=len(wishes):raise ValueError('Duplicate wish identity')
    for w in wishes:
        if type(w.get('negative',False)) is not bool:raise ValueError('Invalid wish group polarity')
        if w['role'] not in ('upper','lower','one_piece','outerwear') or w['quantifier']!='exists':raise ValueError('Unsupported wish scope')
        if not 1<=len(w['predicates'])<=8:raise ValueError('Invalid wish size')
        if not w.get('source'):raise ValueError('Missing interpreted wish provenance')
        conditions=[]
        for i,p in enumerate(w['predicates'],1):
            if type(p.get('negative',False)) is not bool:raise ValueError('Invalid wish polarity')
            conditions.append(dict(id=f'c{i:02d}',attribute=p['attribute'],operator=p['operator'],values=p['values']))
        from app.application.recommendation.attribute_support import validate as validate_attributes
        validate_attributes(dict(hard_intent=dict(conditions=dict(version='attribute-conditions-1.0.0',groups=[dict(id='g01',role=w['role'],quantifier='exists',conditions=conditions)]))))

def evaluate(key,wish,rows,scope,*,independent=False):
    members=[];ledger=[]
    for role,gid in key:
        if role!=wish['role']:continue
        states=[]
        for p in wish['predicates']:
            fact=core.fact(rows[gid],p['attribute'],scope,p['operator'])
            if fact.applicability=='inapplicable':state='Unknown'
            elif independent:
                possibilities=core._possibility(fact,p['attribute'],p['operator'],p['values'])
                state='Pass' if possibilities=={True} else 'Fail' if possibilities=={False} else 'Unknown'
            else:state=core.predicate(fact,p['attribute'],p['operator'],p['values']).state
            if p.get('negative') and state in ('Pass','Fail'):state='Fail' if state=='Pass' else 'Pass'
            if state not in ('Pass','Fail'):state='Unknown'
            states.append(state)
            ledger.append(dict(garment_id=gid,role=role,predicate=deepcopy(p),state=state,fact_state=fact.state,fact_source=fact.source,values=fact.values))
        members.append('Fail' if 'Fail' in states else 'Unknown' if 'Unknown' in states else 'Pass')
    state='Satisfied' if 'Pass' in members else 'Unverifiable' if 'Unknown' in members else 'Unsatisfied'
    if wish.get('negative'):state={'Satisfied':'Unsatisfied','Unsatisfied':'Satisfied','Unverifiable':'Unverifiable'}[state]
    return dict(wish_id=wish['id'],state=state,source=deepcopy(wish['source']),ledger=ledger)

def dominates(a,b):
    # Unknown never earns credit or becomes a demonstrated failure. Equal
    # Unknown dimensions may be retained while another known wish improves.
    return all(x==y or x=='Satisfied' and y=='Unsatisfied' for x,y in zip(a,b)) and any(x=='Satisfied' and y=='Unsatisfied' for x,y in zip(a,b))

def choose(scores,wishes,rows,scope,*,independent=False,personal=None):
    validate(wishes)
    if not scores:return dict(selected=None,baseline=None,wishes=[],reason='no_hard_eligible_outfit')
    order=lambda k:(-scores[k].total,-scores[k].request_match.contribution,-scores[k].compatibility.contribution,-scores[k].preference.contribution,k)
    baseline=min(scores,key=order);base=scores[baseline]
    if not wishes:
        selected,variety=QualityRanking(personal or dict(recent=[],feedback=[])).choose(scores,baseline,None,())
        return dict(selected=selected,baseline=baseline,wishes=[],reason='original_no_wish_ranking',tradeoffs_unranked=False,optional_weights_invented=False,scope_sha256=scope,diversity=variety)
    results={k:[evaluate(k,w,rows,scope,independent=independent) for w in wishes] for k in scores}
    within=[k for k,s in scores.items() if base.total-s.total<=T_BUDGET and base.compatibility.contribution-s.compatibility.contribution<=COMPONENT_BUDGET and base.preference.contribution-s.preference.contribution<=COMPONENT_BUDGET and s.request_match.contribution>=base.request_match.contribution]
    vectors={k:tuple(r['state'] for r in results[k]) for k in within}
    # At most 3**4 evidence-state vectors, irrespective of wardrobe size.
    states=set(vectors.values())
    front_states={v for v in states if not any(dominates(other,v) for other in states if other!=v)}
    frontier=[k for k in within if vectors[k] in front_states]
    selected=min(frontier,key=order)
    def vector(k):
        s=scores[k]
        return s.total,s.request_match.contribution,s.compatibility.contribution,s.preference.contribution
    equivalent={k:scores[k] for k in frontier if vector(k)==vector(selected) and vectors[k]==vectors[selected]}
    selected,variety=QualityRanking(personal or dict(recent=[],feedback=[])).choose(equivalent,selected,None,())
    return dict(selected=selected,baseline=baseline,wishes=results[selected],reason='proven_wish_improvement_within_existing_bounds' if selected!=baseline else 'primary_choice_retained',
        tradeoffs_unranked=any(v!=vectors[selected] for v in vectors.values()),optional_weights_invented=False,scope_sha256=scope,diversity=variety)

class CaptureRanking(QualityRanking):
    def choose(self,scores,selected,optional,seen):
        self.scores=dict(scores)
        return super().choose(scores,selected,optional,seen)

def select(catalog,document,wearer,wishes,*,seen=(),personal=None,independent=False):
    """Run actual hard admission/scoring, then bounded soft selection offline.

    Complete seen outfits are filtered by the existing quality kernel before
    computing the remaining-pool baseline. Historical proofs are not rewritten.
    """
    validate(wishes);hard_only=deepcopy(document);hard_only['optional']=None
    ranking=CaptureRanking(personal or dict(recent=[],feedback=[]))
    choose_hard=context_selection.select if document['request'].get('context') else core.select
    raw=document['normalization']['original_text']
    decision=choose_hard(catalog,raw,wearer,_interpret=lambda _:hard_only,_fashion=QualityFashion,_quality=ranking,seen=tuple(tuple(map(tuple,k)) for k in seen),independent=independent)
    rows=core.rows_from_catalog(catalog,catalog['fixture']['profiles'][wearer]['gender'])
    result=choose(getattr(ranking,'scores',{}),wishes,{r.snapshot.garment_id:r for r in rows},core.digest(catalog),independent=independent,personal=personal)
    return dict(version=VERSION,research_only=True,publication='withheld',source_document_sha256=digest(document),
        mandatory=decision['mandatory'],hard_status=decision['status'],hard_conditions=deepcopy(document.get('hard_intent')),
        selection=result,seen=deepcopy(seen),candidate_pool='hard-eligible complete outfits remaining after exact seen exclusions')
