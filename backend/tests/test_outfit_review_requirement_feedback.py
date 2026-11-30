"""Scripted CPU contract controls, NOT model quality or held-out accuracy."""
import copy
import json
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from app.application.outfit_review import assessment_v132 as a, requirement_coverage as coverage
from app.application.outfit_review import assessment_v131 as old, assessment_v13 as reader
from tests.test_outfit_review_relational_feedback import BANK, fixture, proposal
from tests.test_outfit_review_reasoned_feedback import wardrobe, confirmed, occasion
from tests.test_outfit_review_observation import fact
from tests.test_outfit_review_prototype import client, service, analyzed


def envelope(proof, context, inner=None):
    c = a.prepare(proof, context)[3]; catalog = coverage.catalog(context, c)
    inner = inner or proposal(proof, context)
    decisions = []
    for entry in catalog['requirements']:
        truth, reason = coverage.comparison(entry, c['facts'])
        decisions.append(dict(requirement_id=entry['id'], evidence_refs=entry['evidence_refs'],
            disposition='unresolved' if truth is None else 'supported_alignment' if truth else 'supported_conflict',
            reason=reason if truth is None else 'recorded_appearance_comparison'))
    if any(not entry['optional'] and decision['disposition']=='unresolved' for entry, decision in zip(catalog['requirements'], decisions)):
        inner['dimensions'][0].update(anchor='not_assessable', relationships=[])
    abstentions=[]
    for d in inner['dimensions']:
        name=d['dimension']
        unknown=any(set(i['unknown_fields']) & set(reader.FIELDS[name]) for i in c['inventory'])
        reason=('assessed' if d['anchor']!='not_assessable' else 'unknown_attributes' if unknown else
                'unresolved_requirement' if name=='occasion_suitability' and any(not entry['optional'] and x['disposition']=='unresolved' for entry,x in zip(catalog['requirements'],decisions)) else
                'unsupported_criteria' if name=='occasion_suitability' and not c['eligibility'][name] else 'model_judgment_unresolved')
        abstentions.append(dict(dimension=name,reason=reason))
    return dict(version=a.VERSION,coverage_sha256=catalog['sha256'],assessment=inner,requirement_decisions=decisions,abstentions=abstentions)


def check(proof, context, output):
    schema=a.decoding_schema(proof,context)
    Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(output)
    return a.assess(proof,context,json.dumps(output),proof.review.original.run)


def explicit(code='formal', styles=None):
    value=wardrobe()
    for item, style in zip(value['items'], styles or ['casual']*3):item['style']=fact(style)
    raw=f'I am presenting at university; the invitation explicitly specifies {code} attire.'
    context=occasion(raw).model_copy(update=dict(context='academic.presentation',role='presenter',dress_code=code,formality=code))
    return confirmed(value),context


def group_context(group, raw='I need a black top for the library.'):
    return occasion(raw).model_copy(update={'requirements':('Required group: '+json.dumps(group),)})


def group(attribute='palette_colour', values=None, operator='contains_any', role='upper', quantifier='exists'):
    return dict(id='g01',role=role,quantifier=quantifier,conditions=[dict(id='c01',attribute=attribute,operator=operator,values=values or ['black'])])


def test_exposed_f01_can_no_longer_omit_requirement_when_occasion_abstains():
    proof,context=explicit();inner=proposal(proof,context)
    inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    # The actual old failure shape: valid old output, but no requirement record.
    old.assess(proof,context,json.dumps(inner),proof.review.original.run)
    with pytest.raises(ValueError):a.assess(proof,context,json.dumps(inner),proof.review.original.run)
    out=envelope(proof,context,inner);out['requirement_decisions']=[]
    with pytest.raises(ValueError,match='Every compiled'):a.assess(proof,context,json.dumps(out),proof.review.original.run)
    out=envelope(proof,context,inner);result=check(proof,context,out)
    assert result['rubric']['dimensions'][0]['score'] is None
    assert 'conflicts with' in result['sections'][0]['text'] and 'formal' in result['sections'][0]['text']
    assert result['rubric']['dimensions'][2]['score']==75
    assert result['rubric']['score'] is None


