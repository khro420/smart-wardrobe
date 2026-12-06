"""Source-bound compiler controls, without spaCy/MiniLM execution."""
import pytest
from app.application.nlp.own_appearance_request import own_style
from app.application.outfit_review import review_request_v14 as old, review_request_v15 as new

STYLES=('smart casual','casual','sporty','formal','classic','vintage','streetwear','minimal')


@pytest.mark.parametrize('style',STYLES)
@pytest.mark.parametrize('frame',[
    'I want to wear {}.', 'I want to dress {}.', 'I want to look {}.',
    'Recommend something {}.', 'Suggest something {}.', 'I feel like wearing {} clothes.'])
def test_positive_own_appearance_frames_retain_exact_attribute_source(frame,style):
    text=frame.format(style);value=own_style(text)
    assert value['value']==style
    assert text[value['start']:value['end']]==style


@pytest.mark.parametrize('text',[
    'I do not want to wear casual.', 'My friend wants to look sporty.',
    'I want to wear casual or formal.', 'I want to wear not casual.',
    'I want to wear waterproof.', 'I want to wear casual if it rains.',
    'I want to wear casual and I must wear black trousers.',
    'I want to look casual but not sporty.', 'I want to look attractive.'])
def test_whole_frame_never_discards_additional_conditions(text):
    assert own_style(text) is None


@pytest.mark.parametrize('style',STYLES)
@pytest.mark.parametrize('frame',[
    'Do I look {}?', 'Does my outfit look {}?', 'Does this outfit give a {} appearance?',
    'I want to look {}.', 'Am I dressed {}?'])
def test_reviewer_whole_appearance_objectives_across_supported_styles(frame,style):
    assert new.objective(frame.format(style))==('appearance',style.replace(' ','_'))


def test_frozen_old_objective_reader_is_unchanged():
    assert old.objective('Do I look sporty?') is None
    assert new.objective('Am I dressed casually?')==('appearance','casual')
    assert new.objective('Am I dressed formally?')==('appearance','formal')
    for text in ('Do I not look sporty?', 'Does her outfit look sporty?', 'Do I look unknown?'):
        assert new.objective(text) is None
