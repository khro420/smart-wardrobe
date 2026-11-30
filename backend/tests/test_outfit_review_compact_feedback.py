"""CPU adapter controls. Scripted proposals are not real model quality results."""
import copy,json
from hashlib import sha256
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from app.application.outfit_review import assessment_v133 as a, assessment_v132 as old, assessment_v13 as reader
from app.application.outfit_review.occasion import Occasion
from app.application.outfit_review.confirmation_v11 import parse_confirmation
from app.application.outfit_review.contract import ModelRun
from tests.test_outfit_review_relational_feedback import BANK,fixture,proposal
from tests.test_outfit_review_reasoned_feedback import wardrobe,confirmed,occasion
from tests.test_outfit_review_observation import fact
from tests.test_outfit_review_requirement_feedback import explicit,group,group_context
from tests.test_outfit_review_prototype import client,service,analyzed

EXPOSED=json.loads((Path(__file__).parent/'fixtures/outfit_review_compact_exposed.v133.json').read_text())


def compact(proof, context, inner=None):
    inner=inner or proposal(proof,context)
    return dict(version=a.VERSION,input_sha256=a._context(proof,context)[3],
                dimensions=[{k:copy.deepcopy(v) for k,v in d.items() if k!='evidence_refs'} for d in inner['dimensions']],
                advice=copy.deepcopy(inner['advice']))


def check(proof,context,out):
    schema=a.decoding_schema(proof,context)
    Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(out)
    raw=json.dumps(out)
    result=a.assess(proof,context,raw,proof.review.original.run)
    assert result['raw_judgments']==raw
    assert result['version']=='outfit-review-feedback-1.3.3'
    assert not result['rubric']['weights_redistributed']
    return result


@pytest.mark.parametrize('case',EXPOSED['cases'],ids=lambda c:c['id'])
def test_original_exposed_raw_is_still_rejected_and_not_rewritten(case):
    raw=case['raw_judgments'];assert sha256(raw.encode()).hexdigest()==case['raw_sha256']
    proof=parse_confirmation(json.dumps(case['confirmed']));context=Occasion.model_validate_json(json.dumps(case['occasion']))
    run=ModelRun.model_validate_json(json.dumps(case['model_run']))
    with pytest.raises(ValueError,match=case['original_error']):old.assess(proof,context,raw,run)
    with pytest.raises(ValueError):a.assess(proof,context,raw,run)
    assert not case['original_accepted'] and sha256(raw.encode()).hexdigest()==case['raw_sha256']


@pytest.mark.parametrize('case',EXPOSED['cases'],ids=lambda c:c['id'])
def test_separate_scripted_compact_control_preserves_subjective_proposal_without_old_redundant_fields(case):
    # NEW scripted contract control, never called a successful historical/model run.
    proof=parse_confirmation(json.dumps(case['confirmed']));context=Occasion.model_validate_json(json.dumps(case['occasion']))
    original=json.loads(case['raw_judgments']);out=compact(proof,context,original['assessment'])
    result=check(proof,context,out)
    assert result['verified_inner_judgments']==original['assessment']
    before=reader.assess(proof,context,json.dumps(original['assessment']),proof.review.original.run)
    assert [d['score'] for d in result['rubric']['dimensions']]==[d['score'] for d in before['rubric']['dimensions']]
    assert result['rubric']['score'] is None
    r=result['requirement_coverage']['decisions'][0]
    assert r['disposition']==('supported_conflict' if case['id']=='R01' else 'supported_alignment')
    for d,status in zip(result['rubric']['dimensions'],result['abstentions']):
        assert (status['reason']=='assessed')==(d['score'] is not None)
        if status['reason']!='assessed':assert status['reason']=='model_judgment_unresolved'
    assert result['rubric']['dimensions'][2]['score']==90
    assert 'unresolved_requirement' not in [x['reason'] for x in result['abstentions']]
    assert sha256(case['raw_judgments'].encode()).hexdigest()==case['raw_sha256']


