"""Focused deployment/occasion regressions, not fresh NLP accuracy evidence."""
from copy import deepcopy
import json
from pathlib import Path

import pytest

from app.application.outfit_review import review_dispatch as dispatch,review_feedback_v148 as feedback,review_request_v128 as reader
from app.application.outfit_review import review_request_v127 as previous,review_request_candidate as legacy,review_reference
from tests.test_outfit_review_request_understanding import parsed
from tests.reviewer_conversation_controls import unavailable
from tests.test_reviewer_comprehensive_feedback import setup,fixture
from tests.test_outfit_review_request_feedback import no_execution,active,env,source
from tests.test_reviewer_completion import temporary
from tests.test_reviewer_colour_feedback import body

pytestmark=pytest.mark.usefixtures('no_execution')


def question(tail='a wedding',subject='outfit'):
    text='Is this '+subject+' suitable for '+tail+'?'
    # Explicit dependency controls; the pretrained parser is not called.
    annotations=[('AUX','be','ROOT',0),('DET','this','det',2),('NOUN',subject,'nsubj',0),('ADJ','suitable','acomp',0),('ADP','for','prep',3)]
    words=tail.split();noun=5+len(words)-1
    if 'as' in words:noun=5+words.index('as')-1
    for i,w in enumerate(words,5):
        if w in ('a','an','the'):annotations.append(('DET',w,'det',i+1))
        elif w=='as':annotations.append(('ADP',w,'prep',noun))
        elif i>noun:annotations.append(('NOUN',w,'pobj',5+words.index('as')))
        else:annotations.append(('NOUN',w,'pobj',4))
    annotations.append(('PUNCT','?','punct',0))
    return text,parsed(text,annotations,0)


def interpret(text,doc):
    return reader.interpret(text,'','',parser=lambda _:doc,compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)


@pytest.mark.parametrize('tail,context,role',[
    ('a wedding','ceremony.wedding','unspecified'),('the office','professional.office_day','unspecified'),
    ('a presentation as an attendee','academic.presentation','attendee'),
    ('an interview as the candidate','review.interview','candidate'),('a date','social.date','unspecified')])
