"""Safety-only fixes on exposed outputs; never a fresh acceptance measurement."""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from app.application.outfit_review import review_request_hybrid as reader
from tests.reviewer_hybrid_controls import reconstruct
from tests.test_outfit_review_request_feedback import no_execution
from tests.test_outfit_review_request_understanding import parsed

pytestmark=pytest.mark.usefixtures('no_execution')
ROWS={r['id']:r for r in json.loads((Path(__file__).parent/'fixtures/reviewer_hybrid_post_acceptance.json').read_text())['cases']}


def syntax(row,text):
    return reconstruct(next(r for r in row['trace'] if r['kind']=='syntax' and r['source']==text))


@pytest.mark.parametrize('case',['A025','A031','A063','A075','A077'])
def test_exposed_material_meaning_loss_now_remains_explicitly_unresolved(case):
    row=ROWS[case];value=deepcopy(row['actual']);original=deepcopy(value)
    reader._semantic_postconditions(value,lambda raw:syntax(row,raw))
    assert value['unresolved']
    assert value['clauses']==original['clauses'] and value['appearance_targets']==original['appearance_targets']
    assert value['sources']==original['sources']
    if case=='A075':
        event=value['occasions'][0]
        assert event['interpretation']['context']=='review.social_activity' and event['interpretation_uncertain']
        assert event['unverified_context']['context']=='social.cafe_meetup'


@pytest.mark.parametrize('case',['A073','A074'])
def test_detail_identification_cannot_fall_through_to_historical_coordination(case):
    row=ROWS[case];goal=row['sources']['goal']
    def forbidden(*args):pytest.fail('A detail lookup must not reach any model, compiler or legacy fallback')
    value=reader.interpret(goal,'','',parser=lambda raw:syntax(row,raw),compiler=forbidden,occasion_reader=forbidden,classifier=forbidden)
    assert not value['fully_interpreted'] and not value['intents'] and value['unresolved']


def test_question_about_colour_relationships_is_not_attribute_identification():
    text='Do the colours work together?'
    doc=parsed(text,[('AUX','do','aux',3),('DET','the','det',2),('NOUN','colour','nsubj',3),('VERB','work','ROOT',3),('ADV','together','advmod',3),('PUNCT','?','punct',3)],3)
    assert not reader._narrow_query(doc)


def test_noncontradictory_scopes_or_targets_do_not_trigger_new_refusals():
    value=deepcopy(ROWS['A077']['actual']);value['appearance_targets'][1]['scope']={'kind':'members','selectors':[{'category':'skirt'}]}
    reader._semantic_postconditions(value,lambda raw:syntax(ROWS['A077'],raw))
    assert not value['unresolved']


def test_a_prohibition_of_a_different_pattern_does_not_conflict():
    value=deepcopy(ROWS['A063']['actual'])
    negative=value['clauses'][1]['document']['hard_intent']['conditions']['groups'][0]
    negative['conditions'][0]['values']=['plain']
    reader._semantic_postconditions(value,lambda _:pytest.fail('No syntax needed for literal requirements'))
    assert not value['unresolved']
