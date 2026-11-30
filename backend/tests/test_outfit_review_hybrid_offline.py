"""Scripted CPU safety controls, not real-model or human fashion accuracy."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json

import pytest
from jsonschema import Draft202012Validator
from app.application.outfit_review import hybrid_offline as h
from app.application.outfit_review.confirmation_v11 import parse_confirmation
from app.application.outfit_review.occasion import Occasion

BANK = json.loads((Path(__file__).parent/'fixtures/outfit_review_hybrid_sources.v01.json').read_text(encoding='utf-8'))


def source(case='R01'):
    row = next(r for r in BANK['cases'] if r['id'] == case)
    for value in row['sources'].values():
        assert sha256(value['raw_utf8'].encode()).hexdigest() == value['sha256']
    return parse_confirmation(row['sources']['PROOF.json']['raw_utf8']), Occasion.model_validate_json(row['sources']['OCCASION.json']['raw_utf8'])


def claim(c, *, id='c1', kind='fact', refs=('item1.style',), text=None, deps=()):
    return dict(id=id, kind=kind, text=text if text is not None else h.canonical_text(c, kind, refs),
                evidence_refs=list(refs), garment_ids=sorted({i for r in refs for i in c['references'][r]['garment_ids']}), depends_on=list(deps))


def envelope(c, *claims):
    return dict(version=h.VERSION, input_sha256=c['input_sha256'], claims=list(claims))


def check(proof, occasion, c, *claims, reviews=()):
    return h.evaluate(proof, occasion, json.dumps(envelope(c, *claims)), semantic_reviews=reviews)


def audit(c, value, verdict='supported', parents=()):
    claims={v['id']:h.Claim.model_validate_json(json.dumps(v)) for v in (*parents,value)}
    return h.SemanticDecision(input_sha256=c['input_sha256'], claim_sha256=h.claim_digest(h.Claim.model_validate_json(json.dumps(value))),
        dependency_sha256=h.dependency_digest(tuple(claims.values()),value['id']),
        reviewer_id='scripted_CPU_reviewer_NOT_human_or_model_evaluation', verdict=verdict,
        rationale='Scripted CPU control: this exact test sentence and its premises were independently specified for a safety-contract test, not fashion accuracy.')


def insight(c, id='c1'):
    return claim(c, id=id, kind='interpretation', refs=('item1.style','item2.style'),
                 text='If a connected visual style is your aim, these two recorded sporty styles can read as a coherent pairing.')


@pytest.mark.parametrize('case', ('R01','A01','W01','M01','U01','S01'))
def test_exact_six_frozen_sources_and_instance_bound_schema(case):
    proof, occasion = source(case)
    c = h.compile_context(proof, occasion)
    assert c == h.compile_context(parse_confirmation(proof.model_dump_json()), occasion)
    assert c['confirmation_sha256'] == proof.review_sha256
    assert all(i['id'] and i['region']['xyxy'] for i in c['inventory'])
    assert all('origin' in v for v in c['references'].values() if v['kind'] == 'visual')
    schema = h.decoding_schema(proof, occasion)
    Draft202012Validator.check_schema(schema)
    value = envelope(c, claim(c))
    Draft202012Validator(schema).validate(value)
    schema_refs = schema['$defs']['Claim']['properties']['evidence_refs']['items']['enum']
    assert set(schema_refs) == set(c['references'])
    value['claims'][0]['evidence_refs'] = ['item999.material']
    assert list(Draft202012Validator(schema).iter_errors(value))
    assert 'No strength, weakness, advice' in h.messages(proof, occasion)[0]['content']


def test_context_retains_layers_mixed_styles_and_unknowns_without_qualifying_them():
    p,o=source('A01'); c=h.compile_context(p,o)
    assert c['references']['layer1']['value'] == dict(over=c['inventory'][3]['id'],under=c['inventory'][0]['id'])
    p,o=source('M01'); c=h.compile_context(p,o)
    assert len({tuple(e['value']) for r,e in c['references'].items() if r.endswith('.style')}) > 1
    p,o=source('U01'); c=h.compile_context(p,o)
    assert c['references']['item1.pattern']['state'] == 'uncertain'
    assert c['references']['item2.style']['state'] == 'unknown'
    assert not any(r.endswith('.material') for r in c['references'])


@pytest.mark.parametrize('case,expected', [('R01','supported_conflict'),('W01','supported_alignment')])
def test_independent_requirements_survive_empty_model_output_without_becoming_scores(case,expected):
    p,o=source(case); c=h.compile_context(p,o)
    out=check(p,o,c)
    assert out['requirements'][0]['disposition'] == expected
    assert out['qualitative_status'] == 'withheld' and not out['display_claims']
    assert out['scores'] is None and not out['scoring_performed']
    assert 'not certified event compliance' in out['requirements'][0]['text']


@pytest.mark.parametrize('attribute,operator,role,quantifier,values,expected', [
    ('palette_colour','contains_any','lower','exists',['black'],'supported_alignment'),
    ('palette_colour','contains_any','upper','exists',['black'],'supported_conflict'),
    ('palette_colour','contains_any','upper','none',['red'],'supported_alignment'),
    ('palette_colour','contains_any','upper','exists',['red','green'],'supported_alignment'),
    ('material','contains_any','upper','exists',['cotton'],'unresolved'),
])
def test_scoped_visual_requirements_or_negation_and_unrepresentable_material(attribute,operator,role,quantifier,values,expected):
    p,o=source()
    group=dict(id='g1',role=role,quantifier=quantifier,conditions=[dict(id='x1',attribute=attribute,operator=operator,values=values)])
    o=o.model_copy(update=dict(requirements=('Required group: '+json.dumps(group),),dress_code=None,formality=None))
    c=h.compile_context(p,o); result=check(p,o,c)
    assert result['requirements'][0]['disposition']==expected
    assert result['requirements'][0]['optional'] is False


def test_requirement_unknown_never_becomes_compliance_and_optional_stays_optional():
    p,o=source('U01')
    wish=dict(role='lower',quantifier='exists',predicates=[dict(attribute='style',operator='contains_any',values=['classic'])])
    o=o.model_copy(update=dict(requirements=('Optional wish (not mandatory): '+json.dumps(wish),)))
    c=h.compile_context(p,o); out=check(p,o,c)
    assert out['requirements'][0]['disposition']=='unresolved' and out['requirements'][0]['optional']


def test_canonical_fact_is_accepted_but_facts_alone_are_not_a_qualitative_review():
    p,o=source(); c=h.compile_context(p,o); v=claim(c)
    out=check(p,o,c,v)
    assert out['claims'][0]['status']=='accepted'
    assert out['claims'][0]['text']==v['text'] and out['claims'][0]['method']=='exact_source_statement'
    assert out['qualitative_status']=='withheld' and not out['display_claims']


@pytest.mark.parametrize('text,kind', [
    ('The cotton top is black.','fact'),
    ('These sporty garments allow comfortable movement.','interpretation'),
    ('The jacket will keep you warm.','fact'),
    ('This is suitable for rainy weather.','interpretation'),
    ('The wearer deliberately chose this sporty look.','interpretation'),
    ('There are no other garments or accessories.','fact'),
    ('The cafe requires smart casual.','concern'),
    ('The shoes have good grip.','fact'),
    ('The shirt fits perfectly.','interpretation'),
    ('You prefer uniform colours.','fact'),
    ('Unknown material is definitely cotton.','fact'),
])
def test_real_existing_citations_cannot_certify_arbitrary_unsupported_text(text,kind):
    p,o=source(); c=h.compile_context(p,o)
    v=claim(c,kind=kind,text=text,refs=('item1.style','item2.style'))
    out=check(p,o,c,v)
    assert out['claims'][0]['status']=='needs_review'
    assert out['display_claims']==[] and out['raw']==json.dumps(envelope(c,v))
    rejected=check(p,o,c,v,reviews=(audit(c,v,'unsupported'),))
    assert rejected['claims'][0]['status']=='rejected' and rejected['display_claims']==[]


def test_free_conditional_opinion_is_not_auto_entailed_and_separate_review_is_explicit():
    p,o=source(); c=h.compile_context(p,o); v=insight(c)
    before=check(p,o,c,v)
    assert before['claims'][0]['status']=='needs_review'
    reviewed=check(p,o,c,v,reviews=(audit(c,v),))
    assert reviewed['qualitative_status']=='limited_reviewed'
    assert reviewed['display_claims'][0]['text']==v['text']
    assert reviewed['display_claims'][0]['subjective']
    assert reviewed['display_claims'][0]['method']=='independent_offline_source_review'
    assert 'never a complete' in reviewed['scope']


@pytest.mark.parametrize('ref', ['item1.pattern','item2.style','item2.colours'])
def test_unknown_and_uncertain_values_cannot_support_positive_claims_even_with_review(ref):
    p,o=source('U01'); c=h.compile_context(p,o)
    v=claim(c,kind='interpretation',refs=(ref,),text='This is certainly a stylish striped garment.')
    out=check(p,o,c,v,reviews=(audit(c,v),))
    assert out['claims'][0]['status']=='rejected'
    assert 'Unknown or uncertain' in out['claims'][0]['reason']


def test_exact_uncertainty_statement_preserves_all_possibilities_without_asserting_them():
    p,o=source('U01'); c=h.compile_context(p,o)
    v=claim(c,kind='uncertainty',refs=('item1.pattern',))
    out=check(p,o,c,v)
    assert out['claims'][0]['status']=='accepted'
    assert all(x in out['claims'][0]['text'] for x in c['references']['item1.pattern']['value'])


def test_layer_support_checks_actual_members_and_never_invents_reversed_layer():
    p,o=source('A01'); c=h.compile_context(p,o)
    good=claim(c,refs=('layer1',))
    assert check(p,o,c,good)['claims'][0]['status']=='accepted'
    bad=deepcopy(good); bad['garment_ids'].pop()
    assert check(p,o,c,bad)['claims'][0]['status']=='rejected'
    bad=deepcopy(good); bad['text']='Recorded layer: shirt over jacket.'
    assert check(p,o,c,bad)['claims'][0]['status']=='needs_review'


@pytest.mark.parametrize('bad', ['missing_ref','wrong_member','repeated_ref','repeated_member','context_only','missing_citations'])
def test_source_binding_failures_cannot_be_overridden_by_review(bad):
    p,o=source(); c=h.compile_context(p,o); v=insight(c)
    if bad=='missing_ref':v['evidence_refs']=['item1.material']
    elif bad=='wrong_member':v['garment_ids']=['foreign-garment']
    elif bad=='repeated_ref':v['evidence_refs']*=2
    elif bad=='repeated_member':v['garment_ids']*=2
    elif bad=='context_only':v.update(evidence_refs=['context.request'],garment_ids=[])
    else:v['evidence_refs']=[]
    if bad=='missing_citations':
        assert 'protocol_error' in check(p,o,c,v)
    else:
        assert check(p,o,c,v,reviews=(audit(c,v),))['claims'][0]['status']=='rejected'


def test_partial_result_retains_only_independent_meaning_and_removes_transitive_advice():
    p,o=source(); c=h.compile_context(p,o)
    a=insight(c)
    b=claim(c,id='c2',kind='concern',refs=('item1.style',),text='The shirt must be uncomfortable.')
    d=claim(c,id='c3',kind='suggestion',refs=('item1.style',),text='Optionally replace the shirt to solve that comfort issue.',deps=('c2',))
    e=claim(c,id='c4',kind='interpretation',refs=('item1.style','item2.style'),text='That proves the outfit is suitable.',deps=('c3',))
    out=check(p,o,c,a,b,d,e,reviews=(audit(c,a),audit(c,d,parents=(b,)),audit(c,e,parents=(b,d))))
    assert [r['status'] for r in out['claims']]==['accepted','needs_review','rejected','rejected']
    assert out['qualitative_status']=='limited_partial' and out['partial']
    assert [r['text'] for r in out['display_claims']]==[a['text']]
    assert len(out['claims'])==4 and out['claims'][1]['text']==b['text']


def test_optional_hypothetical_advice_needs_accepted_finding_and_separate_review():
    p,o=source(); c=h.compile_context(p,o)
    concern=claim(c,kind='concern',refs=('item1.style','item2.style','item3.style','requirement.req1'),
        text='The shared sporty appearance is internally linked but conflicts with the explicitly requested smart casual appearance.')
    tip=claim(c,id='c2',kind='suggestion',refs=('item1.style','item2.style','requirement.req1'),deps=('c1',),
        text='As an optional hypothetical change, consider a shirt and trousers with a recorded smart casual appearance to address the stated appearance mismatch.')
    first=check(p,o,c,concern,tip,reviews=(audit(c,concern),))
    assert first['claims'][1]['status']=='needs_review'
    out=check(p,o,c,concern,tip,reviews=(audit(c,concern),audit(c,tip,parents=(concern,))))
    assert len(out['display_claims'])==2 and out['scores'] is None
    assert out['display_claims'][1]['text']==tip['text']


@pytest.mark.parametrize('mode',['none','fact_only','rejected_concern'])
def test_unsupported_advice_never_survives_its_premise(mode):
    p,o=source(); c=h.compile_context(p,o)
    premise=insight(c)
    if mode=='fact_only':premise=claim(c)
    tip=claim(c,id='c2',kind='suggestion',refs=('item1.style',),deps=() if mode=='none' else ('c1',),text='Optionally add a tan blazer.')
    review=audit(c,premise,'unsupported' if mode=='rejected_concern' else 'supported')
    out=check(p,o,c,premise,tip,reviews=(review,audit(c,tip,parents=(premise,))))
    assert out['claims'][1]['status']=='rejected'


@pytest.mark.parametrize('mode',['cycle','missing_dependency','duplicate_id','duplicate_dependency','too_many_suggestions'])
def test_graph_and_whole_output_bounds_fail_closed(mode):
    p,o=source(); c=h.compile_context(p,o); a=insight(c); b=insight(c,id='c2')
    if mode=='cycle':a['depends_on']=['c2'];b['depends_on']=['c1']
    elif mode=='missing_dependency':a['depends_on']=['c12']
    elif mode=='duplicate_id':b['id']='c1'
    elif mode=='duplicate_dependency':b['depends_on']=['c1','c1']
    else:
        tips=[claim(c,id=f'c{n}',kind='suggestion',text='Hypothetical change.',deps=('c1',)) for n in (2,3,4)]
        out=check(p,o,c,a,*tips)
        assert out['qualitative_status']=='withheld' and out['display_claims']==[]
        assert 'Suggestion budget' in out['protocol_error']
        return
    out=check(p,o,c,a,b)
    if mode=='duplicate_dependency':assert out['claims'][1]['status']=='rejected'
    else:assert 'protocol_error' in out
    assert not out['display_claims']


@pytest.mark.parametrize('mode',['foreign_context','changed_text','duplicate_review','model_owned_review','untyped_review'])
def test_audit_cannot_be_replayed_for_different_sources_or_text_or_supplied_by_model(mode):
    p,o=source(); c=h.compile_context(p,o); v=insight(c); decision=audit(c,v)
    value=envelope(c,v); reviews=(decision,)
    if mode=='foreign_context':decision=decision.model_copy(update=dict(input_sha256='0'*64));reviews=(decision,)
    elif mode=='changed_text':value['claims'][0]['text']='This is warm, protective cotton.'
    elif mode=='duplicate_review':reviews=(decision,decision)
    elif mode=='model_owned_review':value['semantic_reviews']=[decision.model_dump(mode='json')];reviews=()
    else:reviews=(decision.model_dump(mode='json'),)
    out=h.evaluate(p,o,json.dumps(value),semantic_reviews=reviews)
    assert 'protocol_error' in out and not out['display_claims']


@pytest.mark.parametrize('case',['R01','A01'])
def test_retained_uncited_raw_prose_stays_exact_and_is_not_fabricated_as_successful_hybrid(case):
    p,o=source(case); row=next(r for r in BANK['cases'] if r['id']==case)
    raw=row['exposed_qualitative_negative']['raw']
    out=h.evaluate(p,o,raw)
    assert out['raw']==raw and out['raw_sha256']==row['exposed_qualitative_negative']['sha256']
    assert 'protocol_error' in out and out['qualitative_status']=='withheld'


@pytest.mark.parametrize('mode',['score','duplicate_key','oversize','stale_source','unconfirmed_owner'])
def test_proof_input_and_protocol_failures_never_produce_review(mode):
    p,o=source();c=h.compile_context(p,o); v=insight(c); value=envelope(c,v); raw=json.dumps(value)
    if mode=='score':value['score']=100;raw=json.dumps(value)
    elif mode=='duplicate_key':raw=raw.replace('"claims":','"claims": [], "claims":',1)
    elif mode=='oversize':raw+=' '*16384
    elif mode=='stale_source':value['input_sha256']='0'*64;raw=json.dumps(value)
    else:
        p=p.model_copy(update=dict(confirmed_by='foreign-owner'))
        with pytest.raises(ValueError):h.evaluate(p,o,raw)
        return
    out=h.evaluate(p,o,raw)
    assert 'protocol_error' in out and not out['display_claims'] and out['scores'] is None


def test_independent_claim_can_survive_out_of_order_dag_without_mutation():
    p,o=source(); c=h.compile_context(p,o)
    a=insight(c);b=claim(c,id='c2',refs=('item1.colours',),deps=('c1',)); original=deepcopy([b,a])
    out=check(p,o,c,b,a,reviews=(audit(c,a),))
    assert [r['id'] for r in out['display_claims']]==['c2','c1']
    assert [b,a]==original and out['qualitative_status']=='limited_reviewed'


def test_scoring_cannot_be_injected_or_merged_into_hybrid():
    p,o=source();c=h.compile_context(p,o)
    with pytest.raises(TypeError):h.evaluate(p,o,json.dumps(envelope(c)),scores=dict(total=99))
    assert h.evaluate(p,o,json.dumps(envelope(c)))['scoring_performed'] is False


def test_exact_review_of_dependent_text_cannot_survive_a_changed_premise_with_same_id():
    p,o=source();c=h.compile_context(p,o);premise=insight(c)
    tip=claim(c,id='c2',kind='suggestion',refs=('item1.style',),deps=('c1',),text='Optionally keep this visual link if that is your styling aim.')
    tip_review=audit(c,tip,parents=(premise,))
    premise['text']='The clothing must be warm and comfortable.'
    out=check(p,o,c,premise,tip,reviews=(audit(c,premise),tip_review))
    assert 'premises were changed' in out['protocol_error'] and not out['display_claims']


def test_broad_occasion11_sources_survive_without_rerunning_nlp_or_inventing_rules():
    from app.application.outfit_review.activity_occasion import ActivityOccasion, identity_hash
    p,_=source('S01'); raw='I am playing volleyball.'
    value=dict(version='outfit-review-occasion-1.1.0',original_text=raw,context='review.athletic_activity',
        role='participant',dress_code=None,formality=None,grammar='declared_CPU_activity_not_model_inference',
        requirements=(),inferred_dress_code=False,activity=dict(start=5,end=len(raw)-1,text=raw[5:-1]),
        activity_class='athletic_activity',role_source=(),excluded_activities=(),qualifiers=(),requirement_sources=(),
        semantic_model=dict(source='scripted_CPU_contract_control'),classification_logits={},appearance_only=True)
    o=ActivityOccasion(**value,interpretation_sha256=identity_hash(value))
    c=h.compile_context(p,o)
    assert c['occasion']['activity']['text']=='playing volleyball'
    assert c['occasion']['appearance_only'] and c['requirements']==[]
    assert 'context.dress_code' not in c['references']
    damaged=o.model_copy(update=dict(role='spectator'))
    with pytest.raises(ValueError):h.compile_context(p,damaged)
