"""Exposed real-parse replay and authored controls, not fresh model accuracy."""
from copy import deepcopy
import pytest
from tests.recommender_comparison_replay import BANK,documents,run
from tests.recommender_quality_replay import BANK as PARENTS,annotations
from tests.recommender_language_replay import BANK as EARLIER
from tests.test_fashion_compatibility_v2 import frozen,scope
from app.application.nlp.compositional_input_v1 import normalize
from app.development.recommender_language import next_candidate as reader,candidate as original,turn_execution as turns,soft_selection
from app.development.recommender_language.issues import ImplementationLimit,GenuineAmbiguity,RequirementConflict
from app.development.mixed_wardrobe import semantic_model,core
from app.domain.value_objects.attribute_conditions import AttributeRequestError,digest
from spacy.tokens import Doc
from spacy.lang.en import English

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    def forbidden(*args):raise AssertionError('Approved model batch is finished; no more inference')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)

SUPPORTED=[r for r in BANK['cases'] if r['family']!='dialogue' and r['expected']['decision']=='accept']

@pytest.mark.parametrize('case',SUPPORTED,ids=lambda c:c['id'])
def test_corrected_exposed_supported_requests(case):
    d=run(case,reader);e=case['expected'];context=d['request'].get('context',{})
    if e.get('context'):assert context['situation']['values']==[e['context']]
    if e.get('role'):assert context['role']['values']==[e['role']]
    groups=d['hard_intent']['conditions']['groups'] if d['hard_intent'] else []
    if e.get('predicate'):
        p=e['predicate']
        assert any(g['role']==p['role'] and (g['quantifier']=='none')==p['negative'] and any(c['attribute']==p['attribute'] and set(c['values'])==set(p['values']) for c in g['conditions']) for g in groups)
    if e.get('optional'):
        p=e['optional'];assert any(w['role']==p['role'] and any(c['attribute']==p['attribute'] and set(c['values'])==set(p['values']) and c['negative']==p.get('negative',False) for c in w['predicates']) for w in d['soft_wishes'])
        assert not any(g['quantifier']!='none' and any(c['attribute']==p['attribute'] and set(c['values'])==set(p['values']) for c in g['conditions']) for g in groups)
    assert d['publication']=='withheld'

@pytest.mark.parametrize('ident',['V37','V38','V39','V40','V42','V43','V44','V45','V46','V48'])
def test_controls_still_refuse_without_dropping_requirements(ident):
    case=next(r for r in BANK['cases'] if r['id']==ident)
    with pytest.raises(AttributeRequestError):run(case,reader)

def test_clear_unsupported_requests_and_conflicts_are_not_called_ambiguity():
    for ident in ('V37','V38','V44','V45','V46','V48'):
        with pytest.raises(ImplementationLimit):run(next(r for r in BANK['cases'] if r['id']==ident),reader)
    with pytest.raises(RequirementConflict):run(next(r for r in BANK['cases'] if r['id']=='V43'),reader)

def test_competing_explicit_wishes_are_preserved_not_forced_into_hard_conflict():
    # Original V41 expected a refusal under the old single-wish policy. Its
    # frozen label/result is untouched; this is a separate changed-policy test.
    d=run(next(r for r in BANK['cases'] if r['id']=='V41'),reader)
    assert d['hard_intent'] is None and len(d['soft_wishes'])==2
    assert {c['values'][0] for w in d['soft_wishes'] for c in w['predicates'] if c['attribute']=='primary_colour'}=={'blue','red'}

def parent(ident):
    p=next(r for r in PARENTS['cases'] if r['id']==ident)
    return original.interpret(p['raw'],annotations()[normalize(p['raw'])['normalized_text']],nli_prediction=p['nli_unrestricted_prediction'])

def execute(case,monkeypatch,independent=False):
    catalog=scope();monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    root=turns.start(catalog,parent(case['expected']['parent_case_id']),'wearer',parent_id='original')
    old=deepcopy(root['state'])
    out=turns.turn(catalog,root['state'],case['raw'],documents()[case['id']],owner='owner',wearer='wearer',parent_id='original',independent=independent)
    assert root['state']==old
    return root,out

