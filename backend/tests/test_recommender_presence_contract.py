"""Independent truth-table controls for the existing exists/none contract."""
import pytest
from app.development.recommender_language import meaning,evaluation
from app.development.mixed_wardrobe import semantic_model
from tests.test_recommender_meaning import synthetic

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    def forbidden(*a,**kw):raise AssertionError('No pretrained execution in presence controls')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)

def examples():
    predication=synthetic(['the','trousers','must','not','be','floral'],[1,4,4,4,4,4],['det','nsubj','aux','neg','ROOT','acomp'],['DET','NOUN','AUX','PART','AUX','ADJ'])
    prohibition=synthetic(['no','floral','trousers'],[2,2,2],['det','amod','ROOT'],['DET','ADJ','NOUN'])
    return [meaning.interpret(d.text,d) for d in (predication,prohibition)]

def check(groups,rows):
    # Small independent oracle: direct truth of literal category/pattern
    # propositions in complete or explicitly Unknown toy worlds.
    bounds=[]
    for group in groups:
        members=[]
        for role,category,pattern in rows:
            if role!=group['role']:continue
            values={'category':category,'pattern':pattern};atoms=[]
            for p in group['conditions']:
                assert p['operator']=='in' and p['attribute'] in values
                v=values[p['attribute']];atoms.append(None if v is None else v in p['values'])
            members.append(False if False in atoms else None if None in atoms else True)
        if group['quantifier']=='exists':bounds.append(True if True in members else None if None in members else False)
        elif group['quantifier']=='none':bounds.append(False if True in members else None if None in members else True)
        else:raise AssertionError('Unexpected scope in bounded contract test')
    return False if False in bounds else None if None in bounds else True

@pytest.mark.parametrize('world,predication,prohibition',[
 ([('one_piece','short_sleeve_dress','plain')],False,True),
 ([('lower','skirt','plain')],False,True),
 ([('lower','trousers','plain')],True,True),
 ([('lower','trousers','floral')],False,False),
 ([('lower','trousers',None)],None,None),
])
def test_explicit_member_predication_and_category_prohibition_are_distinct(world,predication,prohibition):
    first,second=examples()
    assert first['selection_permitted'] and second['selection_permitted']
    assert check(evaluation.conditions(first),world) is predication
    assert check(evaluation.conditions(second),world) is prohibition

def test_presence_resolution_does_not_rewrite_previous_frozen_labels():
    from tests.test_recommender_release_retained import BY_ID
    old=BY_ID['V47']['expected']['hard_groups']
    assert not any(g['role']=='lower' and g['quantifier']=='exists' for g in old)
    first,_=examples()
    assert any(g['role']=='lower' and g['quantifier']=='exists' for g in evaluation.conditions(first))