def test_supported_conflict_keeps_coherent_style_and_exact_independent_weights():
    proof,context=explicit();inner=proposal(proof,context,case={'occasion_effect':'purpose_tension'})
    result=check(proof,context,envelope(proof,context,inner))
    assert [d['score'] for d in result['rubric']['dimensions']]==[25,75,75,75]
    assert result['rubric']['exact_score']=='55'
    assert [d['weight_percent'] for d in result['rubric']['dimensions']]==[40,25,20,15]
    assert not result['rubric']['weights_redistributed']
    assert 'Purpose: academic / presentation as presenter.' in result['sections'][0]['text']
    assert 'explicit' not in result['sections'][2]['text'].lower()


@pytest.mark.parametrize('code',['formal','smart_casual','sporty'])
def test_explicit_appearance_alignment_is_source_bound_not_invented_event_policy(code):
    proof,context=explicit(code,[code]*3);out=envelope(proof,context);result=check(proof,context,out)
    r=result['requirement_coverage']['decisions'][0]
    assert r['disposition']=='supported_alignment' and r['source']['text']==context.original_text
    assert r['source']['precision']=='whole_request' and r['pointer']=='/dress_code+formality'
    assert 'not certified event compliance' in result['sections'][0]['text']


def test_unresolved_with_complete_facts_is_visible_model_abstention_not_missing_source():
    proof,context=explicit();inner=proposal(proof,context)
    inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    out=envelope(proof,context,inner);out['requirement_decisions'][0].update(disposition='unresolved',reason='model_judgment_unresolved')
    out['abstentions'][0]['reason']='unresolved_requirement'
    result=check(proof,context,out)
    assert 'AI did not establish' in result['sections'][0]['text']
    assert 'does not mean garment evidence is missing' in result['sections'][0]['text']
    assert 'compliance is not established' in result['overall_assessment']


@pytest.mark.parametrize('attribute',['material','primary_colour','secondary_colour','silhouette','physical_performance','category'])
def test_unsupported_or_unestablished_criteria_remain_explicitly_unresolved(attribute):
    proof=confirmed(wardrobe());context=group_context(group(attribute,['cotton' if attribute=='material' else 'black']))
    result=check(proof,context,envelope(proof,context))
    r=result['requirement_coverage']['decisions'][0]
    assert r['disposition']=='unresolved' and r['reason']=='unsupported_criteria'
    assert result['rubric']['dimensions'][0]['score'] is None
    assert 'remains unresolved' in result['sections'][0]['text']


@pytest.mark.parametrize('operator,values,expected',[
    ('contains_any',['black','white'],'supported_alignment'),
    ('contains_all',['black','white'],'supported_conflict'),
])
def test_or_and_all_preserve_actual_set_semantics(operator,values,expected):
    proof=confirmed(wardrobe());context=group_context(group(values=values,operator=operator))
    result=check(proof,context,envelope(proof,context))
    assert result['requirement_coverage']['decisions'][0]['disposition']==expected


def test_same_member_conjunction_cannot_borrow_attributes_from_another_garment():
    value=wardrobe();value['items'][0]['pattern']=fact('striped');value['items'][1]['pattern']=fact('plain')
    g=group(values=['black'],role='base',quantifier='exists')
    g['conditions'].append(dict(id='c02',attribute='pattern',operator='in',values=['plain']))
    proof=confirmed(value);context=group_context(g);result=check(proof,context,envelope(proof,context))
    assert result['requirement_coverage']['decisions'][0]['disposition']=='supported_conflict'


@pytest.mark.parametrize('quantifier,values,expected',[
    ('none',['red'],'supported_alignment'),('none',['black'],'supported_conflict'),
    ('all_present',['black'],'supported_conflict'),('exists',['blue'],'supported_alignment'),
])
def test_negation_and_quantified_scope(quantifier,values,expected):
    proof=confirmed(wardrobe());context=group_context(group(values=values,role='base',quantifier=quantifier))
    result=check(proof,context,envelope(proof,context))
    assert result['requirement_coverage']['decisions'][0]['disposition']==expected


