"""CPU-only conditional boundaries, retained facts and exact presentation gates."""
from copy import deepcopy
from pathlib import Path
import json,os
import pytest
from tests.test_outfit_review_request_feedback import no_execution,active,env,source
from tests.test_reviewer_completion import temporary,post,FRESH,replay
from tests.test_reviewer_colour_feedback import body
from tests.test_reviewer_comprehensive_feedback import setup,fixture,FIXTURES
from tests.reviewer_conditional_controls import controls,interpreted,scenario,EXPECTED,unavailable
from app.application.outfit_review import review_request_v126 as reader,review_feedback_v146 as feedback,review_dispatch,review_request_v125 as historical
from app.application.outfit_review import review_request_consolidated as assembler
pytestmark=pytest.mark.usefixtures('no_execution')
CASES=controls()


@pytest.mark.parametrize('kind',list(EXPECTED))
@pytest.mark.parametrize('prefix,capital',[(False,False),(True,False),(False,True)])
def test_conditional_occasions_keep_exact_event_role_and_never_create_requirements(kind,prefix,capital):
    q=interpreted(kind,prefix=prefix,capital=capital);assert not q['unresolved'] and not q['clauses']
    assert (q['occasions'][0]['interpretation']['context'],q['occasions'][0]['interpretation']['role'])==EXPECTED[kind]
    assert q['occasions'][0]['framing']['authority']=='scenario_not_clothing_requirement'
    assert reader.validate(q,q['sources'])==q
    assert 'if' in q['occasions'][0]['framing']['source']['text'].lower()


@pytest.mark.parametrize('kind',list(EXPECTED))
def test_negative_or_foreign_actor_conditions_are_not_relabelled_as_self_scenarios(kind):
    assert interpreted(kind,negated=True)['unresolved']
    assert interpreted(kind,subject='he')['unresolved']


@pytest.mark.parametrize('row',CASES,ids=lambda r:r['id'])
def test_seven_actual_sources_and_confirmed_inventory_through_current_authenticated_route(temporary,monkeypatch,row):
    client,store,photo,_=temporary;monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.SCENARIO);monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    v=body(row);v['review_request_version']=reader.VERSION;response=client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=v);assert response.status_code==200,response.text
    result=response.json();f=result['occasion_feedback'];a=f['review_assessment']['appearance_evaluation'];text=f['presentation']['explanation']
    assert f['version']==feedback.VERSION and a['version']==feedback.POLICY_VERSION and a['scores'] is None
    assert f['assessment']['inventory'][0]['category']=='shirt'
    assert 'trousers helps' not in text and 'contrasting colour direction' not in text and 'blue-family' not in text
    if row['request']['occasions']:assert 'trousers help create' in text and 'presentation' in text
    if 'plain shirt' in row['sources']['goal']:assert 'consider a plain shirt' in f['presentation']['improvement'] and f['review_assessment']['requirements'][0]['truth'] is False
    assert client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=v).json()==result
    target=os.getenv('SMART_WARDROBE_CONDITIONAL_RESULTS')
    if target:Path(target,row['id']+'.json').write_text(json.dumps(result,indent=2),encoding='utf8')


@pytest.mark.parametrize('row',FRESH,ids=lambda r:r['id'])
def test_prior_forty_exposed_interpretations_preserve_requirements_and_uncertainties(row):
    old=replay(row);new=reader.replay_retained(old)
    for field in ('clauses','occasions','unresolved','appearance_targets','restrictions'):assert new[field]==old[field]


@pytest.mark.parametrize('case',FIXTURES,ids=lambda r:r['id'])
@pytest.mark.parametrize('kind',['general_appearance','colour_coordination','style_relationship','pattern_relationship','improvement'])
def test_concise_wording_does_not_change_inherited_findings_advice_eligibility_or_scores(case,kind):
    args=setup(case,kind);before=deepcopy(args);old=feedback.parent.evaluate(*args);new=feedback.evaluate(*args)
    assert args==before and new['scores']==old['scores'] and new['restriction_bindings']==old['restriction_bindings']
    assert [(d['dimension'],d['state'],d['garment_ids'],d['evidence_refs']) for d in old['dimensions']]==[(d['dimension'],d['state'],d['garment_ids'],d['evidence_refs']) for d in new['dimensions']]
    assert [(a['dimension'],a['garment_ids'],a['evidence_refs']) for a in old['advice']]==[(a['dimension'],a['garment_ids'],a['evidence_refs']) for a in new['advice']]


