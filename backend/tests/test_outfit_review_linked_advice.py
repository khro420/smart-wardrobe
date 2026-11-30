"""CPU generation/adapter controls, not fashion accuracy or real inference."""
import copy,json,itertools
from hashlib import sha256
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from app.application.outfit_review import assessment_v133g as a,assessment_v133 as old
from app.application.outfit_review.confirmation_v11 import parse_confirmation
from app.application.outfit_review.occasion import Occasion
from app.application.outfit_review.contract import ModelRun
from tests.test_outfit_review_compact_feedback import compact
from tests.test_outfit_review_relational_feedback import BANK,fixture,proposal
from tests.test_outfit_review_reasoned_feedback import wardrobe,confirmed,occasion
from tests.test_outfit_review_requirement_feedback import explicit,group,group_context
from tests.test_outfit_review_observation import fact

EXPOSED=json.loads((Path(__file__).parent/'fixtures/outfit_review_linked_advice_exposed.v133.json').read_text())


def linked(proof,context,inner=None):
    value=compact(proof,context,inner)
    assert not value['advice'], 'Test helper must not drop existing advice'
    return dict(version=a.VERSION,input_sha256=a._source(proof,context),
        dimensions=[{**d,'relationships':[{**r,'advice':'none'} for r in d['relationships']]} for d in value['dimensions']])


def check(proof,context,out):
    schema=a.decoding_schema(proof,context);Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(out)
    raw=json.dumps(out);result=a.assess(proof,context,raw,proof.review.original.run)
    assert result['raw_judgments']==raw and result['proposal_contract']==a.VERSION
    assert result['generation_contract']=='outfit-review-relationship-generation-1.5.0'
    assert result['version']=='outfit-review-feedback-1.3.3'
    return result


@pytest.mark.parametrize('case',EXPOSED['cases'],ids=lambda x:x['id'])
def test_actual_exposed_results_stay_exactly_rejected_or_accepted_in_old_reader(case):
    proof=parse_confirmation(json.dumps(case['confirmed']));context=Occasion.model_validate_json(json.dumps(case['occasion']))
    run=ModelRun.model_validate_json(json.dumps(case['model_run']));raw=case['raw_judgments']
    assert sha256(raw.encode()).hexdigest()==case['raw_sha256']
    if case['original_accepted']:
        result=old.assess(proof,context,raw,run)
        assert sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()==case['feedback_sha256']
    else:
        with pytest.raises(ValueError,match='Advice refers to an absent relationship'):old.assess(proof,context,raw,run)
    with pytest.raises(ValueError):a.assess(proof,context,raw,run)
    assert sha256(raw.encode()).hexdigest()==case['raw_sha256']


