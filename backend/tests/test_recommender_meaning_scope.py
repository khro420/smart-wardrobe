"""Scope/modality and measurement controls authored before the next batch."""
from copy import deepcopy
import pytest
from tests.test_recommender_meaning import synthetic,isolated,read
from tests.test_fashion_compatibility_v2 import scope
from app.development.recommender_language import meaning,meaning_dialogue,evaluation


def test_grouped_oracle_distinguishes_negated_conjunction_from_negated_atoms():
    atom=lambda field,values,negative=False:dict(attribute=field,operator='in',values=values,negative=negative)
    compound=[dict(role='upper',quantifier='exists',negative=True,predicates=[atom('primary_colour',['white']),atom('pattern',['plain'])])]
    separate=[dict(role='upper',quantifier='exists',negative=False,predicates=[atom('primary_colour',['white'],True),atom('pattern',['plain'],True)])]
    assert evaluation.group_signature(compound,wishes=True)!=evaluation.group_signature(separate,wishes=True)


def test_scalar_intersection_and_style_conjunction_are_logically_compared():
    p=lambda field,values,op='in':dict(attribute=field,operator=op,values=values)
    g=lambda *ps:dict(role='upper',quantifier='exists',conditions=list(ps))
    assert evaluation.group_signature([g(p('category',['short_sleeve_top','long_sleeve_top']),p('category',['long_sleeve_top']))])==evaluation.group_signature([g(p('category',['long_sleeve_top']))])
    assert evaluation.group_signature([g(p('style',['casual'],'contains_any'),p('style',['classic'],'contains_any'))])==evaluation.group_signature([g(p('style',['casual','classic'],'contains_all'))])


def test_full_family_category_is_implicit_in_role_but_member_existence_is_not():
    g=lambda ps:dict(role='upper',quantifier='exists',conditions=ps)
    family=dict(attribute='category',operator='in',values=['short_sleeve_top','long_sleeve_top','vest','sling'])
    white=dict(attribute='primary_colour',operator='in',values=['white'])
    assert evaluation.group_signature([g([family,white])])==evaluation.group_signature([g([white])])
    assert evaluation.group_signature([g([family])])!=evaluation.group_signature([])


def test_universal_scope_and_alternative_are_not_conjunctions():
    p=lambda vs:dict(attribute='primary_colour',operator='in',values=vs)
    g=lambda *ps:dict(role='upper',quantifier='exists',conditions=list(ps))
    assert evaluation.group_signature([g(p(['red','blue']))])!=evaluation.group_signature([g(p(['red']),p(['blue']))])
    assert evaluation.group_signature([dict(g(p(['red'])),role='all_selected',quantifier='all_present')])!=evaluation.group_signature([g(p(['red']))])


def test_grouped_negation_may_be_measured_only_with_a_grouped_oracle():
    v=read('H35');wish=v['document']['soft_wishes'][0];wish['negative']=True
    wish['predicates'].append(dict(id='p99',attribute='pattern',operator='in',values=['plain']))
    case=dict(id='control',raw=v['raw'],expected=dict(status='ready',hard_groups=deepcopy(evaluation.conditions(v)),wish_groups=deepcopy(v['document']['soft_wishes'])))
    assert evaluation.evaluate(v,case)['exact']
    case['expected']['wish_groups'][0]['negative']=False
    assert not evaluation.evaluate(v,case)['exact']


@pytest.mark.parametrize('noun,role',[('dress','one_piece'),('dresses','one_piece'),('outerwear','outerwear'),('tops','upper'),('skirts','lower')])
def test_noun_and_plural_capabilities(noun,role):
    from app.application.nlp.compositional_input_v1 import normalize
    raw='choose a blue '+noun;word=normalize(raw)['normalized_text'].split()[-1]
    d=synthetic(['choose','a','blue',word],[0,3,3,0],['ROOT','det','amod','dobj'],['VERB','DET','ADJ','NOUN'],['choose','a','blue',{'dresses':'dress','tops':'top','skirts':'skirt'}.get(noun,noun)])
    v=meaning.interpret(raw,d);assert v['selection_permitted'],v
    assert evaluation.conditions(v)[0]['role']==role


