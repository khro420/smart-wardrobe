"""Authored CPU controls over typed evidence; these are not human/model judgments."""
from copy import deepcopy
import pytest
from app.application.outfit_review import review_feedback_v17 as old,review_feedback_v171 as current
from app.application.nlp.specialist_clarification import specialist_interview,refusal
from app.domain.value_objects.attribute_conditions import AttributeRequestError
from tests.test_consolidated_objectives import result_for


def refine(objectives,**kwargs):return current.refine(old.refine(result_for(objectives,**kwargs)))


@pytest.mark.parametrize('missing,phrase',[(('smart_casual',None),'style of your'),((None,'smart_casual'),'style of your'),((None,None),'style of your')])
def test_unknown_style_asks_only_for_affected_attributes(missing,phrase):
    result=refine([('appearance','smart_casual')],styles=missing)
    text=result['presentation']['improvement'];assert phrase in text
    assert 'colours' not in text and 'Unknown' in text
    rows=result['review_assessment']['appearance_evaluation']['missing_information']
    assert len(rows)==sum(v is None for v in missing)
    assert {r['attribute']for r in rows}=={'style'}
    assert result['review_assessment']['objective_outcomes'][0]['state']=='unresolved'


def test_unknown_colour_is_not_turned_into_a_style_question():
    result=refine([('palette_goal','intentional_contrast')],colours=('black',None))
    assert 'colours of your' in result['presentation']['improvement']
    assert 'style' not in result['presentation']['improvement']


def test_combined_unknown_objectives_retain_distinct_missing_fields():
    result=refine([('palette_goal','intentional_contrast'),('appearance','smart_casual')],colours=('black',None),styles=(None,'smart_casual'))
    rows=result['review_assessment']['appearance_evaluation']['missing_information']
    assert {r['attribute']for r in rows}=={'style','colours'}
    assert len(rows)==2


@pytest.mark.parametrize('colour',['black','white','grey'])
def test_neutral_colour_agreement_uses_distinct_confirmed_names(colour):
    result=old.refine(result_for([('appearance','casual')],colours=(colour,colour)))
    result['review_assessment']['appearance_evaluation']['dimensions'].append(dict(dimension='colour',relation='neutral_base',text='Old grammar',state='positive'))
    actual=current.refine(result)['presentation']['explanation']
    assert colour.title()+' forms a simple neutral base.' in actual


def test_multiple_neutrals_use_plural_and_do_not_mutate_old_result():
    result=old.refine(result_for([('appearance','casual')],colours=('black','white')))
    result['review_assessment']['appearance_evaluation']['dimensions'].append(dict(dimension='colour',relation='neutral_base',text='Old grammar',state='positive'))
    before=deepcopy(result);actual=current.refine(result)
    assert 'Black and white form a simple neutral base.' in actual['presentation']['explanation']
    assert result==before


def test_partial_style_change_identifies_mismatch_and_keeps_matching_piece():
    result=refine([('appearance','smart_casual')],styles=('smart_casual','sporty'))
    a=result['review_assessment']['appearance_evaluation']['advice'];inventory=result['assessment']['inventory']
    assert len(a)==1 and a[0]['garment_ids']==[inventory[1]['id']]
    text=result['presentation']['improvement']
    assert 'sporty black' in text and 'smart casual black' in text
    assert 'Keep your required details' not in text
    assert all(not row['owned_alternative'] and not row['guarantee']for row in a)


def test_contrast_suggests_one_piece_without_losing_other_outcome():
    occasion=dict(dimension='occasion',state='positive',text='Shopping appearance matches.',source={})
    result=refine([('style_goal','intentional_contrast')],occasion=occasion)
    assert len(result['review_assessment']['appearance_evaluation']['advice'])==1
    assert 'Other assessed goals match' in result['presentation']['summary']


def test_mandatory_failure_remains_authoritative():
    value=old.refine(result_for([('appearance','casual')]))
    value['review_assessment']['requirements']=[dict(optional=False,truth=False,identity_sha256='failed',predicates=[])]
    result=current.refine(value)
    assert result['review_assessment']['requirements']==value['review_assessment']['requirements']
    assert result['review_assessment']['appearance_evaluation']['advice']==[]