@pytest.mark.parametrize('ident',['V49','V50','V51','V52','V55','V56','V57','V58','V59','V60'])
def test_real_followup_traces_reach_executable_selection_without_new_models(monkeypatch,ident):
    case=next(r for r in BANK['cases'] if r['id']==ident);root,out=execute(case,monkeypatch)
    assert out['publication']=='withheld' and out['requires_server_owned_parent']
    assert out['result']['hard_status'] in ('Selected','NoMatchingCandidates','InsufficientEvidence','RefinementExhausted')
    if ident in ('V49','V50') and out['result']['selection']['selected']:
        assert out['result']['selection']['selected']!=root['result']['selection']['selected']
    if ident=='V60':assert len(out['state']['document']['soft_wishes'])==2
    if ident=='V59':assert out['state']['document']['request']['context']['situation']['values']==['everyday.shopping']
    if ident=='V56':assert out['state']['document']['hard_intent']['version']=='research-multisource-hard-0.1.0'

def test_ambiguous_referent_still_requires_clarification(monkeypatch):
    case=next(r for r in BANK['cases'] if r['id']=='V54')
    with pytest.raises(GenuineAmbiguity):execute(case,monkeypatch)

def test_explicit_unique_axis_replacement_retains_other_requirements(monkeypatch):
    case=next(r for r in BANK['cases'] if r['id']=='V53')
    before,out=execute(case,monkeypatch)
    assert out['operation']=='replace_required_axis'
    groups=out['state']['document']['hard_intent']['conditions']['groups']
    assert any(c['attribute']=='primary_colour' and c['values']==['red'] for g in groups for c in g['conditions'])
    assert not any(c['attribute']=='primary_colour' and c['values']==['black'] for g in groups for c in g['conditions'])
    assert any(c['attribute']=='pattern' and c['values']==['plain'] for g in groups for c in g['conditions'])
    assert out['state']['document']['revoked_conditions']

def test_turn_state_tampering_and_cross_owner_scopes_fail(monkeypatch):
    case=next(r for r in BANK['cases'] if r['id']=='V49');catalog=scope();monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    state=turns.start(catalog,parent('Q19'),'wearer',parent_id='p')['state']
    with pytest.raises(ValueError):turns.turn(catalog,state,case['raw'],documents()['V49'],owner='foreign',wearer='wearer',parent_id='p')
    bad=deepcopy(state);bad['document']['request']['intent']='tampered'
    with pytest.raises(ValueError):turns.turn(catalog,bad,case['raw'],documents()['V49'],owner='owner',wearer='wearer',parent_id='p')

@pytest.mark.parametrize('ident',['V49','V50','V51','V52','V55','V56','V57','V58','V59','V60'])
def test_independent_turn_selection_agrees(monkeypatch,ident):
    c=next(r for r in BANK['cases'] if r['id']==ident)
    _,first=execute(c,monkeypatch);_,second=execute(c,monkeypatch,True)
    assert first['result']==second['result']

@pytest.mark.parametrize('case',PARENTS['cases']+EARLIER['cases'],ids=lambda c:c['id'])
def test_previous_genuine_traces_keep_semantic_content(case):
    e=case['expected'];doc=annotations()[normalize(case['raw'])['normalized_text']]
    if e['decision']=='clarify':
        with pytest.raises(AttributeRequestError):reader.interpret(case['raw'],doc)
        return
    d=reader.interpret(case['raw'],doc);context=d['request'].get('context',{})
    assert (context.get('situation',{}).get('values') or ['none'])[0]==e['context']
    if e.get('role'):assert context['role']['values']==[e['role']]
    groups=(d.get('hard_intent') or {}).get('conditions',{}).get('groups',[])
    for p in e.get('predicates',[]):
        assert any(g['role']==p['role'] and g['quantifier']!='none' and any(c['attribute']==p['attribute'] and set(c['values'])==set(p['values']) for c in g['conditions']) for g in groups)
    if e.get('optional'):
        assert any(any(p['attribute']=='primary_colour' and set(p['values'])==set(e['optional_values']) for p in w['predicates']) for w in d['soft_wishes'])
    if e.get('no_mandatory_colour'):
        assert not any(g['quantifier']!='none' and any(c['attribute']=='primary_colour' for c in g['conditions']) for g in groups)
    for key,field in [('negative_category','category'),('negative_pattern','pattern'),('negative_colour','primary_colour')]:
        if key not in e:continue
        wanted=e[key];values={wanted} if isinstance(wanted,str) else set(wanted['values'])
        assert any(g['quantifier']=='none' and any(c['attribute']==field and set(c['values'])==values for c in g['conditions']) for g in groups)