def test_unknown_or_ambiguous_style_cannot_be_asserted_as_conflict():
    proof,context=explicit(styles=['casual','formal','casual'])
    value=wardrobe();value['items'][0]['style']=fact();proof=confirmed(value)
    inner=proposal(proof,context);inner['dimensions'][0].update(anchor='not_assessable',relationships=[])
    out=envelope(proof,context,inner);result=check(proof,context,out)
    # A known counterexample can refute an all-present group without converting
    # an unknown sibling to a known fact; it still cannot supply a dimension score.
    assert result['rubric']['dimensions'][0]['score'] is None
    assert 'item1.style' not in result['reasoning_catalog']['facts']
    for item in value['items']:item['style']={'state':'observed','values':['casual','formal']}
    proof=confirmed(value);out=envelope(proof,context);result=check(proof,context,out)
    assert result['requirement_coverage']['decisions'][0]['disposition']=='supported_alignment'
    # Coexisting styles without the requested label do not prove incompatibility.
    for item in value['items']:item['style']={'state':'observed','values':['casual','sporty']}
    proof=confirmed(value);out=envelope(proof,context);result=check(proof,context,out)
    assert result['requirement_coverage']['decisions'][0]['disposition']=='unresolved'


@pytest.mark.parametrize('field,value',[('pattern','striped'),('sleeve_length','long')])
def test_supported_visual_vocabulary_bridges(field,value):
    data=wardrobe();data['items'][0][field]=fact(value)
    proof=confirmed(data);context=group_context(group(field,['stripe' if field=='pattern' else 'wrist-length'],operator='in'))
    result=check(proof,context,envelope(proof,context))
    assert result['requirement_coverage']['decisions'][0]['disposition']=='supported_alignment'


@pytest.mark.parametrize('tamper', ['align_conflict','conflict_align','invent_ref','omit_ref','wrong_id','wrong_hash','missing_record','wrong_reason','contradictory_score'])
def test_independent_rejection_not_schema_only(tamper):
    proof,context=explicit(styles=['formal']*3) if tamper=='conflict_align' else explicit()
    inner=proposal(proof,context,case={'occasion_effect':'cohesion' if tamper=='conflict_align' else 'purpose_tension'})
    out=envelope(proof,context,inner);decision=out['requirement_decisions'][0]
    if tamper=='align_conflict':decision['disposition']='supported_alignment'
    elif tamper=='conflict_align':decision['disposition']='supported_conflict'
    elif tamper=='invent_ref':decision['evidence_refs'].append('item1.material')
    elif tamper=='omit_ref':decision['evidence_refs'].pop()
    elif tamper=='wrong_id':decision['requirement_id']='req99'
    elif tamper=='wrong_hash':out['coverage_sha256']='0'*64
    elif tamper=='missing_record':out['requirement_decisions']=[]
    elif tamper=='wrong_reason':decision.update(disposition='unresolved',reason='unknown_attributes')
    else:
        decision.update(disposition='unresolved',reason='model_judgment_unresolved')
    with pytest.raises(ValueError):a.assess(proof,context,json.dumps(out),proof.review.original.run)


def test_optional_requirement_does_not_become_mandatory_or_numerical_penalty():
    proof=confirmed(wardrobe());optional=dict(role='lower',quantifier='exists',predicates=[dict(attribute='primary_colour',operator='in',values=['red'])])
    context=occasion('I would prefer red trousers for the library.').model_copy(update={'requirements':('Optional wish (not mandatory): '+json.dumps(optional),)})
    result=check(proof,context,envelope(proof,context))
    assert result['requirement_coverage']['decisions'][0]['optional']
    assert 'Optional wish' in result['sections'][0]['text']
    assert result['rubric']['dimensions'][2]['score']==75


def test_broad_activity_does_not_create_any_dress_code():
    case=next(x for x in BANK['cases'] if x['id']=='sport-appearance-only')
    proof,context=fixture(case);result=check(proof,context,envelope(proof,context))
    assert not result['requirement_coverage']['decisions']
    assert result['rubric']['dimensions'][0]['score'] is None
    assert 'physical suitability' in result['sections'][0]['text']


def test_compiled_clause_span_and_typed_conditions_preserved_without_reparsing():
    raw='I am playing volleyball and I need a formal outfit.';start=raw.index('I need')
    source=dict(start=start,end=len(raw),text=raw[start:])
    typed=dict(source=source,request={},hard_intent={'conditions':{'groups':[group('style',['formal'],role='all_selected',quantifier='all_present')]}},optional=None)
    context=occasion(raw).model_copy(update={'requirements':(json.dumps(typed),)})
    proof=confirmed(wardrobe());result=check(proof,context,envelope(proof,context))
    entry=result['requirement_coverage']['decisions'][0]
    assert entry['source']==dict(**source,precision='compiled_clause')
    assert entry['disposition']=='supported_conflict' and 'footwear' not in entry['applicable_items']
    typed['source']['text']='formal'
    with pytest.raises(ValueError,match='Requirement source'):a.request_payload(proof,context.model_copy(update={'requirements':(json.dumps(typed),)}))


