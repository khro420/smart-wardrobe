"""Synthetic confirmed inventories: typed decisions, never human fashion ratings."""
from copy import deepcopy
import pytest
from spacy.lang.en import English
from spacy.tokens import Doc
from app.application.outfit_review import review_request_v15 as language, review_feedback_v17 as feedback
from tests.test_reviewer_comprehensive_feedback import fixture,setup


def result_for(objectives, styles=('casual','casual'), colours=('black','black'), occasion=None):
    case=deepcopy(fixture('smart_casual'))
    for g,style,colour in zip(case['garments'],styles,colours):
        g['style']=dict(state='observed' if style else 'unknown',values=[style] if style else [])
        g['colours']=dict(state='observed' if colour else 'unknown',values=[colour] if colour else [])
    a,inventory,refs,data=setup(case)
    a['request']['review_objectives']=[dict(axis=axis,value=target,status='understood',source={}) for axis,target in objectives]
    a['evidence_references']=refs
    a['appearance_evaluation']=dict(dimensions=[occasion] if occasion else [],advice=[],restriction_bindings=[],limitations=[],clarifications=[])
    return dict(assessment=dict(inventory=inventory),review_assessment=a,presentation=dict(summary='Initial factual review.',improvement='Initial advice.',explanation=''))


@pytest.mark.parametrize('styles,state',[
    (('smart_casual','smart_casual'),'alignment'),(('smart_casual','sporty'),'tension'),
    (('smart_casual',None),'unresolved'),(('sporty','sporty'),'tension')])
def test_appearance_four_way_truth_table(styles,state):
    result=feedback.refine(result_for([('appearance','smart_casual')],styles=styles))
    assert result['review_assessment']['objective_outcomes'][0]['state']==state
    if state=='unresolved':
        assert 'unresolved' in result['presentation']['summary']
        assert 'No clothing change' not in result['presentation']['improvement']


@pytest.mark.parametrize('axis',[ 'style_goal','palette_goal'])
def test_same_confirmed_values_do_not_achieve_contrast_despite_successful_occasion(axis):
    occasion=dict(dimension='occasion',state='positive',text='Confirmed casual styles support the shopping convention.',source={})
    result=feedback.refine(result_for([(axis,'intentional_contrast')],occasion=occasion))
    rows=result['review_assessment']['objective_outcomes']
    assert [(r['objective'],r['state']) for r in rows]==[(axis,'tension'),('occasion','alignment')]
    assert 'not achieved' in result['presentation']['summary'] and 'Other assessed goals match' in result['presentation']['summary']
    assert result['review_assessment']['appearance_evaluation']['advice']
    assert all(a['owned_alternative'] is False and a['guarantee'] is False for a in result['review_assessment']['appearance_evaluation']['advice'])


def test_unavailable_colour_is_not_reassurance_or_forced_advice():
    result=feedback.refine(result_for([('palette_goal','intentional_contrast')],colours=('black',None)))
    assert 'unresolved' in result['presentation']['summary']
    assert result['review_assessment']['appearance_evaluation']['advice']==[]


def test_requirement_failure_has_priority_over_appearance_match():
    value=result_for([('appearance','casual')])
    value['review_assessment']['requirements']=[dict(optional=False,truth=False,identity_sha256='failed',predicates=[])]
    result=feedback.refine(value)
    assert result['presentation']['summary']=='A mandatory clothing requirement is not met.'
    assert result['review_assessment']['appearance_evaluation']['advice']==[]


def test_mandatory_black_trousers_are_preserved_in_style_option():
    value=result_for([('appearance','smart_casual')])
    lower=value['assessment']['inventory'][1];lower['category']='trousers'
    value['review_assessment']['evidence_references']['item2.category']['value']=['trousers']
    value['review_assessment']['requirements']=[dict(optional=False,truth=True,identity_sha256='keep-black-trousers',
        applicable_items=['item2'],predicates=[dict(attribute='primary_colour',values=['black']),dict(attribute='category',values=['trousers'])])]
    result=feedback.refine(value);advice=result['review_assessment']['appearance_evaluation']['advice']
    assert any(a['garment_label']=='black trousers' and a['target']=='smart_casual' for a in advice)
    assert all(a['preserved_requirements']==['keep-black-trousers'] for a in advice)


def test_conflicting_or_unresolved_goals_do_not_issue_clothing_changes():
    value=result_for([('appearance','casual'),('appearance','formal')])
    value['review_assessment']['request']['unresolved']=[dict(reason='Which appearance should apply?')]
    result=feedback.refine(value)
    assert 'clarification' in result['presentation']['summary']
    assert result['review_assessment']['appearance_evaluation']['advice']==[]


@pytest.mark.parametrize('phrase,axis,value',[
    ('do my garments have contrasting styles?','style_goal','intentional_contrast'),
    ('i want my garments to have contrasting styles.','style_goal','intentional_contrast'),
    ('do my clothes have contrasting colours?','palette_goal','intentional_contrast'),
    ('do the colours match?','palette_goal','coordination')])
def test_whole_clause_relationship_ownership(phrase,axis,value):
    assert language.objective(phrase)==(axis,value)


def test_independent_objective_boundary_without_comma_preserves_both_clauses():
    words=['do','i','look','smart','casual','and','do','my','clothes','have','contrasting','colours','?']
    doc=Doc(English().vocab,words=words,spaces=[True]*11+[False,False],heads=[2,2,2,4,2,9,9,8,9,2,11,9,2],
        deps=['aux','nsubj','ROOT','amod','acomp','cc','aux','poss','nsubj','conj','amod','dobj','punct'],
        pos=['AUX','PRON','VERB','ADJ','ADJ','CCONJ','AUX','PRON','NOUN','VERB','ADJ','NOUN','PUNCT'])
    spans=list(language.ObjectiveDocument(doc).sents)
    assert len(spans)==2
    assert [language.objective(s.text) for s in spans]==[('appearance','smart_casual'),('palette_goal','intentional_contrast')]


@pytest.mark.parametrize('joiner',[', and ',' and ','; '])
def test_delimiters_never_emit_empty_or_duplicate_source_units(joiner):
    text='do i look smart casual'+joiner+'do my clothes have contrasting colours?'
    doc=English().make_doc(text)
    for n,token in enumerate(doc):token.is_sent_start=n==0
    spans=list(language.ObjectiveDocument(doc).sents)
    assert len(spans)==2 and all(len(s) for s in spans)
    assert [language.objective(s.text) for s in spans]==[('appearance','smart_casual'),('palette_goal','intentional_contrast')]