def test_negative_optional_extraction_reaches_execution_without_a_hard_ban(monkeypatch):
    c=next(r for r in BANK['cases'] if r['id']=='V47');d=run(c,reader)
    assert d['hard_intent'] is None
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    result=soft_selection.select(scope(),d,'wearer',d['soft_wishes'])
    assert result['hard_status']=='Selected'
    assert result['selection']['wishes'][0]['source']['original_marker']['text'].lower()=='prefer'

def test_multiple_preference_interpretation_reaches_selection_without_new_weights(monkeypatch):
    c=next(r for r in BANK['cases'] if r['id']=='V41');d=run(c,reader)
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    result=soft_selection.select(scope(),d,'wearer',d['soft_wishes'])
    assert result['hard_status']=='Selected' and len(result['selection']['wishes'])==2
    assert not result['selection']['optional_weights_invented']

def test_diagnostic_context_cannot_accept_an_unregistered_model_label():
    c=BANK['cases'][0]
    with pytest.raises(ValueError,match='Unregistered NLI'):reader.interpret(c['raw'],documents()[c['id']],nli_prediction='fabricated_context')

def mutate_trace(ident,changes):
    old=documents()[ident]
    return Doc(English().vocab,words=[changes.get(t.text,t.text) for t in old],spaces=[bool(t.whitespace_) for t in old],heads=[t.head.i for t in old],deps=[t.dep_ for t in old],pos=[t.pos_ for t in old],tags=[t.tag_ for t in old],lemmas=[changes.get(t.text,t.lemma_) for t in old],sent_starts=[t.is_sent_start for t in old])

@pytest.mark.parametrize('ident,changes',[
    ('V27',{'plain':'waterproof'}),('V29',{'plain':'magical'}),
    ('V32',{'available':'waterproof'}),('V33',{'i':'she'}),
    ('V47',{'without':'unless'}),('V35',{'optional':'mandatory'}),
    ('V04',{'i':'she'}),('V02',{'friends':'invisible'}),
])
def test_authored_residual_semantics_never_vanish(ident,changes):
    d=mutate_trace(ident,changes)
    with pytest.raises(AttributeRequestError):reader.interpret(d.text,d)

def test_authored_material_preference_retains_unsupported_requirement_tail():
    old=documents()['V32'];words=[t.text for t in old][:-1]+['and','must','be','waterproof','.'];n=len(old)-1
    heads=[t.head.i for t in old][:-1]+[n+2,n+2,7,n+2,1]
    d=Doc(English().vocab,words=words,spaces=[bool(t.whitespace_) for t in old][:-1]+[True,True,True,False,False],heads=heads,
        deps=[t.dep_ for t in old][:-1]+['cc','aux','conj','acomp','punct'],pos=[t.pos_ for t in old][:-1]+['CCONJ','AUX','AUX','ADJ','PUNCT'],
        lemmas=[t.lemma_ for t in old][:-1]+['and','must','be','waterproof','.'])
    with pytest.raises(AttributeRequestError):reader.interpret(d.text,d)

def test_explicit_replacement_does_not_remove_a_prohibition(monkeypatch):
    catalog=scope();monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    root=turns.start(catalog,parent('Q32'),'wearer',parent_id='root')
    c=next(r for r in BANK['cases'] if r['id']=='V53')
    first=turns.turn(catalog,root['state'],c['raw'],documents()['V53'],owner='owner',wearer='wearer',parent_id='root')
    groups=first['state']['document']['hard_intent']['conditions']['groups']
    assert any(g['quantifier']=='none' and any(x['attribute']=='primary_colour' and x['values']==['blue'] for x in g['conditions']) for g in groups)

def test_ambiguous_replacement_does_not_erase_one_of_several_same_axis_conditions(monkeypatch):
    catalog=scope();monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    root=turns.start(catalog,parent('Q19'),'wearer',parent_id='root')
    first=next(r for r in BANK['cases'] if r['id']=='V53')
    fake=deepcopy(root['state']);g=deepcopy(fake['document']['hard_intent']['conditions']['groups'][0]);g['id']='g02';g['conditions']=[dict(id='c04',attribute='primary_colour',operator='in',values=['black'])]
    # This test builds an explicitly authored trusted research state; changing
    # an external signed receipt could never create such a parent.
    fake['document']['hard_intent']['conditions']['groups'].append(g);fake['state_sha256']=digest({k:v for k,v in fake.items() if k!='state_sha256'})
    with pytest.raises(GenuineAmbiguity):turns.turn(catalog,fake,first['raw'],documents()['V53'],owner='owner',wearer='wearer',parent_id='root')