@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_diverse_relationships_scores_coverage_layers_and_abstention_preserved(case):
    proof,context=fixture(case);inner=proposal(proof,context,case=case);out=compact(proof,context,inner)
    result=check(proof,context,out)
    before=reader.assess(proof,context,json.dumps(inner),proof.review.original.run)
    assert [d['relationships'] for d in result['rubric']['dimensions']]==[d['relationships'] for d in before['rubric']['dimensions']]
    assert result['rubric']['exact_score']==before['rubric']['exact_score']
    assert result['adapter']['canonical_sha256']
    if case.get('activity'):assert not result['requirement_coverage']['decisions']


@pytest.mark.parametrize('name',reader.base.DIMENSIONS)
def test_model_declining_known_dimension_is_not_forced_into_score_or_missing_facts(name):
    proof=confirmed(wardrobe());context=occasion('Library');out=compact(proof,context)
    d=next(d for d in out['dimensions'] if d['dimension']==name);d.update(anchor='not_assessable',relationships=[])
    result=check(proof,context,out)
    target=next(d for d in result['rubric']['dimensions'] if d['name']==name)
    assert target['score'] is None and result['rubric']['score'] is None
    assert next(x for x in result['abstentions'] if x['dimension']==name)['reason']=='model_judgment_unresolved'
    assert 'did not establish' in target['explanation'] and 'facts are retained' in target['explanation']


def test_explicit_conflict_is_derived_but_does_not_force_negative_occasion_score():
    proof,context=explicit();inner=proposal(proof,context)
    inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,compact(proof,context,inner))
    assert result['requirement_coverage']['decisions'][0]['disposition']=='supported_conflict'
    assert 'conflict' in result['overall_assessment']
    assert [d['score'] for d in result['rubric']['dimensions']]==[None,75,75,75]
    assert result['abstentions'][0]['reason']=='model_judgment_unresolved'


def test_valid_negative_occasion_does_not_penalize_internal_coherence_or_colour():
    proof,context=explicit();inner=proposal(proof,context,case={'occasion_effect':'purpose_tension'})
    result=check(proof,context,compact(proof,context,inner))
    assert [d['score'] for d in result['rubric']['dimensions']]==[25,75,75,75]
    assert result['rubric']['exact_score']=='55'
    assert [d['weight_percent'] for d in result['rubric']['dimensions']]==[40,25,20,15]


@pytest.mark.parametrize('bad',['invent_ref','omit_ref','wrong_dimension','duplicate_ref','wrong_input','bad_advice','wrong_order','invent_score','redundant_status','old_requirement_decision'])
def test_adapter_rejects_unsafe_proposal_instead_of_filling_or_repairing(bad):
    proof=confirmed(wardrobe());context=occasion('Library');out=compact(proof,context)
    d=out['dimensions'][1];r=d['relationships'][0]
    if bad=='invent_ref':r['basis'].append('item1.material')
    elif bad=='omit_ref':r['basis'].pop()
    elif bad=='wrong_dimension':r['basis'].append('item1.style')
    elif bad=='duplicate_ref':r['basis'].append(r['basis'][0])
    elif bad=='wrong_input':out['input_sha256']='0'*64
    elif bad=='bad_advice':out['advice']=[dict(dimension='style_consistency',relationship=1,action='preserve')]
    elif bad=='wrong_order':out['dimensions'][0],out['dimensions'][1]=out['dimensions'][1],out['dimensions'][0]
    elif bad=='invent_score':d['score']=90
    elif bad=='redundant_status':d['status']='assessed'
    else:out['requirement_decisions']=[]
    before=copy.deepcopy(out)
    with pytest.raises(ValueError):a.assess(proof,context,json.dumps(out),proof.review.original.run)
    assert out==before


def test_unknown_source_cannot_become_known_by_adapter():
    value=wardrobe(styles=False,patterns=False);value['items'][0]['colours']=fact()
    proof=confirmed(value);context=occasion('Library');out=compact(proof,context)
    result=check(proof,context,out)
    assert all(d['score'] is None for d in result['rubric']['dimensions'])
    assert all(x['reason']=='unknown_attributes' for x in result['abstentions'])
    assert 'item1.colours' not in result['reasoning_catalog']['facts']
    out['dimensions'][1]['anchor']='coherent'
    with pytest.raises(ValueError):a.assess(proof,context,json.dumps(out),proof.review.original.run)


