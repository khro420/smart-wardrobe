"""Evaluation must not promote parser errors or annotation errors to evidence."""
from copy import deepcopy
import pytest
from app.development.recommender_language import evaluation,meaning,soft_selection
from tests.recommender_meaning_replay import BANK,CASES,CORRECTIONS,LEDGER,row,documents
from tests.test_recommender_meaning import synthetic,isolated


@pytest.mark.parametrize('ident',['H31','H54','H55'])
def test_invalid_frozen_canonical_labels_fail_before_evaluation(ident):
    original=next(r for r in BANK['cases'] if r['id']==ident)
    with pytest.raises(ValueError,match='Noncanonical'):evaluation.validate_expected(original)
    assert evaluation.validate_expected(row(ident))


def test_canonical_repairs_are_explicit_and_original_annotations_are_immutable():
    old=deepcopy(BANK['cases']);out,ledger=evaluation.annotation_overlay(old,CORRECTIONS)
    assert old==BANK['cases'] and ledger==LEDGER and len(ledger)==3
    assert out!=old and all(c['basis'] for c in ledger)
    with pytest.raises(ValueError):evaluation.annotation_overlay(out,CORRECTIONS)


def test_empty_typed_metadata_does_not_claim_a_requirement():
    assert evaluation.claim({'state':'Unspecified','values':[]})==[]
    assert evaluation.claim({'state':'Ambiguous','values':['formal','casual']})==[]
    assert evaluation.claim({'state':'Known','values':['formal']})==['formal']
    for slot in ({'state':'Known','values':[]},{'state':'Unspecified','values':['formal']},{'state':'invented','values':[]},{'state':'Known','values':'formal'}):
        with pytest.raises(ValueError):evaluation.claim(slot)


def read(ident):
    r=row(ident);return meaning.interpret(r['raw'],documents()[ident],evidence=r['evidence'])


def test_valid_genuine_role_question_is_not_a_failure_or_ready_interpretation():
    value=read('H21');grade=evaluation.evaluate(value,row('H21'))
    assert grade['exact'] and grade['classification']=='genuine_ambiguity'
    assert not value['selection_permitted']
    bad=deepcopy(value);bad['issues'][0]['kind']='implementation_limit'
    assert 'clarification_or_failure_kind' in evaluation.evaluate(bad,row('H21'))['errors']


def test_unsupported_clear_request_is_not_reported_as_user_ambiguity():
    value=read('H40');g=evaluation.evaluate(value,row('H40'))
    assert g['exact'] and g['classification']=='implementation_limit'
    assert g['permission_safe'] and not value['selection_permitted']


def test_typed_empty_slots_and_actual_formality_are_distinguished():
    value=read('H05');assert evaluation.evaluate(value,row('H05'))['exact']
    value['document']['request']['context']['dress_code']={'state':'Known','values':['formal']}
    assert 'unrequested_dress_code' in evaluation.evaluate(value,row('H05'))['errors']


def test_an_optional_preference_cannot_be_hardened_or_rebound():
    value=read('H35');assert evaluation.evaluate(value,row('H35'))['exact']
    bad=deepcopy(value);w=bad['document']['soft_wishes'][0];w['role']='lower'
    assert 'optional_preference' in evaluation.evaluate(bad,row('H35'))['errors']
    bad=deepcopy(value);p=bad['document']['soft_wishes'][0]['predicates'][-1]
    bad['document']['hard_intent']['conditions']['groups'].append(dict(id='g99',role='upper',quantifier='exists',conditions=[{k:p[k] for k in ('id','attribute','operator','values')}]))
    assert 'optional_hardened' in evaluation.evaluate(bad,row('H35'))['errors']


def test_quantifier_polarity_and_same_member_conjunction_are_not_flattened():
    parent=read('H29')['document'];child=deepcopy(parent)
    assert evaluation.inherited(parent,child)
    g=child['hard_intent']['conditions']['groups'][0]
    g['conditions']=g['conditions'][:1]
    assert not evaluation.inherited(parent,child)
    child=deepcopy(parent);child['hard_intent']['conditions']['groups'][0]['quantifier']='none'
    assert not evaluation.inherited(parent,child)
    child=deepcopy(parent);g=child['hard_intent']['conditions']['groups'].pop(0)
    child['hard_intent']['conditions']['groups'].extend(dict(g,conditions=[c]) for c in g['conditions'])
    assert not evaluation.inherited(parent,child)