def test_general_interview_marker_changes_label_only_for_ordinary_case():
    occasion=dict(dimension='occasion',state='positive',text='For this job interview.',source={})
    base=old.refine(result_for([],occasion=occasion));before=deepcopy(base)
    explicit=current.refine(base)
    assert 'job interview' in explicit['presentation']['explanation']
    base['review_assessment']['request']['occasions']=[dict(interpretation=dict(shared_proposal=dict(analysis=dict(context_details=[dict(kind='provisional_interview_convention')]))))]
    ordinary=current.refine(base)
    assert 'job interview' not in ordinary['presentation']['explanation']
    assert 'actual dress code has not been verified' in ordinary['presentation']['uncertainties'][-1]
    assert [(r['objective'],r['state'])for r in ordinary['review_assessment']['objective_outcomes']]==[(r['objective'],r['state'])for r in before['review_assessment']['objective_outcomes']]


@pytest.mark.parametrize('kind',['visa','immigration','police','research','media','broadcast','medical'])
def test_specialist_clarification_uses_existing_inventory(kind):
    data=specialist_interview('I am attending a '+kind+' interview.')
    assert kind+' interview' in data['question'] and data['policy_available']is False
    error=AttributeRequestError('UnsupportedRequest','semantic_context_clarification')
    assert refusal(error,'a '+kind+' interview')['clarification']==data


@pytest.mark.parametrize('wording',['a job interview','an interview','a visa or police interview','"a visa interview"','if I attend a visa interview'])
def test_specialist_display_does_not_guess_unsupported_scope(wording):assert specialist_interview(wording)is None


def test_specialist_question_does_not_swallow_other_requirement_failures():
    e=AttributeRequestError('UnsupportedRequest','semantic_unsupported_requirement')
    assert 'clarification'not in refusal(e,'visa interview and cotton')


def test_unnamed_multicoloured_evidence_asks_for_named_colours():
    result=refine([('palette_goal','intentional_contrast')],colours=('black','multicoloured'))
    assert 'colours of your' in result['presentation']['improvement']
    assert 'style' not in result['presentation']['improvement']


def test_unknown_category_and_mandatory_colour_do_not_transfer_other_garment_facts():
    base=old.refine(result_for([('appearance','smart_casual')],styles=('smart_casual','smart_casual')))
    g=base['assessment']['inventory'][1];g['category']='unknown';g['colours']={'state':'unknown','values':[]}
    refs=base['review_assessment']['evidence_references'];refs['item2.category'].update(state='unknown',value=['unknown']);refs['item2.colours'].update(state='unknown',value=[])
    row=dict(optional=False,truth=None,identity_sha256='unknown-lower',applicable_items=['item2'],scope_uncertain=False,predicates=[dict(attribute='category',values=['trousers']),dict(attribute='palette_colour',values=['black'])])
    base['review_assessment']['requirements']=[row];result=current.refine(base)
    missing=result['review_assessment']['appearance_evaluation']['missing_information']
    assert {(r['garment_id'],r['attribute'])for r in missing}=={(g['id'],'category'),(g['id'],'colours')}
    assert result['review_assessment']['requirements']==[row]


def test_general_interview_unknown_paragraph_also_uses_ordinary_label():
    event=dict(dimension='occasion',state='context_dependent',text='The job interview is understood, but the lower style is unknown.',source={},unresolved_inputs={'garment_style_ids':['g2']})
    base=old.refine(result_for([],styles=('smart_casual',None),occasion=event))
    base['review_assessment']['request']['occasions']=[dict(interpretation=dict(shared_proposal=dict(analysis=dict(context_details=[dict(kind='provisional_interview_convention')]))))]
    result=current.refine(base)
    assert 'job interview'not in result['presentation']['explanation']
    assert result['review_assessment']['objective_outcomes'][0]['state']=='unresolved'
