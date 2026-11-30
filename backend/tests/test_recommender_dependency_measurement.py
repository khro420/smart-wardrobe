"""Native-state diagnostic attribution, separate from end-to-end grading."""
from app.development.recommender_language import evaluation as e

def case(i,parent=None):
    return dict(id=i,parent=parent,raw='outfit',expected=dict(status='ready',context='social.date',hard_groups=[],wish_groups=[]))

def value(context='social.date'):
    return dict(status='ready',selection_permitted=True,known=dict(context=dict(situation=context,role='unspecified')),issues=[],document=None)

def row(i,parent,v,exact=False,end=False):
    return dict(id=i,parent=parent,value=v,evaluation=dict(exact=exact,end_to_end=end,turn_assessed=True),failure=None)

def test_same_wrong_context_is_not_counted_as_a_new_followup_failure():
    cases=[case('root'),case('reply','root')];rows=[row('root',None,value('social.meal')),row('reply','root',value('social.meal'))]
    e.annotate_dependencies(rows,cases)
    assert rows[1]['dependency_diagnosis']['kind']=='inherited_semantic_mismatch_only'
    assert not rows[1]['dependency_diagnosis']['new_differences']

def test_new_wrong_context_after_correct_parent_is_independent():
    cases=[case('root'),case('reply','root')];rows=[row('root',None,value(),True,True),row('reply','root',value('social.meal'))]
    e.annotate_dependencies(rows,cases)
    assert rows[1]['dependency_diagnosis']['kind']=='new_or_additional_followup_mismatch'

def test_recovery_does_not_rewrite_a_previously_failed_path():
    cases=[case('root'),case('reply','root')];rows=[row('root',None,value('social.meal')),row('reply','root',value(),True,False)]
    e.annotate_dependencies(rows,cases)
    assert rows[1]['dependency_diagnosis']['kind']=='correct_turn_on_previously_failed_path'
    assert not rows[1]['evaluation']['end_to_end']

def test_no_native_parent_is_reported_as_upstream_execution_blocked():
    cases=[case('root'),case('reply','root')];rows=[row('root',None,None),row('reply','root',None)]
    rows[1]['evaluation']['turn_assessed']=False
    e.annotate_dependencies(rows,cases)
    assert rows[1]['dependency_diagnosis']['kind']=='upstream_execution_blocked'