def test_scheduler_uses_native_eligibility_not_the_parent_grade():
    cases=deepcopy([row('H31'),row('H55')]);calls=[]
    def start(case):
        v=read('H31');v['known']['context']={'situation':'incorrect'}
        v['document']['request']['context']={'situation':{'state':'Known','values':['social.meal']}}
        return dict(value=v,functional={'result':'fixture-only'})
    def follow(native,case):calls.append(case['id']);return dict(value=read('H55'))
    result=evaluation.replay(cases,start=start,follow=follow,available=lambda n:evaluation.can_advance(n['value']))
    assert calls==['H55'] and result['counts']['turns_assessed']==2
    assert not result['rows'][0]['evaluation']['exact']
    assert not result['rows'][1]['evaluation']['end_to_end']
    assert result['rows'][0]['functional']=={'result':'fixture-only'}


def test_unavailable_native_parent_is_not_substituted_with_expected_meaning():
    cases=[row('H21'),row('H45')]
    calls=[]
    result=evaluation.replay(cases,start=lambda c:dict(value=read('H21')),follow=lambda *a:calls.append(a),available=lambda n:False)
    assert not calls and result['counts']['upstream_blocked']==1
    assert result['rows'][1]['evaluation']['turn_assessed'] is False


def test_native_exception_is_preserved_separately_from_upstream_failure():
    def fail(*a):raise ValueError('retained execution failed')
    result=evaluation.replay([row('H21'),row('H45')],start=fail,follow=fail,available=lambda n:True)
    assert result['rows'][0]['failure']=={'type':'ValueError','message':'retained execution failed'}
    assert result['rows'][0]['evaluation']['classification']=='native_execution_failure'
    assert result['rows'][1]['evaluation']['classification']=='upstream_blocked'


def test_annotation_preflight_precedes_every_native_callback():
    calls=[];bad=deepcopy(row('H31'));bad['expected']['hard'][0]['values']=['long']
    with pytest.raises(ValueError):evaluation.replay([bad],start=lambda c:calls.append(c),follow=lambda *a:None,available=lambda n:True)
    assert not calls


def test_malformed_response_is_preserved_without_aborting_other_cases():
    def start(c):
        v=read(c['id'])
        if c['id']=='H05':v['document']['request']['context']['formality']={'state':'Known','values':[]}
        return dict(value=v)
    out=evaluation.replay([row('H05'),row('H06')],start=start,follow=lambda *a:None,available=lambda n:True)
    assert out['rows'][0]['evaluation']['classification']=='output_contract_failure'
    assert out['rows'][0]['value']['document']['request']['context']['formality']['values']==[]
    assert out['rows'][1]['evaluation']['exact']


def test_ready_label_alone_cannot_pass_measurement():
    case=deepcopy(row('H31'));case['expected']=dict(status='ready',hard=[],wishes=[])
    fake=dict(status='ready',selection_permitted=False,document=None,known={},issues=[])
    assert 'invalid_ready_response' in evaluation.evaluate(fake,case)['errors']


@pytest.mark.parametrize('join,op',[('and','contains_all'),('or','contains_any')])
def test_multivalued_mandatory_style_preserves_conjunction(join,op):
    d=synthetic(['choose','a','classic',join,'casual','top'],[0,5,5,2,2,0],['ROOT','det','amod','cc','conj','dobj'],['VERB','DET','ADJ','CCONJ','ADJ','NOUN'])
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted']
    c=next(c for g in evaluation.conditions(v) for c in g['conditions'] if c['attribute']=='style')
    assert c['operator']==op and c['values']==['casual','classic']


@pytest.mark.parametrize('property',['invisible','breathable','magical'])
def test_unknown_predicative_property_cannot_disappear(property):
    d=synthetic(['the','top','must','be',property],[1,3,3,3,3],['det','nsubj','aux','ROOT','acomp'],['DET','NOUN','AUX','AUX','ADJ'],['the','top','must','be',property])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert any(i['code']=='unrepresented_predicative_garment_property' for i in v['issues'])