@pytest.mark.parametrize('attribute',['material','primary_colour','silhouette','physical_performance'])
def test_nonvisual_or_unestablished_requirement_remains_explicitly_unresolved(attribute):
    proof=confirmed(wardrobe());context=group_context(group(attribute,['cotton' if attribute=='material' else 'black']))
    inner=proposal(proof,context);inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,compact(proof,context,inner))
    record=result['requirement_coverage']['decisions'][0]
    assert record['disposition']=='unresolved' and record['reason']=='unsupported_criteria'
    assert result['abstentions'][0]['reason']=='unresolved_requirement'
    assert 'remains unresolved' in result['sections'][0]['text']


def test_ambiguous_recorded_styles_remain_uncertain_not_inferred_from_activity():
    value=wardrobe()
    for item in value['items']:item['style']={'state':'observed','values':['casual','sporty']}
    proof=confirmed(value);_,context=explicit()
    inner=proposal(proof,context);inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,compact(proof,context,inner))
    entry=result['requirement_coverage']['decisions'][0]
    assert entry['disposition']=='unresolved' and entry['uncertainty_origin'].startswith('ambiguous_recorded')
    assert 'recorded appearance directions do not settle' in result['sections'][0]['text']
    assert 'the AI did not establish a defensible comparison' not in result['sections'][0]['text']


def test_distinct_mixed_evidence_and_exact_arithmetic_remain_model_owned():
    value=wardrobe()
    for i,colour in zip(value['items'],('red','green','white')):i['colours']=fact(colour)
    proof=confirmed(value);context=occasion('Library');out=compact(proof,context)
    out['dimensions'][1].update(anchor='mixed',relationships=[
        dict(effect='cohesion',mechanism='balance',goal='visual_continuity',significance='supporting',basis=['item1.colours','item2.colours']),
        dict(effect='competition',mechanism='balance',goal='focal_balance',significance='supporting',basis=['item2.colours','item3.colours'])])
    result=check(proof,context,out)
    assert result['rubric']['exact_score']=='275/4' and result['rubric']['dimensions'][1]['score']==50
    out['dimensions'][1]['relationships'][1]['basis']=['item1.colours','item2.colours']
    with pytest.raises(ValueError,match='Repeated or contradictory'):a.assess(proof,context,json.dumps(out),proof.review.original.run)


def test_no_positive_score_or_advice_is_manufactured_for_known_conflict():
    proof,context=explicit();out=compact(proof,context)
    with pytest.raises(ValueError):a.assess(proof,context,json.dumps(out),proof.review.original.run)
    for d in out['dimensions']:d.update(anchor='not_assessable',relationships=[])
    result=check(proof,context,out)
    assert result['rubric']['score'] is None and not result['suggestions'] and not result['strengths']
    assert all(d['score'] is None for d in result['rubric']['dimensions'])


def test_scope_refs_are_derived_metadata_and_never_added_to_relationship_basis():
    proof=confirmed(wardrobe());context=occasion('Library');out=compact(proof,context)
    canonical=a.adapt_proposal(proof,context,json.dumps(out),proof.review.original.run)
    for model,derived in zip(out['dimensions'],canonical['assessment']['dimensions']):
        assert model['relationships']==derived['relationships']
        assert 'evidence_refs' not in model and derived['evidence_refs']
    out['dimensions'][2]['relationships'][0]['basis']=['item1.role','item1.style']
    with pytest.raises(ValueError):a.adapt_proposal(proof,context,json.dumps(out),proof.review.original.run)


def test_model_schema_and_payload_remove_redundancy_without_losing_reasoning():
    proof,context=explicit(styles=['formal']*3);schema=a.decoding_schema(proof,context);payload=a.request_payload(proof,context)
    assert set(schema['properties'])=={'version','input_sha256','dimensions','advice'}
    for slot in schema['properties']['dimensions']['prefixItems']:
        for branch in slot['anyOf']:assert set(branch['properties'])=={'dimension','anchor','relationships'}
    assert payload['requirement_comparisons'][0]['disposition']=='supported_alignment'
    assert 'source' in payload['requirement_comparisons'][0]
    assert 'required' in payload and 'facts' in payload and 'anchors' in payload
    assert len(json.dumps(payload).encode())<=14000