def test_original_if_gate_is_unchanged_for_historical_contracts():
    raw,doc=scenario('informal');q=historical.interpret(raw,'','',parser=lambda _:doc,compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert q['unresolved'][0]['kind']=='conditional' and not q['occasions']


@pytest.mark.parametrize('category,role,verb',[('shirt','upper','helps'),('trousers','lower','help'),('shorts','lower','help'),('jeans','lower','help'),('jacket','outerwear','helps'),('dress','one_piece','helps')])
def test_professional_subject_agreement_uses_count_and_plural_category(category,role,verb):
    a=setup(fixture('formal_shirt_trousers'),'occasion_appearance',dict(context='academic.presentation',role='presenter',original_text='My presentation'))
    a[1][0].update(category=category,role=role);a[2]['item1.category']['value']=[category];a[2]['item1.role']['value']=[role]
    a[1][1]['style']['values']=['casual'];a[2]['item2.style']['value']=['casual']
    text=' '.join(d['text'] for d in feedback.evaluate(*a)['dimensions'])
    assert 'Your '+category+' '+verb+' create a professional look.' in text


@pytest.mark.parametrize('marker',['unless','except'])
def test_exception_markers_still_fail_closed(marker):
    from tests.test_outfit_review_request_understanding import parsed
    raw,doc=scenario();raw=raw.replace('if',marker,1)
    annotations=[(t.pos_,marker if t.lower_=='if' else t.lemma_,t.dep_,t.head.i) for t in doc]
    q=reader.interpret(raw,'','',parser=lambda _:parsed(raw,annotations,0),compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert q['unresolved'] and not q['occasions'] and not q['clauses']


def test_conditional_clothing_possibility_is_not_an_occasion():
    from tests.test_outfit_review_request_understanding import parsed
    raw='Would this outfit work if I wore a black shirt?'
    rows=[('AUX','would','aux',3),('DET','this','det',2),('NOUN','outfit','nsubj',3),('VERB','work','ROOT',3),('SCONJ','if','mark',6),('PRON','I','nsubj',6),('VERB','wear','advcl',3),('DET','a','det',9),('ADJ','black','amod',9),('NOUN','shirt','dobj',6),('PUNCT','?','punct',3)]
    q=reader.interpret(raw,'','',parser=lambda _:parsed(raw,rows,3),compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert q['unresolved'][0]['kind']=='conditional' and not q['clauses'] and not q['occasions']


def test_separate_mandatory_condition_is_not_dropped_by_occasion_scenario():
    from tests.reviewer_hybrid_controls import reconstruct
    row=next(r for r in FRESH if r['id']=='F30');goal,doc=scenario();required=row['goal']
    def parse(raw):return doc if raw==goal else reconstruct(next(t for t in row['trace'] if t['kind']=='syntax' and t['source']==raw))
    q=reader.interpret(goal,'',required,parser=parse,compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert not q['unresolved'] and q['occasions'][0]['interpretation']['role']=='presenter'
    group=q['clauses'][0]['document']['hard_intent']['conditions']['groups'][0]
    assert group['quantifier']=='none' and any(p['attribute']=='category' and p['values']==['shorts'] for p in group['conditions'])


def test_opinion_wrapper_uses_existing_appearance_witness_without_reassigning_the_event_actor():
    from tests.test_outfit_review_request_understanding import parsed
    raw='Do you think this outfit works if I am giving a presentation?'
    rows=[('AUX','do','aux',2),('PRON','you','nsubj',2),('VERB','think','ROOT',2),('DET','this','det',4),('NOUN','outfit','nsubj',5),('VERB','work','ccomp',2),('SCONJ','if','mark',9),('PRON','I','nsubj',9),('AUX','be','aux',9),('VERB','give','advcl',5),('DET','a','det',11),('NOUN','presentation','dobj',9),('PUNCT','?','punct',2)]
    q=reader.interpret(raw,'','',parser=lambda _:parsed(raw,rows,2),compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert not q['unresolved'] and q['occasions'][0]['interpretation']['role']=='presenter' and not q['clauses']


def test_copular_attribute_identification_does_not_become_an_occasion_suitability_request():
    from tests.test_outfit_review_request_understanding import parsed
    raw,doc=scenario();raw=raw.replace('suitable','blue')
    annotations=[(t.pos_,'blue' if t.lemma_=='suitable' else t.lemma_,t.dep_,t.head.i) for t in doc]
    q=reader.interpret(raw,'','',parser=lambda _:parsed(raw,annotations,0),compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    assert q['unresolved'] and not q['occasions'] and not q['clauses']


def test_unresolved_condition_copy_does_not_invent_a_clothing_rule():
    from tests.test_outfit_review_request_understanding import parsed
    raw,doc=scenario(subject='he')
    q=reader.interpret(raw,'','',parser=lambda _:doc,compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    a=list(setup(fixture('formal_shirt_trousers')));a[0]['request']=q
    value=feedback.evaluate(*a)
    assert value['clarifications'] and 'occasion or a possible clothing change' in value['improvement']
    assert 'if-then clothing rule' not in value['improvement'] and not value['advice']
