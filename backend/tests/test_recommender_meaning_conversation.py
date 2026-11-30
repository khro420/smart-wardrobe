"""Source/state controls using hand-authored dependency trees, never models."""
import pytest
from tests.test_recommender_meaning import synthetic,isolated
from tests.test_fashion_compatibility_v2 import scope
from app.development.recommender_language import meaning_dialogue,evaluation

def opened(doc):
    s=meaning_dialogue.Conversation()
    return s,s.open(doc.text,doc,evidence=None,owner='owner',wearer='wearer',catalog=scope())

def reply(s,p,doc):
    before=s.view(p['id'])
    child=s.submit(p['id'],doc.text,doc,evidence=None,owner='owner',wearer='wearer',revision=p['revision'],catalog=scope())
    assert s.view(p['id'])==before
    return child

def wardrobe_doc():
    return synthetic(['choose','a','white','shirt','and','black','trousers'],[0,3,3,0,3,6,3],['ROOT','det','amod','dobj','cc','amod','conj'],['VERB','DET','ADJ','NOUN','CCONJ','ADJ','NOUN'])

def test_recent_explicit_member_resolves_a_later_pronoun_without_losing_other_role():
    s,p=opened(wardrobe_doc())
    d=synthetic(['the','shirt','must','be','plain'],[1,3,3,3,3],['det','nsubj','aux','ROOT','acomp'],['DET','NOUN','AUX','AUX','ADJ'],['the','shirt','must','be','plain'])
    q=reply(s,p,d)
    d=synthetic(['make','it','blue','instead'],[0,0,0,0],['ROOT','dobj','acomp','advmod'],['VERB','PRON','ADJ','ADV'])
    v=reply(s,q,d)
    assert v['understanding']['selection_permitted'],v
    groups=evaluation.conditions(v['understanding'])
    assert any(g['role']=='lower' and any(c['values']==['black'] for c in g['conditions']) for g in groups)
    assert any(g['role']=='upper' and any(c['values']==['blue'] for c in g['conditions']) and any(c['values']==['plain'] for c in g['conditions']) for g in groups)
    assert v['understanding']['document']['reference_binding']['role']=='upper'

def test_two_named_modifications_revise_only_their_axes():
    s,p=opened(wardrobe_doc())
    d=synthetic(['make','the','shirt','blue','and','the','trousers','navy','instead'],[0,2,0,0,0,6,0,0,0],['ROOT','det','dobj','acomp','cc','det','dobj','acomp','advmod'],['VERB','DET','NOUN','ADJ','CCONJ','DET','NOUN','ADJ','ADV'])
    # Separate predicates reflect unambiguous normal coordination.
    d=synthetic(['make','the','shirt','blue','and','change','the','trousers','to','navy'],[0,2,0,0,0,0,7,5,5,8],['ROOT','det','dobj','acomp','cc','conj','det','dobj','prep','pobj'],['VERB','DET','NOUN','ADJ','CCONJ','VERB','DET','NOUN','ADP','ADJ'])
    v=reply(s,p,d)
    assert v['understanding']['selection_permitted'],v
    groups=evaluation.conditions(v['understanding'])
    assert any(g['role']=='upper' and any(c['values']==['blue'] for c in g['conditions']) for g in groups)
    assert any(g['role']=='lower' and any(c['values']==['navy'] for c in g['conditions']) for g in groups)
    assert len(v['understanding']['document']['revoked_conditions'])==2

def test_explicit_revision_can_resolve_a_preserved_contradictory_draft():
    d=synthetic(['the','trousers','must','be','black','and','the','trousers','must','be','navy'],[1,3,3,3,3,3,7,9,9,3,9],['det','nsubj','aux','ROOT','acomp','cc','det','nsubj','aux','conj','acomp'],['DET','NOUN','AUX','AUX','ADJ','CCONJ','DET','NOUN','AUX','AUX','ADJ'])
    s,p=opened(d)
    assert not p['understanding']['selection_permitted']
    edit=synthetic(['make','the','trousers','black','instead'],[0,2,0,0,0],['ROOT','det','dobj','acomp','advmod'],['VERB','DET','NOUN','ADJ','ADV'])
    v=reply(s,p,edit)
    assert v['understanding']['selection_permitted'],v
    assert any(c['values']==['black'] for g in evaluation.conditions(v['understanding']) for c in g['conditions'])
    assert not any(c['values']==['navy'] for g in evaluation.conditions(v['understanding']) for c in g['conditions'])

def test_generic_member_name_cannot_broaden_a_required_category():
    s,p=opened(wardrobe_doc())
    d=synthetic(['make','the','top','blue','instead'],[0,2,0,0,0],['ROOT','det','dobj','acomp','advmod'],['VERB','DET','NOUN','ADJ','ADV'])
    v=reply(s,p,d)
    assert v['understanding']['selection_permitted']
    assert any(c['attribute']=='category' and set(c['values'])=={'long_sleeve_top','short_sleeve_top'} for g in evaluation.conditions(v['understanding']) for c in g['conditions'])

def test_unfocused_pronoun_with_two_members_stays_ambiguous():
    s,p=opened(wardrobe_doc())
    d=synthetic(['make','it','blue','instead'],[0,0,0,0],['ROOT','dobj','acomp','advmod'],['VERB','PRON','ADJ','ADV'])
    v=reply(s,p,d)
    assert not v['understanding']['selection_permitted']
    assert any(q['kind']=='genuine_ambiguity' for q in v['understanding']['issues'])


def test_optional_revision_cannot_silently_split_a_forbidden_conjunction():
    d=synthetic(['i','would','rather','avoid','a','white','plain','shirt'],[3,3,3,3,7,7,7,3],['nsubj','aux','advmod','ROOT','det','amod','amod','dobj'],['PRON','AUX','ADV','VERB','DET','ADJ','ADJ','NOUN'])
    s,p=opened(d)
    edit=synthetic(['i','would','prefer','a','blue','shirt','instead'],[2,2,2,5,5,2,2],['nsubj','aux','ROOT','det','amod','dobj','advmod'],['PRON','AUX','VERB','DET','ADJ','NOUN','ADV'])
    v=reply(s,p,edit)
    assert not v['understanding']['selection_permitted']
    assert any(q['code']=='compound_negative_wish_revision' for q in v['understanding']['issues'])
    original=p['understanding']['known']['wishes'][0]
    assert original['negative'] and {x['attribute'] for x in original['predicates']}=={'category','primary_colour','pattern'}
