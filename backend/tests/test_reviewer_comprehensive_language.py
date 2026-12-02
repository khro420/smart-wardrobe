"""Exposed diagnostic dependency replay: software regressions, not NLP accuracy."""
import json
from pathlib import Path
from copy import deepcopy
import pytest
from app.application.outfit_review import review_request_v12 as reader,review_request
from tests.test_outfit_review_request_understanding import Token
from tests.test_outfit_review_request_feedback import no_execution

CASES={r['id']:r for r in json.loads((Path(__file__).parent/'fixtures/reviewer_comprehensive_development.json').read_text())['cases']}
pytestmark=pytest.mark.usefixtures('no_execution')

class Doc(list):pass
class Sentence(list):pass

def syntax(row):
    nodes=[Token(t['text'],i,t['start'],t['pos'],t['lemma'],t['dep']) for i,t in enumerate(row['tokens'])]
    for token,source in zip(nodes,row['tokens']):token.nodes=nodes;token.head=nodes[source['head']];token.tag_=source['tag']
    doc=Doc(nodes);doc.sents=[]
    for span in row['sentences']:
        sentence=Sentence(nodes[span['start']:span['end']]);sentence.root=nodes[span['root']];doc.sents.append(sentence)
    return doc


def interpret(case,reader_module=reader):
    row=CASES[case];trace=row['trace']
    def parse(raw):
        exact=next((r for r in trace if r['kind']=='syntax' and r['source']==raw),None)
        if exact:return syntax(exact)
        # Deterministic dependency slice is explicitly a test control. New
        # language-model outputs are never fabricated or evaluated as accuracy.
        for entry in trace:
            if entry['kind']!='syntax' or raw not in entry['source']:continue
            start=entry['source'].index(raw);end=start+len(raw)
            pairs=[(i,t) for i,t in enumerate(entry['tokens']) if start<=t['start'] and t['start']+len(t['text'])<=end]
            indices={i:n for n,(i,t) in enumerate(pairs)}
            values=[{**t,'start':t['start']-start,'head':indices.get(t['head'],indices[i]),'dep':t['dep'] if t['head'] in indices else 'ROOT'} for i,t in pairs]
            roots=[i for i,t in enumerate(values) if t['dep']=='ROOT']
            if len(roots)==1:return syntax(dict(tokens=values,sentences=[dict(start=0,end=len(values),root=roots[0])]))
        raise ValueError('Unavailable retained syntax')
    def lookup(raw,kinds,key):
        item=next((r for r in trace if r['source']==raw and r['kind'] in kinds),None)
        if not item or key not in item:raise ValueError('Retained refusal or unavailable source')
        return deepcopy(item[key])
    return reader_module.interpret(**row['sources'],parser=parse,
        compiler=lambda raw:lookup(raw,{'compiled_clause','compiled_clause_refusal'},'document'),
        occasion_reader=lambda raw:lookup(raw,{'activity','activity_refusal'},'value'),
        proposal_reader=lambda raw:lookup(raw,{'context_proposal'},'value'))


@pytest.mark.parametrize('case',list(CASES))
def test_every_replayed_source_span_and_identity_validates(case):
    result=interpret(case)
    assert reader.validate(result,result['sources'])==result
    for row in result.get('appearance_targets',[]):
        s=row['source'];assert result['sources'][s['field']][s['start']:s['end']]==s['text']


@pytest.mark.parametrize('case,expected',[
    ('B001',{'general_appearance'}),('B005',{'general_appearance'}),('B006',{'general_appearance'}),
    ('B020',{'colour_coordination'}),('B026',{'style_relationship'}),('B033',{'pattern_relationship'}),
    ('B073',{'colour_coordination','style_transformation','improvement'}),('B095',{'layering_relationship'}),
])
def test_independent_review_intents_keep_scope(case,expected):
    value=interpret(case);assert value['fully_interpreted']
    assert {r['kind'] for r in value['intents'] if r['covered']}==expected


def groups(value):
    return [g for r in value['clauses'] for g in (r['document'].get('hard_intent') or {}).get('conditions',{}).get('groups',[])]


@pytest.mark.parametrize('case',['B063','B065','B066'])
def test_optional_strength_is_never_promoted(case):
    value=interpret(case);assert value['fully_interpreted'] and not groups(value)
    assert any(r['document'].get('optional') for r in value['clauses'])


def test_clothing_or_remains_same_member_and_clauses_stay_conjunctive():
    value=interpret('B072');assert value['fully_interpreted']
    rows=groups(value);assert {r['role'] for r in rows}=={'upper','lower'}
    upper=next(r for r in rows if r['role']=='upper')
    assert any(p['values']==['white','grey'] for p in upper['conditions'])
    lower=next(r for r in rows if r['role']=='lower')
    assert any(p['values']==['black'] for p in lower['conditions'])


@pytest.mark.parametrize('case',['B079','B083','B084'])
def test_conflicting_conditions_remain_visible(case):
    value=interpret(case);assert not value['fully_interpreted'] and value['unresolved']
    assert value['clauses']


@pytest.mark.parametrize('case',['B085','B087','B089','B103','B104','B105','B106','B107','B108'])
def test_unsupported_or_hypothetical_request_remains_unresolved(case):
    value=interpret(case);assert not value['fully_interpreted']


