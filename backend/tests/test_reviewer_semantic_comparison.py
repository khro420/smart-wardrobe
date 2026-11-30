from copy import deepcopy
import pytest
from app.application.outfit_review.review_semantic_comparison import ast_equal,request_ast,canonical


def atom(field,value,*,binding='garment',role='lower',q='exists',category=None):
    return dict(op='atom',attribute=field,value=value,binding=binding,role=role,quantifier=q,category=category)


def actual(predicates,q='exists',optional=False):
    group=dict(role='lower',quantifier=q,conditions=predicates)
    doc=dict(hard_intent=dict(conditions=dict(groups=[group])),optional=None)
    if optional:doc=dict(hard_intent=None,optional=dict(role='lower',quantifier=q,predicates=predicates))
    return request_ast(dict(clauses=[dict(source={},document=doc)]))


def predicate(field,value):return dict(attribute=field,operator='in',values=value if isinstance(value,list) else [value])


def test_enum_spelling_and_symbolic_bindings_are_not_semantic_errors():
    assert ast_equal(actual([predicate('style','smart casual')]),atom('style','smart_casual',binding='different-author-ID'))
    assert ast_equal(actual([predicate('sleeve_length','wrist-length')]),atom('sleeve_length','long'))


def test_same_member_conjunction_cannot_match_independent_existentials():
    expected=dict(op='and',args=[atom('style','formal'),atom('pattern','plain')])
    assert ast_equal(actual([predicate('style','formal'),predicate('pattern','plain')]),expected)
    other=deepcopy(expected);other['args'][1]['binding']='another-garment'
    assert not ast_equal(actual([predicate('style','formal'),predicate('pattern','plain')]),other)


def test_value_or_is_not_value_and():
    expected=dict(op='or',args=[atom('primary_colour','black'),atom('primary_colour','white')])
    assert ast_equal(actual([predicate('primary_colour',['black','white'])]),expected)
    assert not ast_equal(actual([predicate('primary_colour',['black','white'])]),dict(op='and',args=expected['args']))


def test_prohibition_and_optional_scope_cannot_disappear():
    assert ast_equal(actual([predicate('category','shorts')],q='none'),dict(op='not',arg=atom('category','shorts')))
    assert not ast_equal(actual([predicate('category','shorts')],q='none'),atom('category','shorts'))
    assert ast_equal(actual([predicate('style','sporty')],optional=True),dict(op='optional',arg=atom('style','sporty')))
    assert not ast_equal(actual([predicate('style','sporty')],optional=True),atom('style','sporty'))


def test_category_guard_can_equal_an_explicit_same_member_predicate():
    assert ast_equal(actual([predicate('category','trousers'),predicate('primary_colour','black')]),atom('primary_colour','black',category='trousers'))


def test_quantifier_and_primary_colour_qualification_remain_distinct():
    assert not ast_equal(actual([predicate('primary_colour','black')],q='all_present'),atom('primary_colour','black'))
    assert not ast_equal(actual([predicate('primary_colour','black')]),atom('palette_colour','black'))


def test_unlinked_optional_members_have_distinct_ids_and_explicit_links_remain():
    optional=dict(role='lower',quantifier='exists',predicates=[predicate('style','casual')])
    value=request_ast(dict(clauses=[dict(source={},document=dict(hard_intent=None,optional=optional)),dict(source={},document=dict(hard_intent=None,optional=optional))]))
    assert value['args'][0]['arg']['binding']!=value['args'][1]['arg']['binding']
    group=dict(id='g1',role='lower',quantifier='exists',conditions=[predicate('category','trousers')])
    wish={**optional,'binding':dict(kind='mandatory_group',group_id='g1')}
    value=request_ast(dict(clauses=[dict(source={},document=dict(hard_intent=dict(conditions=dict(groups=[group])),optional=wish))]))
    assert value['args'][0]['binding']==value['args'][1]['arg']['binding']


def test_author_category_capitalization_preserves_the_same_exact_role():
    assert ast_equal(actual([predicate('category','shorts')]),atom('category','Shorts',category='Shorts',role=None))
    upper=request_ast(dict(clauses=[dict(source={},document=dict(hard_intent=dict(conditions=dict(groups=[dict(role='upper',quantifier='exists',conditions=[predicate('pattern','plain')])])),optional=None))]))
    assert ast_equal(upper,atom('pattern','plain',category='Top',role=None))
    assert not ast_equal(upper,atom('pattern','plain',category='Shirt',role=None))


def test_independent_existential_category_alternatives_equal_one_member_or():
    expected=dict(op='or',args=[atom('category','Skirt',category='Skirt',role=None,binding=None),atom('category','Trousers',category='Trousers',role=None,binding=None)])
    assert ast_equal(actual([predicate('category',['skirt','trousers'])]),expected)