@pytest.mark.parametrize('reason',['unknown_attributes','unsupported_criteria','unresolved_requirement'])
def test_complete_facts_cannot_claim_a_fictitious_abstention_cause(reason):
    proof=confirmed(wardrobe());context=occasion('Library');out=envelope(proof,context)
    out['assessment']['dimensions'][1].update(anchor='not_assessable',relationships=[])
    out['abstentions'][1]['reason']=reason
    with pytest.raises(ValueError):a.assess(proof,context,json.dumps(out),proof.review.original.run)


def test_model_abstention_explanation_does_not_claim_missing_evidence():
    proof=confirmed(wardrobe());context=occasion('Library');out=envelope(proof,context)
    out['assessment']['dimensions'][1].update(anchor='not_assessable',relationships=[])
    out['abstentions'][1]['reason']='model_judgment_unresolved'
    result=check(proof,context,out)
    assert 'confirmed facts are retained' in result['sections'][1]['text']
    assert 'No defensible whole-outfit judgment' not in result['sections'][1]['text']
    assert result['rubric']['score'] is None


@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_historical_reader_scores_and_raw_inner_judgments_are_not_changed(case):
    proof,context=fixture(case);inner=proposal(proof,context,case=case);out=envelope(proof,context,inner)
    before=reader.assess(proof,context,json.dumps(inner),proof.review.original.run)
    result=check(proof,context,out)
    assert result['rubric']['exact_score']==before['rubric']['exact_score']
    assert [d['score'] for d in result['rubric']['dimensions']]==[d['score'] for d in before['rubric']['dimensions']]
    assert result['verified_inner_judgments']==inner
    assert result['raw_judgments']==json.dumps(out)
    assert result['version']=='outfit-review-feedback-1.3.2'


def test_requirement_runner_is_inactive_text_only_with_unchanged_runtime(monkeypatch,tmp_path):
    from app.application.outfit_review import runtime
    from app.api import outfit_review_routes
    proof,context=explicit(styles=['formal']*3);calls=[]
    monkeypatch.setattr(runtime.QwenRequirementAssessor,'guarded',lambda self,execute:execute(tmp_path,tmp_path/'unused.exe'))
    def run(self,image,png,folder,exe,*,task):
        calls.append(task);return task['parse'](json.dumps(envelope(proof,context)),proof.review.original.run)
    monkeypatch.setattr(runtime.QwenObserver,'_run',run)
    result=runtime.QwenRequirementAssessor().generate(proof,context)
    assert result['version']==a.FEEDBACK_VERSION and calls[0]['text_only']
    assert runtime.QwenReasonedAssessor.assessment_module=='assessment_v12'
    assert 'QwenRequirementAssessor' not in Path(outfit_review_routes.__file__).read_text()


def test_exposed_f02_shape_alignment_keeps_partial_scores_without_overall():
    value=wardrobe();value['items']=[value['items'][0],value['items'][2]]
    value['items'][0].update(category='dress',role='one_piece',colours=fact('teal'))
    value['items'][1]['colours']=fact('silver')
    for item in value['items']:item['style']=fact('formal')
    proof=confirmed(value)
    context=occasion('I am attending a wedding as a guest; my invitation explicitly specifies formal attire.').model_copy(update=dict(context='ceremony.wedding',role='guest',dress_code='formal',formality='formal'))
    inner=proposal(proof,context)
    for index in (0,2):
        inner['dimensions'][index]['anchor']='strong'
        inner['dimensions'][index]['relationships'][0]['significance']='defining'
    for index in (1,3):inner['dimensions'][index].update(anchor='not_assessable',relationships=[])
    result=check(proof,context,envelope(proof,context,inner))
    assert [d['score'] for d in result['rubric']['dimensions']]==[90,None,90,None]
    assert result['rubric']['score'] is None
    assert result['requirement_coverage']['decisions'][0]['disposition']=='supported_alignment'