def test_required_and_optional_style_directions_are_distinct():
    value=interpret('B081');assert value['fully_interpreted'] and groups(value)
    assert value['appearance_targets'][0]['direction']=='less' and value['appearance_targets'][0]['mandatory'] is False


def test_registered_nominal_role_has_source_and_no_inferred_dress_code():
    value=interpret('B016');assert value['fully_interpreted']
    event=value['occasions'][0]['interpretation']
    assert event['context']=='professional.job_interview' and event['role']=='interviewer' and event['dress_code'] is None


def test_historical_reader_and_candidate_produce_separate_identities():
    from app.application.outfit_review import review_request_candidate as historical
    new=interpret('B006');old=interpret('B006',historical)
    assert old['version']=='outfit-review-request-1.1.0'
    assert new['version']=='outfit-review-request-1.2.0'
    assert old['identity_sha256']!=new['identity_sha256']


def test_unrepresented_exception_cannot_be_silently_dropped():
    from tests.test_outfit_review_request_understanding import parsed
    text='Every garment must be black except shoes.'
    rows=[('DET','every','det',1),('NOUN','garment','nsubj',3),('AUX','must','aux',3),('AUX','be','ROOT',3),('ADJ','black','acomp',3),('ADP','except','prep',3),('NOUN','shoe','pobj',5),('PUNCT','.','punct',3)]
    doc=parsed(text,rows,3)
    assert reader._attribute_condition(text,doc) is None and reader._appearance(text,doc) is None


@pytest.mark.parametrize('case',['B052','B053','B054','B057','B063','B065','B066','B070','B071','B072','B073','B075','B078','B079','B081','B083','B084'])
@pytest.mark.parametrize('inventory_id',['formal_shirt_trousers','formal_shirt_sporty_shorts','partially_unknown'])
def test_complete_interpretation_to_independent_assessment_handoff(case,inventory_id):
    from tests.test_reviewer_comprehensive_feedback import setup,fixture
    from app.application.outfit_review import review_feedback,review_feedback_v14,request_assessment_candidate
    value=interpret(case);assessment,inventory,refs,data=setup(fixture(inventory_id))
    assessment['request']=value
    catalog=dict(inventory=[dict(alias=f'item{n}',id=g['id'],label=g['category']) for n,g in enumerate(inventory,1)],
        facts={key:ref['value'] for key,ref in refs.items() if ref['state']=='confirmed'},references=refs,confirmation_sha256=review_request.digest(inventory))
    assessment['requirements']=review_feedback._requirement_results(value,catalog,clause_model=request_assessment_candidate.CompiledReviewClause)
    before=deepcopy(value)
    result=review_feedback_v14.evaluate(assessment,inventory,refs,data)
    assert value==before and result['scores'] is None
    assert all(r['typed']!={'intent':'outfit_recommendation'} for r in assessment['requirements'])
    assert all(r['source']['text']==value['sources'][r['source']['field']][r['source']['start']:r['source']['end']] for r in assessment['requirements'])
    if any(not r['optional'] and r['truth'] is False for r in assessment['requirements']):assert 'requirement' in result['overall'] and not any(a.get('verified_alternative') is True for a in result['advice'])
    if case=='B057':assert all(r['truth'] is None for r in assessment['requirements'])  # An unordered palette is not primary-colour proof.


def test_unactivated_candidate_has_no_production_dispatch_or_permission(monkeypatch):
    from app.application.outfit_review import review_dispatch
    from app.api.outfit_review_active_routes import ActiveEvaluate
    from tests.test_outfit_review_request_feedback import body
    from pydantic import ValidationError
    # This archival isolation test explicitly selects its original dispatch.
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CURRENT)
    assert review_dispatch.selected()=='outfit-review-request-1.1.0'
    with pytest.raises(ValueError):review_dispatch.resolve(reader.VERSION)
    value=body();value['review_request_version']=reader.VERSION
    with pytest.raises(ValidationError):ActiveEvaluate.model_validate(value)


def test_exposed_acceptance_relative_target_retains_comparison_not_just_style_label():
    value=interpret('C027')
    assert value['fully_interpreted'] and value['clauses']==[]
    assert value['appearance_targets'][0]['style']=='sporty' and value['appearance_targets'][0]['direction']=='more'
    assert {r['kind'] for r in value['intents']}=={'style_transformation','improvement'}


def test_exposed_acceptance_active_presenter_role_is_not_discarded():
    value=interpret('C009');assert value['fully_interpreted']
    assert value['occasions'][0]['interpretation']['context']=='academic.presentation'
    assert value['occasions'][0]['interpretation']['role']=='presenter'


def test_exposed_acceptance_general_domain_does_not_claim_full_context_understanding():
    value=interpret('C051');assert not value['fully_interpreted']
    assert value['clauses'] and any(r['source']['text']=='shopping' for r in value['unresolved'])


def test_role_refinement_cannot_drop_embedded_conditions():
    row=CASES['C009'];trace=next(r for r in row['trace'] if r['kind']=='syntax' and r['source']==row['sources']['goal'])
    original=dict(context='review.academic_activity',activity_class='academic_activity',role='unspecified',requirements=['Original required group'],formality=None,dress_code=None)
    # Retained full syntax is only a control for the preservation early return.
    assert reader._event(row['sources']['goal'],syntax(trace),lambda _:original,lambda _:pytest.fail('No additional proposal needed'))==original