def test_compact_runner_is_inactive_text_only_with_same_worker_and_guard(monkeypatch,tmp_path):
    from app.application.outfit_review import runtime
    from app.api import outfit_review_routes
    proof=confirmed(wardrobe());context=occasion('Library');tasks=[]
    monkeypatch.setattr(runtime.QwenCompactAssessor,'guarded',lambda self,execute:execute(tmp_path,tmp_path/'unused.exe'))
    def run(self,image,png,folder,exe,*,task):
        tasks.append(task);return task['parse'](json.dumps(compact(proof,context)),proof.review.original.run)
    monkeypatch.setattr(runtime.QwenObserver,'_run',run)
    result=runtime.QwenCompactAssessor().generate(proof,context)
    assert result['version']==a.FEEDBACK_VERSION and tasks[0]['text_only']
    assert runtime.QwenReasonedAssessor.assessment_module=='assessment_v12'
    assert 'QwenCompactAssessor' not in Path(outfit_review_routes.__file__).read_text()


def test_source_specific_short_summaries_keep_citations_without_repeating_garment_lists():
    proof=confirmed(wardrobe());context=occasion('Library');out=compact(proof,context)
    result=check(proof,context,out)
    assert any('casual' in text and text.startswith('Style:') for text in result['strengths'])
    assert any('black' in text and 'blue' in text and text.startswith('Colour:') for text in result['strengths'])
    assert all('black top' not in text for text in result['strengths'])
    assert result['sections'][2]['item_ids'] and result['rubric']['dimensions'][2]['relationships'][0]['basis']
    assert result['raw_judgments']==json.dumps(out)


@pytest.mark.parametrize('quantifier,values,expected',[
    ('none',['red'],'supported_alignment'),('none',['black'],'supported_conflict'),
    ('exists',['black','white'],'supported_alignment'),('all_present',['black'],'supported_conflict'),
])
def test_factual_quantifiers_and_or_are_derived_without_fashion_rules(quantifier,values,expected):
    proof=confirmed(wardrobe());context=group_context(group(values=values,role='base',quantifier=quantifier))
    inner=proposal(proof,context);inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,compact(proof,context,inner))
    assert result['requirement_coverage']['decisions'][0]['disposition']==expected
    assert result['rubric']['dimensions'][0]['score'] is None


def test_unknown_foot_state_does_not_become_model_or_requirement_uncertainty():
    value=wardrobe();value['feet_observation']='uncertain';proof=confirmed(value);context=occasion('Library')
    inner=proposal(proof,context);inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,compact(proof,context,inner))
    assert result['abstentions'][0]['reason']=='unknown_attributes'
    assert 'visible-foot state is unresolved' in result['sections'][0]['text']
    assert not result['requirement_coverage']['decisions']


def test_authenticated_disposable_compact_result_readback_preserves_confirmation_and_no_live_writes(client,service):
    from app.application.outfit_review.observation_v11 import Observation,parse_prediction
    source,context=explicit(styles=['formal']*3)
    def observer(image,png):
        value=source.review.original.prediction
        return Observation(image=image,run=source.review.original.run,raw_response=value.model_dump_json(),prediction=parse_prediction(value.model_dump_json()))
    service.observer=observer;service.occasion=lambda text:context
    service.judge=lambda proof,ctx:a.assess(proof,ctx,json.dumps(compact(proof,ctx)),proof.review.original.run)
    view=analyzed(service);service.confirm(view['id'],'alice',view['revision'],True)
    response=client.post(f"/api/v1/outfit-reviews/{view['id']}/review",json=dict(revision=view['revision'],occasion=context.original_text,use_ai=True,gpu_available=True))
    assert response.status_code==202;service.executor.submit(lambda:None).result(10)
    first=client.get(f"/api/v1/outfit-reviews/{view['id']}").json()
    assert first['confirmed'] and first['state']=='completed' and first['result']['version']==a.FEEDBACK_VERSION
    assert first['result']['requirement_coverage']['decisions'][0]['disposition']=='supported_alignment'
    assert first['result']['raw_judgments'] and first['result']['provenance']
    assert client.get(f"/api/v1/outfit-reviews/{view['id']}").json()['result']==first['result']
    assert client.get(f"/api/v1/outfit-reviews/{view['id']}",headers={'Authorization':''}).status_code==401