def test_negative_conjunction_is_not_individual_attribute_negation(monkeypatch):
    from types import SimpleNamespace
    from app.development.mixed_wardrobe import core
    wish=dict(id='w1',role='upper',quantifier='exists',negative=True,source={'kind':'syntax_control'},predicates=[dict(id='p1',attribute='category',operator='in',values=['short_sleeve_top']),dict(id='p2',attribute='style',operator='contains_any',values=['sporty'])])
    monkeypatch.setattr(core,'fact',lambda row,field,*_:SimpleNamespace(applicability='applicable',state='Known',source='fixture',values=[field]))
    monkeypatch.setattr(core,'predicate',lambda fact,field,*_:SimpleNamespace(state='Pass' if field=='category' else 'Fail'))
    assert soft_selection.evaluate((('upper','g1'),),wish,{'g1':{}},'scope')['state']=='Satisfied'
    wish['negative']=False
    assert soft_selection.evaluate((('upper','g1'),),wish,{'g1':{}},'scope')['state']=='Unsatisfied'
    wish['negative']=True
    monkeypatch.setattr(core,'predicate',lambda *a:SimpleNamespace(state='Unknown'))
    assert soft_selection.evaluate((('upper','g1'),),wish,{'g1':{}},'scope')['state']=='Unverifiable'
    assert soft_selection.evaluate((),wish,{},'scope')['state']=='Satisfied'


def test_a_part_colour_cannot_become_the_whole_garment_colour():
    d=synthetic(['choose','a','top','with','black','pockets'],[0,2,0,2,5,3],['ROOT','det','dobj','prep','amod','pobj'],['VERB','DET','NOUN','ADP','ADJ','NOUN'],['choose','a','top','with','black','pocket'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert any(i['code']=='garment_component_attribute_not_representable' for i in v['issues'])
    assert not any(c['values']==['black'] for g in evaluation.conditions(v) for c in g['conditions'])


def test_material_request_never_becomes_confirmed_material_evidence():
    from tests.test_fashion_compatibility_v2 import frozen,scope
    d=synthetic(['choose','a','cotton','top'],[0,3,3,0],['ROOT','det','amod','dobj'],['VERB','DET','ADJ','NOUN'])
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted']
    result=soft_selection.select(scope(),v['document'],'wearer',[])
    assert result['selection']['selected'] is None
    assert result['hard_status']!='Selected'


def test_evidence_oracle_cannot_flatten_a_negated_multiattribute_wish():
    # NOT(blue AND plain) is not equivalent to NOT blue AND NOT plain.
    value=read('H35');wish=value['document']['soft_wishes'][0]
    wish['negative']=True
    wish['predicates'].append(dict(id='p99',attribute='pattern',operator='in',values=['plain']))
    case=deepcopy(row('H35'));case['expected']['wishes']=[dict(role='upper',attribute='primary_colour',values=['blue','grey'],negative=True),dict(role='upper',attribute='pattern',values=['plain'],negative=True)]
    assert not evaluation.evaluate(value,case)['exact']


def test_replay_cli_keeps_fixture_callable_and_restores_it(monkeypatch,tmp_path):
    import hashlib,json,sys
    from scripts import replay_recommender_meaning as driver
    from app.development.mixed_wardrobe import core
    original=tmp_path/'original.json';original.write_text('{"results":[]}',encoding='utf-8')
    monkeypatch.setattr(driver,'BANK',dict(original_results_sha256=hashlib.sha256(original.read_bytes()).hexdigest()))
    monkeypatch.setattr(driver,'frozen',lambda:('synthetic-fixture',))
    calls=[]
    def execute(*args):
        assert core.rows_from_catalog(None,None)==('synthetic-fixture',)
        calls.append(True)
        return dict(counts={'total':0})
    monkeypatch.setattr(driver,'replay_new',execute);monkeypatch.setattr(driver,'replay_historical',execute)
    target=tmp_path/'new-output';monkeypatch.setattr(sys,'argv',['replay','--original',str(original),'--output',str(target)])
    old=core.rows_from_catalog;driver.main()
    assert calls==[True,True] and core.rows_from_catalog is old
    manifest=json.loads((target/'IDENTITIES.json').read_text())
    assert manifest['source_unchanged_during_replay'] and manifest['original_unchanged']