def test_ordinary_occasion_questions_use_existing_single_parse(tail,context,role):
    raw,doc=question(tail);value=interpret(raw,doc)
    assert value['fully_interpreted'] and not value['clauses']
    assert value['occasions'][0]['interpretation']['context']==context
    assert value['occasions'][0]['interpretation']['role']==role
    assert value['occasions'][0]['interpretation']['dress_code'] is None
    assert value['sources']==dict(goal=raw,occasion='',requirements='')
    before=previous.interpret(raw,'','',parser=lambda _:doc,compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert value['occasions']==before['occasions'] and value['semantic_evidence']==before['semantic_evidence']
    assert reader.validate(value,value['sources'])==value


def test_historical_default_reproduces_ordinary_wedding_refusal_without_inference():
    raw,doc=question()
    def event(text):
        return dict(version='outfit-review-occasion-1.0.0',original_text=text,context='ceremony.wedding',role='unspecified',dress_code=None,formality=None,grammar='CPU_CONTROL',interpretation_sha256='a'*64,requirements=[])
    old=legacy.interpret(raw,'','',parser=lambda _:doc,compiler=unavailable,occasion_reader=event,proposal_reader=unavailable)
    assert not old['fully_interpreted'] and old['unresolved'] and not old['occasions']
    assert interpret(raw,doc)['fully_interpreted']


def test_unrelated_subject_and_ambiguous_role_are_not_silently_accepted():
    raw,doc=question(subject='engine');assert not interpret(raw,doc)['fully_interpreted']
    raw,doc=question('a presentation');value=interpret(raw,doc)
    assert value['unresolved'] and value['occasions'][0]['interpretation']['role_resolution']=='unresolved'


def test_no_setting_uses_modern_default_and_explicit_historical_override_still_works(monkeypatch):
    monkeypatch.delenv(dispatch.OVERRIDE,raising=False)
    status=dispatch.capabilities()
    assert status['request_interpretation_version']==reader.VERSION
    assert status['request_feedback_version']==feedback.VERSION
    assert status['request_version_source']=='current_default' and not status['historical_request_override']
    for old in (dispatch.LEGACY,dispatch.CURRENT,dispatch.CONVERSATION):assert dispatch.resolve(old)[1]!=feedback.VERSION
    monkeypatch.setenv(dispatch.OVERRIDE,dispatch.CURRENT)
    assert dispatch.capabilities()['historical_request_override']
    assert dispatch.capabilities()['request_feedback_version']=='active-review-request-feedback-1.3.0'
    with pytest.raises(ValueError):dispatch.resolve(reader.VERSION)


def test_resource_comparison_is_read_only_and_does_not_claim_hash_verification(monkeypatch,tmp_path):
    from app.development.mixed_wardrobe import semantic_model
    monkeypatch.setattr(semantic_model,'load',lambda:pytest.fail('No model loading'))
    monkeypatch.setattr(semantic_model,'ready',lambda:pytest.fail('No readiness/model loading'))
    monkeypatch.setattr(semantic_model,'ASSETS',tmp_path)
    status=dispatch.language_resources()
    assert not status['metadata_matches'] and status['missing_or_wrong_size_files']
    assert not status['full_integrity_verified'] and not status['models_loaded']
    assert status['model']=='cross-encoder/nli-MiniLM2-L6-H768' and len(status['implementation_sha256'])==64
    assert str(tmp_path) not in json.dumps(status)


def event(context='ceremony.wedding',role='unspecified'):
    return dict(context=context,role=role,original_text='occasion',dress_code=None,formality=None,requirements=[])


@pytest.mark.parametrize('context,role',[('ceremony.wedding','unspecified'),('professional.office_day','unspecified'),('academic.presentation','attendee'),('professional.job_interview','candidate')])
def test_unanswered_occasion_takes_priority_over_coordinated_appearance(context,role):
    args=setup(fixture('formal_shirt_sporty_shorts'),'occasion_appearance',event(context,role));before=deepcopy(args)
    result=feedback.evaluate(*args)
    assert args==before and result==feedback.evaluate(*args)
    assert result['overall'].startswith('I cannot yet tell whether')
    assert 'keep this combination' not in result['improvement'].lower()
    assert 'no major' not in result['improvement'].lower()
    assert 'shirt' in result['improvement'] or 'shorts' in result['improvement']
    assert any(c.get('kind')=='occasion_suitability' for c in result['clarifications'])
    assert result['scores'] is None
    for c in result['clarifications']:
        for key in c.get('evidence_refs',[]):assert args[2][key]['state']=='confirmed'


def test_unknown_styles_ask_for_the_specific_garment_without_promoting_alternatives():
    args=setup(fixture('smart_casual'),'occasion_appearance',event())
    g=args[1][0];g['style']=dict(state='unknown',values=[]);args[2]['item1.style'].update(state='unknown',value=[])
    args[1][1]['colours']=dict(state='uncertain',values=['blue','grey']);args[2]['item2.colours'].update(state='uncertain',value=['blue','grey'])
    before=deepcopy(args);result=feedback.evaluate(*args)
    c=next(c for c in result['clarifications'] if c.get('kind')=='occasion_suitability')
    assert 'style of your '+g['category'].replace('_',' ') in c['text'] and 'Unknown' in c['text']
    assert 'item1.style' not in c['evidence_refs'] and args==before
    assert 'grip' not in result['improvement'] and 'safety' not in result['improvement']


def test_stated_dress_guidance_is_not_called_unknown_or_reasked():
    args=setup(fixture('smart_casual'),'occasion_appearance',event());args[3]['occasion_review']=dict(dress_code='smart_casual')
    result=feedback.evaluate(*args)
    row=next(d for d in result['dimensions'] if d['dimension']=='occasion')
    assert not row['unresolved_inputs']['occasion_expectations_unverified']
    assert 'stated smart-casual' in result['improvement']
    assert not result['clarifications']


def test_athletic_uncertainty_does_not_inherit_wedding_formality_questions():
    args=setup(fixture('jersey_sports_shorts'),'occasion_appearance',dict(event('review.athletic_activity','participant'),activity_class='athletic_activity'))
    args[1][0]['style']=dict(state='unknown',values=[]);args[2]['item1.style'].update(state='unknown',value=[])
    value=feedback.evaluate(*args)
    text=' '.join(c['text'] for c in value['clarifications'])
    assert 'sporty appearance' in text and 'Unknown' in text
    assert 'smart-casual or formal' not in text and 'wedding' not in text


def test_pure_coordination_and_positive_sporty_assessments_are_unchanged():
    for args in (setup(fixture('neutral_colours'),'colour_coordination'),setup(fixture('jersey_sports_shorts'),'occasion_appearance',dict(event('review.athletic_activity','participant'),activity_class='athletic_activity'))):
        old=feedback.parent.evaluate(*args);new=feedback.evaluate(*args)
        for key in ('overall','improvement','dimensions','advice','clarifications','scores'):assert new[key]==old[key]


def test_missing_language_resources_are_not_described_as_user_ambiguity():
    args=setup(fixture('smart_casual'),'occasion_appearance')
    source=args[0]['request']['intents'][0]['source'];args[0]['request']['unresolved']=[dict(source=source,kind='model_unavailable',reason='Language evidence unavailable')]
    result=feedback.evaluate(*args)
    assert 'unavailable on this backend' in result['overall']
    assert 'available memory' in result['improvement'] and not result['advice']
    assert not result['clarifications']


@pytest.mark.parametrize('truth',[False,None])
def test_mandatory_conflict_or_missing_evidence_stays_ahead_of_occasion_advice(monkeypatch,truth):
    args=setup(fixture('formal_shirt_sporty_shorts'),'occasion_appearance',event())
    baseline=feedback.parent.evaluate(*args)
    baseline.update(overall='Mandatory condition remains authoritative',improvement='Check the stated condition first')
    args[0]['requirements']=[dict(optional=False,truth=truth)]
    monkeypatch.setattr(feedback.parent,'evaluate',lambda *a:deepcopy(baseline))
    value=feedback.evaluate(*args)
    assert value['overall']==baseline['overall'] and value['improvement']==baseline['improvement']
    assert value['clarifications']==baseline['clarifications']


def test_authenticated_route_returns_occasion_specific_clarification_and_preserves_binding(temporary,monkeypatch):
    client,store,photo,_=temporary;raw,doc=question();request=interpret(raw,doc)
    row=dict(sources=request['sources'],request=request,garments=deepcopy(fixture('formal_shirt_sporty_shorts')['garments']),layers=[])
    data=body(row);data['review_request_version']=reader.VERSION
    monkeypatch.setenv(dispatch.OVERRIDE,reader.VERSION)
    monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(request))
    response=client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=data)
    assert response.status_code==200,response.text
    result=response.json()['occasion_feedback']
    assert result['version']==feedback.VERSION and result['review_assessment']['request']==request
    result=result['review_assessment']['appearance_evaluation']
    assert 'wedding' in result['overall'] and result['clarifications']
    assert client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=data).status_code==200
