"""Review-only activity semantics. Real cached CPU NLI/spaCy; no GPU calls."""
import json,copy
import pytest
from app.application.outfit_review.activity_occasion import interpret_for_review,ActivityOccasion
from app.application.outfit_review.occasion import interpret as legacy
from app.application.outfit_review import assessment_v12 as feedback
from tests.test_outfit_review_reasoned_feedback import confirmed, proposal, wardrobe
from tests.test_outfit_review_prototype import service,client,analyzed


@pytest.mark.parametrize('text',[
    "I'm wearing this outfit to play volleyball.",
    'I am playing badminton.',
    'I am playing football.',
    'I am going for a run.',
    'I am working out at the gym.',
    'We are training at the gym this evening.',
    "im going to play volleyball with my coach",
    'Playing volleyball.',
    'Could you review my outfit for playing volleyball?',
])
def test_broad_physical_activities_are_source_grounded_without_clothing_rules(text):
    result=interpret_for_review(text)
    assert isinstance(result,ActivityOccasion)
    assert result.activity_class=='athletic_activity' and result.role=='participant'
    assert result.original_text==text and result.activity.text==text[result.activity.start:result.activity.end]
    assert result.dress_code is None and result.formality is None and result.appearance_only
    assert result.requirements==()
    assert ActivityOccasion.model_validate_json(result.model_dump_json())==result


def test_spectator_role_is_distinct_and_source_bound():
    result=interpret_for_review("I'm going to watch a volleyball match.")
    assert result.activity_class=='athletic_activity' and result.role=='spectator'
    assert any('watch' in span.text for span in result.role_source)


@pytest.mark.parametrize('text',[
    "I'm going to the library to study.",
    "I have a job interview as a candidate.",
    "I have a job interview as an interviewer.",
    "I'm going to a friend's wedding.",
    "I'm meeting friends at a cafe.",
])
def test_existing_accepted_occasions_keep_identical_legacy_interpretation(text):
    assert interpret_for_review(text)==legacy(text)


@pytest.mark.parametrize('text',[
    'Please buy a striped shirt for me.',
    'Can you order jeans online?',
    'I want you to buy a shirt for me.',
    'Could you review my outfit and order shoes for me?',
    'I have a job interview.',
    'I am going to a volleyball match.',
    'I am not going to play volleyball.',
    'I am playing volleyball and not playing volleyball.',
    'I am playing volleyball or going to a wedding.',
    'I am playing volleyball and need injury protection.',
    'I am playing volleyball and must be waterproof.',
    'I want to look sporty.',
])
def test_unclear_unsupported_and_unrelated_requests_refuse_without_silent_fallback(text):
    with pytest.raises(ValueError):interpret_for_review(text)


def test_supported_requirement_is_retained_as_unassessed_source_not_a_garment_fact():
    text='I am playing volleyball and I need a black top.'
    result=interpret_for_review(text)
    assert result.requirements and result.requirement_sources[0].text=='I need a black top.'
    assert 'black' in result.requirements[0] and 'upper' in result.requirements[0]


def test_explicit_appearance_requirement_is_never_replaced_by_a_sport_default():
    result=interpret_for_review('I am playing volleyball and I need a formal outfit.')
    # The unchanged compiler represents this as an all-selected style condition,
    # not the scalar dress-code/formality slot. Retain its actual contract.
    requirement=json.loads(result.requirements[0])
    group=requirement['hard_intent']['conditions']['groups'][0]
    assert group['role']=='all_selected' and group['conditions'][0]['attribute']=='style'
    assert group['conditions'][0]['values']==['formal']
    assert result.formality is None and result.dress_code is None and not result.inferred_dress_code


def test_unavailable_semantic_assets_fail_closed(monkeypatch):
    from app.application.outfit_review import activity_occasion as adapter
    from app.development.mixed_wardrobe.semantic_model import ModelUnavailable
    from app.application.outfit_review.occasion import OccasionUnavailable
    monkeypatch.setattr(adapter,'interpret_legacy',lambda raw:(_ for _ in ()).throw(ValueError('Outside old context set')))
    monkeypatch.setattr(adapter,'_broad',lambda raw:(_ for _ in ()).throw(ModelUnavailable('Unavailable')))
    with pytest.raises(OccasionUnavailable):adapter.interpret_for_review('I am playing volleyball.')


def test_authenticated_disposable_request_reaches_feedback_without_gpu(client,service):
    from app.application.outfit_review.feedback import review_outfit
    view=analyzed(service);service.confirm(view['id'],'alice',view['revision'],True)
    service.occasion=interpret_for_review
    called=[]
    def judge(proof,occasion):
        called.append(occasion)
        return review_outfit(proof,occasion)  # Explicit CPU test double, not Qwen.
    service.judge=judge
    response=client.post(f"/api/v1/outfit-reviews/{view['id']}/review",json={
        'revision':view['revision'],'occasion':"I'm wearing this outfit to play volleyball.",'use_ai':True,'gpu_available':True})
    assert response.status_code==202
    # A cold CPU spaCy/transformers load is part of this isolated functional
    # check, not a ten-second production latency contract or a GPU timeout.
    service.executor.submit(lambda:None).result(30)
    result=client.get(f"/api/v1/outfit-reviews/{view['id']}").json()
    assert result['state']=='completed' and result['confirmed']
    assert len(called)==1 and called[0].activity_class=='athletic_activity'
    assert result['result']['occasion']['activity']['text'].endswith('play volleyball')
    assert result['prediction']==view['prediction'] and result['revision']==view['revision']


@pytest.mark.parametrize('tamper',['span','digest','code'])
def test_source_identity_cannot_be_changed(tamper):
    value=json.loads(interpret_for_review("I'm wearing this outfit to play volleyball.").model_dump_json())
    if tamper=='span':value['activity']['text']='play football'
    elif tamper=='code':value['dress_code']='sporty'
    else:value['interpretation_sha256']='0'*64
    with pytest.raises(ValueError):ActivityOccasion.model_validate_json(json.dumps(value))


def test_activity_reaches_grounded_feedback_and_refuses_forced_occasion_score():
    occasion=interpret_for_review("I'm wearing this outfit to play volleyball.")
    proof=confirmed(wardrobe())
    payload=feedback.request_payload(proof,occasion)
    assert 'volleyball' in payload['occasion']['stated_activity']['text']
    assert not payload['eligibility']['occasion_suitability']
    raw=proposal(proof,occasion)
    result=feedback.assess(proof,occasion,json.dumps(raw),proof.review.original.run)
    assert result['version']=='outfit-review-feedback-1.2.0'
    assert result['occasion']['activity']['text']==occasion.activity.text
    assert result['rubric']['score'] is None and result['rubric']['weights_redistributed'] is False
    assert [d['weight_percent'] for d in result['rubric']['dimensions']]==[40,25,20,15]
    assert not any(word in text.lower() for text in result['strengths'] for word in ('sweat absorption','injury protection','good grip'))
    forced=copy.deepcopy(raw);forced['dimensions'][0]['anchor']='strong'
    with pytest.raises(ValueError):feedback.assess(proof,occasion,json.dumps(forced),proof.review.original.run)