def test_correlated_alternatives_do_not_lose_colour_binding():
    d=synthetic(['choose','red','trousers','or','a','blue','skirt'],[0,2,0,2,6,6,2],['ROOT','amod','dobj','cc','det','amod','conj'],['VERB','ADJ','NOUN','CCONJ','DET','ADJ','NOUN'],['choose','red','trouser','or','a','blue','skirt'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and any(i['code']=='correlated_garment_alternatives_not_representable' for i in v['issues'])


def test_preference_axis_replacement_does_not_become_a_mandatory_condition():
    s=meaning_dialogue.Conversation()
    d=synthetic(['i','prefer','a','red','skirt'],[1,1,4,4,1],['nsubj','ROOT','det','amod','dobj'],['PRON','VERB','DET','ADJ','NOUN'])
    p=s.open(d.text,d,evidence=None,owner='owner',wearer='wearer',catalog=scope())
    edit=synthetic(['make','the','skirt','blue','instead'],[0,2,0,0,0],['ROOT','det','dobj','acomp','advmod'],['VERB','DET','NOUN','ADJ','ADV'])
    v=s.submit(p['id'],edit.text,edit,evidence=None,owner='owner',wearer='wearer',revision=p['revision'],catalog=scope())
    assert v['understanding']['selection_permitted'],v
    assert not evaluation.conditions(v['understanding'])
    assert v['operation']=='replace_optional'
    assert v['understanding']['document']['soft_wishes'][0]['predicates'][-1]['values']==['blue']
    assert s.view(p['id'])==p


def test_other_persons_audience_position_does_not_give_the_wearer_that_role():
    d=synthetic(['his','seat','is','in','the','audience','at','the','university','presentation'],[1,2,2,2,5,3,5,9,9,6],['poss','nsubj','ROOT','prep','det','pobj','prep','det','compound','pobj'],['PRON','NOUN','AUX','ADP','DET','NOUN','ADP','DET','NOUN','NOUN'],['his','seat','be','in','the','audience','at','the','university','presentation'])
    v=meaning.interpret(d.text,d)
    assert v['known']['context']['role']=='unspecified' and not v['selection_permitted']


@pytest.mark.parametrize('verb',['recommend','suggest','choose'])
def test_negated_selection_command_prohibits_the_attributed_garment(verb):
    d=synthetic(['do','not',verb,'a','floral','top'],[2,2,2,5,5,2],['aux','neg','ROOT','det','amod','dobj'],['AUX','PART','VERB','DET','ADJ','NOUN'])
    from app.development.recommender_language import meaning
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted']
    assert all(g['quantifier']=='none' for g in evaluation.conditions(v))
    assert any(p['attribute']=='pattern' for p in evaluation.conditions(v)[0]['conditions'])


def test_applying_a_product_is_not_an_interview_candidate_role():
    from app.development.recommender_language import meaning
    d=synthetic(['i','am','applying','makeup'],[2,2,2,2],['nsubj','aux','ROOT','dobj'],['PRON','AUX','VERB','NOUN'],['i','be','apply','makeup'])
    v=meaning.interpret(d.text,d,parent_context='professional.job_interview')
    assert not v['selection_permitted'] and v['event']['role']=='unspecified'


def test_genuine_pretrained_evidence_still_resolves_indirect_activity():
    import json
    from pathlib import Path
    from spacy.tokens import Doc
    from spacy.lang.en import English
    from app.development.recommender_language import meaning
    row=json.loads((Path(__file__).parent/'fixtures/recommender_meaning_semantic_fallback_retained.json').read_text())
    ts=row['tokens'];d=Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts])
    v=meaning.interpret(row['raw'],d,evidence=row['evidence'])
    assert v['selection_permitted'] and v['event']['context']=='social.house_gathering'
    assert any(m['authority']=='pretrained_semantic_observation' for m in v['event']['mentions'])


@pytest.mark.parametrize('item',['jacket','boots'])
def test_unmapped_member_cannot_disappear_behind_a_recognized_occasion(item):
    from app.development.recommender_language import meaning
    d=synthetic(['i','need',item,'for','the','office'],[1,1,1,1,5,3],['nsubj','ROOT','dobj','prep','det','pobj'],['PRON','VERB','NOUN','ADP','DET','NOUN'],['i','need',item.rstrip('s'), 'for','the','office'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and v['known']['context']['situation']=='professional.office_day'
    assert any(i['code']=='category_outside_registered_taxonomy' for i in v['issues'])


def code_doc(value='casual'):
    return synthetic(['i','am','a','guest','at','a','wedding','.','the','dress','code','is',value,'.'],[1,1,3,1,3,6,4,1,10,10,11,11,11,11],['nsubj','ROOT','det','attr','prep','det','pobj','punct','det','compound','nsubj','ROOT','acomp','punct'],['PRON','AUX','DET','NOUN','ADP','DET','NOUN','PUNCT','DET','NOUN','NOUN','AUX','ADJ','PUNCT'],['i','be','a','guest','at','a','wedding','.','the','dress','code','be',value,'.'])


def test_existing_named_dress_code_slot_is_not_a_global_style_guess():
    from app.development.recommender_language import meaning
    d=code_doc();v=meaning.interpret(d.text,d)
    assert v['selection_permitted'],v
    assert v['document']['request']['context']['dress_code']['values']==('casual',)
    assert not evaluation.conditions(v)
    assert v['event']['reported_dress_code']['source']=='user_statement'
    case=dict(raw=d.text,expected=dict(status='ready',context='ceremony.wedding',role='guest',dress_code='casual',hard_groups=[],wish_groups=[]))
    assert evaluation.evaluate(v,case)['exact']
    assert evaluation.evaluate(__import__('json').loads(__import__('json').dumps(v)),case)['exact']


def test_unknown_reported_code_is_visible_and_cannot_be_dropped():
    from app.development.recommender_language import meaning
    d=code_doc('unannounced');v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert any(i['code']=='dress_code_not_established' for i in v['issues'])


def test_understood_formal_code_with_unavailable_policy_cannot_execute():
    d=code_doc('formal');v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and v['document'] is None
    assert v['known']['reported_dress_code']['value']=='formal'
    assert any(i['code']=='reported_code_policy_unavailable' for i in v['issues'])
    case=dict(raw=d.text,expected=dict(status='pending',kind='implementation_limit',context='ceremony.wedding',role='guest',dress_code='formal',hard_groups=[],wish_groups=[]))
    assert evaluation.evaluate(v,case)['exact']


def test_same_occasion_restatement_preserves_its_reported_code():
    s=meaning_dialogue.Conversation();d=code_doc()
    p=s.open(d.text,d,evidence=None,owner='owner',wearer='wearer',catalog=scope())
    edit=synthetic(['another','outfit','for','the','wedding'],[1,1,1,4,2],['det','ROOT','prep','det','pobj'],['DET','NOUN','ADP','DET','NOUN'])
    v=s.submit(p['id'],edit.text,edit,evidence=None,owner='owner',wearer='wearer',revision=p['revision'],catalog=scope())
    assert v['understanding']['selection_permitted'],v
    assert v['understanding']['document']['request']['context']['dress_code']['values']==('casual',)
    assert s.view(p['id'])==p