def test_no_advice_can_be_encoded_for_an_empty_relationship_list():
    proof,context=explicit();out=linked(proof,context)
    out['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,out)
    assert not result['compact_proposal']['advice'] and not result['suggestions']
    out['advice']=[dict(dimension='occasion_suitability',relationship=0,action='align_explicit_request')]
    assert list(Draft202012Validator(a.decoding_schema(proof,context)).iter_errors(out))
    with pytest.raises(ValueError):a.assess(proof,context,json.dumps(out),proof.review.original.run)


@pytest.mark.parametrize('action',['preserve','repeat_palette'])
def test_valid_positive_advice_is_bound_to_its_containing_relationship(action):
    proof=confirmed(wardrobe());context=occasion('Library');out=linked(proof,context)
    out['dimensions'][1]['relationships'][0]['advice']=action
    result=check(proof,context,out)
    assert result['compact_proposal']['advice']==[dict(dimension='colour_coordination',relationship=0,action=action)]
    assert result['suggestions'] and result['advice_evidence'][0]['evidence_refs']==out['dimensions'][1]['relationships'][0]['basis']


@pytest.mark.parametrize('anchor',['not_assessable','needs_attention'])
def test_explicit_tension_can_support_attached_hypothetical_advice_without_forcing_score(anchor):
    proof,context=explicit();inner=proposal(proof,context,case={'occasion_effect':'purpose_tension'})
    out=linked(proof,context,inner);out['dimensions'][0]['anchor']=anchor
    out['dimensions'][0]['relationships'][0]['advice']='align_explicit_request'
    result=check(proof,context,out)
    assert result['rubric']['dimensions'][0]['score']==(None if anchor=='not_assessable' else 25)
    assert result['rubric']['dimensions'][2]['score']==75
    assert 'hypothetical' in result['suggestions'][0]
    assert result['requirement_coverage']['decisions'][0]['disposition']=='supported_conflict'
    assert 'Independent requirement comparison:' in result['sections'][0]['text']
    assert 'AI occasion interpretation:' in result['sections'][0]['text']


def test_factual_conflict_is_clear_and_not_credited_to_absent_model_judgment():
    proof,context=explicit();out=linked(proof,context);out['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,out);text=result['sections'][0]['text']
    assert text.count('Independent requirement comparison:')==1 and text.count('Explicit requirement (formal)')==1
    assert 'AI occasion interpretation:' not in text and 'No complete AI occasion rating.' in text
    assert not result['suggestions'] and result['rubric']['score'] is None


def test_other_visual_requirement_uses_same_scoped_comparison_without_dress_rule():
    proof=confirmed(wardrobe());context=group_context(group(values=['black'],role='lower'))
    inner=proposal(proof,context);inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,linked(proof,context,inner));text=result['sections'][0]['text']
    assert result['requirement_coverage']['decisions'][0]['disposition']=='supported_conflict'
    assert 'black' in text and 'blue' in text and context.dress_code is None
    assert result['rubric']['dimensions'][0]['score'] is None


@pytest.mark.parametrize('bad',['preserve_concern','simplify_strength','align_style','palette_style','layer_without_layer','missing_basis','unknown_ref','score_conflict','root_index'])
def test_bad_actions_or_unsupported_judgments_are_rejected_not_removed(bad):
    proof=confirmed(wardrobe());context=occasion('Library');out=linked(proof,context)
    r=out['dimensions'][2]['relationships'][0]
    if bad=='preserve_concern':
        r.update(effect='competition',advice='preserve');out['dimensions'][2]['anchor']='needs_attention'
    elif bad=='simplify_strength':r['advice']='simplify'
    elif bad=='align_style':r['advice']='align_explicit_request'
    elif bad=='palette_style':r['advice']='repeat_palette'
    elif bad=='layer_without_layer':out['dimensions'][3]['relationships'][0]['advice']='explore_layer_change'
    elif bad=='missing_basis':r['basis'].pop()
    elif bad=='unknown_ref':r['basis'].append('item1.material')
    elif bad=='score_conflict':
        proof,context=explicit();out=linked(proof,context)
    else:r['relationship']=0
    original=copy.deepcopy(out)
    with pytest.raises(ValueError):a.assess(proof,context,json.dumps(out),proof.review.original.run)
    assert out==original


def test_three_actions_fail_existing_budget_without_truncation():
    proof=confirmed(wardrobe());context=occasion('Library');out=linked(proof,context)
    for d in out['dimensions'][:3]:d['relationships'][0]['advice']='preserve'
    with pytest.raises(ValueError,match='At most two'):a.assess(proof,context,json.dumps(out),proof.review.original.run)
    assert sum(r['advice']!='none' for d in out['dimensions'] for r in d['relationships'])==3


@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_diverse_existing_relationships_and_exact_scores_stay_unchanged(case):
    proof,context=fixture(case);inner=proposal(proof,context,case=case);out=linked(proof,context,inner)
    result=check(proof,context,out)
    previous=old.assess(proof,context,json.dumps(compact(proof,context,inner)),proof.review.original.run)
    assert result['rubric']['exact_score']==previous['rubric']['exact_score']
    assert [d['relationships'] for d in result['rubric']['dimensions']]==[d['relationships'] for d in previous['rubric']['dimensions']]
    assert [d['weight_percent'] for d in result['rubric']['dimensions']]==[40,25,20,15]
    assert not result['rubric']['weights_redistributed']


def test_mixed_concern_has_distinct_basis_and_only_the_concern_gets_simplify_advice():
    value=wardrobe()
    for i,colour in zip(value['items'],('red','green','white')):i['colours']=fact(colour)
    proof=confirmed(value);context=occasion('Library');out=linked(proof,context)
    out['dimensions'][1].update(anchor='mixed',relationships=[
        dict(effect='cohesion',mechanism='balance',goal='visual_continuity',significance='supporting',basis=['item1.colours','item2.colours'],advice='none'),
        dict(effect='competition',mechanism='balance',goal='focal_balance',significance='supporting',basis=['item2.colours','item3.colours'],advice='simplify')])
    result=check(proof,context,out)
    assert result['rubric']['exact_score']=='275/4'
    assert result['compact_proposal']['advice'][0]['relationship']==1
    assert 'subjective interpretation' in result['sections'][1]['text']
    assert 'differences alone do not establish competition' in result['sections'][1]['text']
    assert 'If you want' in result['suggestions'][0]
    out['dimensions'][1]['relationships'][1]['basis']=['item1.colours','item2.colours']
    with pytest.raises(ValueError,match='Repeated or contradictory'):a.assess(proof,context,json.dumps(out),proof.review.original.run)


def test_actual_layer_order_can_support_optional_layer_advice():
    case=next(c for c in BANK['cases'] if c['id']=='confirmed-layer');proof,context=fixture(case)
    out=linked(proof,context,proposal(proof,context,case=case))
    out['dimensions'][3]['relationships'][0].update(mechanism='layer_order',advice='explore_layer_change')
    result=check(proof,context,out)
    assert result['suggestions'] and 'hypothetical' not in result['facts'][0]['text']
    assert 'proposed layer change is not an observation' in result['suggestions'][0]


@pytest.mark.parametrize('attribute',['material','primary_colour'])
def test_unsupported_requirements_keep_unknown_and_no_advice(attribute):
    proof=confirmed(wardrobe());context=group_context(group(attribute,['cotton' if attribute=='material' else 'black']))
    inner=proposal(proof,context);inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,linked(proof,context,inner))
    assert result['requirement_coverage']['decisions'][0]['disposition']=='unresolved'
    assert not result['suggestions'] and 'remains unresolved' in result['sections'][0]['text']