def test_opaque_legacy_criterion_is_retained_not_discarded():
    proof=confirmed(wardrobe());context=occasion('Cotton clothing for a library visit.').model_copy(update={'requirements':('Required material: cotton',)})
    result=check(proof,context,envelope(proof,context))
    entry=result['requirement_coverage']['decisions'][0]
    assert entry['typed']=='Required material: cotton' and entry['disposition']=='unresolved'
    assert entry['source']['text']==context.original_text


def test_unknown_foot_state_is_not_misreported_as_unsupported_activity():
    value=wardrobe();value['feet_observation']='uncertain'
    proof=confirmed(value);context=occasion('Library');out=envelope(proof,context)
    out['assessment']['dimensions'][0].update(anchor='not_assessable',relationships=[])
    out['abstentions'][0]['reason']='unknown_attributes'
    result=check(proof,context,out)
    assert 'visible-foot state is unresolved' in result['sections'][0]['text']
    out['abstentions'][0]['reason']='unsupported_criteria'
    with pytest.raises(ValueError,match='unsupported criteria'):a.assess(proof,context,json.dumps(out),proof.review.original.run)


def test_partial_requirement_comparison_cannot_be_relabelled_a_scored_occasion():
    proof,context=explicit();inner=proposal(proof,context,case={'occasion_effect':'purpose_tension'})
    out=envelope(proof,context,inner);out['requirement_decisions'][0].update(disposition='unresolved',reason='model_judgment_unresolved')
    with pytest.raises(ValueError,match='Unresolved mandatory'):a.assess(proof,context,json.dumps(out),proof.review.original.run)


def test_mixed_judgment_still_requires_distinct_source_bases():
    value=wardrobe();value['items'][0]['colours']=fact('red');value['items'][1]['colours']=fact('green');value['items'][2]['colours']=fact('white')
    proof=confirmed(value);context=occasion('Library');inner=proposal(proof,context)
    inner['dimensions'][1].update(anchor='mixed',relationships=[
        dict(effect='cohesion',mechanism='balance',goal='visual_continuity',significance='supporting',basis=['item1.colours','item2.colours']),
        dict(effect='competition',mechanism='balance',goal='focal_balance',significance='supporting',basis=['item2.colours','item3.colours'])])
    out=envelope(proof,context,inner);result=check(proof,context,out)
    assert result['rubric']['exact_score']=='275/4'
    out['assessment']['dimensions'][1]['relationships'][1]['basis']=['item1.colours','item2.colours']
    with pytest.raises(ValueError,match='Repeated or contradictory'):a.assess(proof,context,json.dumps(out),proof.review.original.run)


def test_authenticated_disposable_confirmation_result_replay_keeps_raw_provenance(client,service):
    from app.application.outfit_review.observation_v11 import Observation,parse_prediction
    declared,context=explicit()
    def observer(image,png):
        value=declared.review.original.prediction
        return Observation(image=image,run=declared.review.original.run,raw_response=value.model_dump_json(),prediction=parse_prediction(value.model_dump_json()))
    service.observer=observer;service.occasion=lambda text:context
    service.judge=lambda proof,ctx:a.assess(proof,ctx,json.dumps(envelope(proof,ctx,proposal(proof,ctx,case={'occasion_effect':'purpose_tension'}))),proof.review.original.run)
    view=analyzed(service);service.confirm(view['id'],'alice',view['revision'],True)
    response=client.post(f"/api/v1/outfit-reviews/{view['id']}/review",json=dict(revision=view['revision'],occasion=context.original_text,use_ai=True,gpu_available=True))
    assert response.status_code==202
    service.executor.submit(lambda:None).result(10)
    first=client.get(f"/api/v1/outfit-reviews/{view['id']}").json()
    assert first['state']=='completed' and first['confirmed']
    result=first['result'];assert result['version']==a.FEEDBACK_VERSION
    assert result['requirement_coverage']['decisions'][0]['disposition']=='supported_conflict'
    assert result['raw_judgments'] and result['verified_inner_judgments'] and result['provenance']
    again=client.get(f"/api/v1/outfit-reviews/{view['id']}").json()
    assert again['result']==result and again['revision']==view['revision']
    assert client.get(f"/api/v1/outfit-reviews/{view['id']}",headers={'Authorization':''}).status_code==401