def test_source_unknown_and_partial_insights_are_not_presented_as_complete_judgments():
    value=wardrobe(styles=False);proof=confirmed(value);context=occasion('Library')
    out=linked(proof,context);result=check(proof,context,out)
    assert result['rubric']['dimensions'][2]['score'] is None
    assert 'Unknown' in result['sections'][2]['text']
    proof=confirmed(wardrobe());out=linked(proof,context)
    out['dimensions'][3]['anchor']='not_assessable'
    result=check(proof,context,out)
    assert result['sections'][3]['text'].startswith('Limited AI insight; no complete rating.')
    assert any(s.startswith('Limited insight') and 'plain' in s for s in result['strengths'])
    assert result['rubric']['score'] is None


def test_unambiguous_alignment_and_ambiguous_style_source_keep_distinct_dispositions():
    proof,context=explicit(styles=['formal']*3);result=check(proof,context,linked(proof,context))
    assert result['requirement_coverage']['decisions'][0]['disposition']=='supported_alignment'
    value=wardrobe()
    for i in value['items']:i['style']={'state':'observed','values':['casual','sporty']}
    proof=confirmed(value);out=linked(proof,context);out['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,out)
    assert result['requirement_coverage']['decisions'][0]['disposition']=='unresolved'
    assert 'recorded appearance directions do not settle' in result['sections'][0]['text']


def test_non_repetitive_occasion_display_and_no_fabricated_differences():
    proof,context=explicit(styles=['formal']*3);out=linked(proof,context)
    result=check(proof,context,out);text=result['sections'][0]['text']
    assert text.count('Explicit requirement (formal)')==1
    assert 'presenter' in text and 'academic / presentation' in text
    assert 'Independent requirement comparison:' in text and 'AI occasion interpretation:' in text
    assert 'confirmed differences' not in result['sections'][2]['text']
    assert 'AI reads' in result['sections'][1]['text']


def test_generation_action_variants_always_respect_local_relation_binding():
    proof,context=explicit();schema=a.decoding_schema(proof,context);count=0
    def walk(value,name):
        nonlocal count
        if isinstance(value,dict):
            props=value.get('properties',{})
            if {'basis','effect','mechanism','goal','advice'}<=set(props):
                def values(field):return props[field].get('enum',[props[field].get('const')])
                for effect,mechanism,goal in itertools.product(values('effect'),values('mechanism'),values('goal')):
                    r=dict(effect=effect,mechanism=mechanism,goal=goal,basis=props['basis']['const'])
                    assert props['advice']['const'] in a._allowed_actions(r,name,context);count+=1
            for v in value.values():walk(v,name)
        elif isinstance(value,list):
            for v in value:walk(v,name)
    for name,slot in zip(a.reader.base.DIMENSIONS,schema['properties']['dimensions']['prefixItems']):walk(slot,name)
    assert count>20 and set(schema['properties'])=={'version','input_sha256','dimensions'}


def test_new_runner_is_inactive_with_same_parameters_guard_and_default(monkeypatch,tmp_path):
    from app.application.outfit_review import runtime
    from app.api import outfit_review_routes
    proof=confirmed(wardrobe());context=occasion('Library');calls=[]
    monkeypatch.setattr(runtime.QwenLinkedAdviceAssessor,'guarded',lambda self,execute:execute(tmp_path,tmp_path/'unused.exe'))
    def run(self,image,png,folder,exe,*,task):
        calls.append(task);return task['parse'](json.dumps(linked(proof,context)),proof.review.original.run)
    monkeypatch.setattr(runtime.QwenObserver,'_run',run)
    result=runtime.QwenLinkedAdviceAssessor().generate(proof,context)
    assert calls[0]['text_only'] and result['generation_contract']==a.GENERATION_CONTRACT
    assert runtime.QwenReasonedAssessor.assessment_module=='assessment_v12'
    assert 'QwenLinkedAdviceAssessor' not in Path(outfit_review_routes.__file__).read_text()
