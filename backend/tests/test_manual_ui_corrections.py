"""Targeted retained-language and synthetic confirmed-fact regressions."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import pytest
from tests.test_shared_occasion_policy import install as previous_install
from app.application.recommendation import registered_recommendations as dispatch
from app.development.mixed_wardrobe import semantic_shared as previous,semantic_shared_corrected as language
from app.application.outfit_review import review_request_v1210 as reviewer,review_feedback_v1410 as feedback
from tests.test_reviewer_comprehensive_feedback import fixture,setup


def install(monkeypatch):
    previous_install(monkeypatch)
    from spacy.tokens import Doc
    from spacy.lang.en import English
    from app.development.mixed_wardrobe import semantic_model as models
    from app.application.outfit_review import review_intent_semantics,review_request
    traces=json.loads(Path(__file__).with_name('fixtures').joinpath('manual_ui_language_replay.json').read_text(encoding='utf8'))
    old_parse=models.load()[0];old_score=previous.score;old_classify=review_intent_semantics.classify;old_compile=review_request.compile_clause
    vocab=English().vocab;docs={}
    for raw,ts in traces['syntax'].items():docs[raw]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    monkeypatch.setattr(models,'load',lambda:(lambda raw:docs[raw] if raw in docs else old_parse(raw),None,None))
    def score(raw,**kw):
        key=('purpose:' if kw.get('purpose') else '')+raw
        return deepcopy(traces['scores'][key]) if key in traces['scores'] else old_score(raw,**kw)
    monkeypatch.setattr(language,'score',score)
    monkeypatch.setattr(review_intent_semantics,'classify',lambda raw:deepcopy(traces['classifiers'][raw]) if raw in traces['classifiers'] else old_classify(raw))
    monkeypatch.setattr(review_request,'compile_clause',lambda raw:deepcopy(traces['compiled_clauses'][raw]) if raw in traces['compiled_clauses'] else old_compile(raw))
    monkeypatch.setenv(dispatch.SEMANTIC_ENV,'manual_corrections_v1')
    module=dispatch.active();monkeypatch.setattr(module,'_guarded_cpu',lambda f,*a:f(*a))
    return module


@pytest.mark.parametrize('raw',["I'm getting married.","I'm attending a wedding as a groom.","I'm attending a wedding as a bridesmaid."])
def test_special_wedding_attire_has_a_specific_refusal(monkeypatch,raw):
    install(monkeypatch)
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    with pytest.raises(AttributeRequestError) as e:language.propose(raw)
    assert e.value.reason=='semantic_specialised_wedding_role'


def test_inventory_question_is_whole_inventory_not_missing_reference(monkeypatch):
    install(monkeypatch)
    raw='Does this outfit contain a black shirt suitable for shopping?'
    value=reviewer.interpret(raw,'','')
    assert not value['unresolved']
    assert value['clauses'] and all(c.get('question_kind')==reviewer.QUESTION for c in value['clauses'])
    assert all(s['kind']=='whole_outfit' and not s['selectors'] for s in value['comparison_scopes'])
    assert not any('outfit contain' in str(a) for s in value['comparison_scopes'] for r in s['selectors'] for a in r['reference_attributes'])
    assert value['occasions'][0]['interpretation']['context']=='everyday.shopping'


def question_assessment(monkeypatch,category):
    install(monkeypatch);raw='Does this outfit contain a black shirt suitable for shopping?'
    assessment,inventory,refs,data=setup(fixture('smart_casual'),'occasion_appearance')
    for n,g in enumerate(inventory,1):
        g['style']=dict(state='observed',values=['casual']);g['colours']=dict(state='observed',values=['black'])
        if g['role']=='upper':g['category']=category
        for field in ('style','colours','category'):
            value=g[field];refs[f'item{n}.{field}']['value']=value['values'] if isinstance(value,dict) else [value]
    request=reviewer.interpret(raw,'','');assessment['request']=request
    from app.application.outfit_review import review_feedback,review_conditions
    from app.application.outfit_review.request_assessment_candidate import CompiledReviewClause
    catalog=dict(inventory=[dict(alias='item'+str(n),id=g['id'],label=g['category']) for n,g in enumerate(inventory,1)],facts={k:r['value'] for k,r in refs.items() if r['state']=='confirmed'},references=refs,confirmation_sha256='0'*64)
    assessment['requirements']=review_feedback._requirement_results(request,catalog,clause_model=CompiledReviewClause,requirement_reader=review_conditions)
    return assessment,inventory,refs,data


@pytest.mark.parametrize('category,truth,fragment',[('shirt',True,'Yes.'),('t_shirt',False,'different category'),('top',None,'generic Top category')])
def test_inventory_answers_preserve_exact_categories_without_obligation(monkeypatch,category,truth,fragment):
    args=question_assessment(monkeypatch,category);before=deepcopy(args)
    assert args[0]['requirements'][0]['truth'] is truth
    result=feedback.evaluate(*args)
    assert args==before and fragment in result['overall']
    assert 'requirement' not in result['overall'].lower()
    assert not any(c.get('requirement_identity')==args[0]['requirements'][0]['identity_sha256'] for c in result.get('clarifications',[]))
    assert not any(d['dimension']=='requirements' for d in result['dimensions'])
    assert any(d['dimension']=='inventory' for d in result['dimensions'])
    assert 'changing clothes' in result['improvement'] or truth is None
    assert result['scores'] is None


def test_conditional_shared_occasion_advice_names_confirmed_contrast(monkeypatch):
    install(monkeypatch)
    from app.application.recommendation.shared_occasion_policy import appearance
    event=dict(context='professional.job_interview',role='unspecified',original_text='Job interview',appearance_policy=appearance('professional.job_interview'))
    args=setup(fixture('jersey_sports_shorts'),'occasion_appearance',event)
    before=deepcopy(args);value=feedback.evaluate(*args)
    assert args==before and 'smart-casual' in value['improvement']
    assert 'not a verified item you own' in value['improvement']
    assert 'confirmed' in value['improvement'] and 'actual dress code' in value['improvement']
    option=value['advice'][-1];assert option['owned_alternative'] is False and option['guarantee'] is False
    assert option['garment_ids'] and all(args[2][r]['state']=='confirmed' for r in option['evidence_refs'])


def test_unresolved_keep_binding_cannot_trigger_a_hypothetical_replacement(monkeypatch):
    install(monkeypatch)
    from app.application.recommendation.shared_occasion_policy import appearance
    event=dict(context='professional.job_interview',role='unspecified',original_text='Job interview',appearance_policy=appearance('professional.job_interview'))
    args=setup(fixture('jersey_sports_shorts'),'occasion_appearance',event)
    original=feedback.parent.evaluate(*args)
    original['restriction_bindings']=[dict(state='unresolved',garment_ids=[])]
    monkeypatch.setattr(feedback.parent,'evaluate',lambda *_:deepcopy(original))
    result=feedback.evaluate(*args)
    assert not any(r.get('kind')=='hypothetical_category_level_style_option' for r in result.get('advice',[]))


def test_only_new_mapper_corrects_sports_multilabel_admission(monkeypatch):
    install(monkeypatch)
    from tests.test_context_relevance_ranking import rows
    from app.application.recommendation.general_context_evaluator import EvaluatorSpecification
    from app.application.recommendation.quality_context import QualityContextEvaluator
    from app.application.recommendation.attribute_preference_codec import restore_request
    raw="I'm going to play volleyball."
    request=restore_request(language.document(raw,language.propose(raw))['request'])
    original=EvaluatorSpecification.current('context_22_v2')
    garment=replace(rows()[0],style_tags=('casual','sporty'))
    old=QualityContextEvaluator(original,'registered_practical_style_aliases_v1')
    new=QualityContextEvaluator(original,'registered_manual_style_sets_v1')
    assert old.member_condition(garment,request,'occasion')[0]=='Unknown'
    assert new.member_condition(garment,request,'occasion')[0]=='Pass'
    assert QualityContextEvaluator(original,'registered_manual_style_sets_v1').member_condition(replace(garment,style_tags=('casual',)),request,'occasion')[0]=='Unknown'


def test_new_dispatch_is_additive_and_preserves_earlier_review_versions(monkeypatch):
    from app.application.outfit_review import review_dispatch as d
    monkeypatch.setenv(d.OVERRIDE,d.MANUAL)
    assert d.resolve(d.MANUAL)[1]=='active-review-request-feedback-1.4.10'
    assert d.resolve(d.SHARED)[1]=='active-review-request-feedback-1.4.9'
    assert d.resolve(d.OCCASION)[1]=='active-review-request-feedback-1.4.8'
    monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true')
    for profile,version in [('shared_occasion_v1','registered-wardrobe-quality-1.5.0'),('manual_corrections_v1','registered-wardrobe-quality-1.5.1')]:
        monkeypatch.setenv(dispatch.SEMANTIC_ENV,profile);assert dispatch.active().VERSION==version


def test_inventory_colour_and_category_bind_to_the_same_garment(monkeypatch):
    assessment,inventory,refs,data=question_assessment(monkeypatch,'shirt')
    refs['item1.colours']['value']=['white'];inventory[0]['colours']=dict(state='observed',values=['white'])
    from app.application.outfit_review import review_feedback,review_conditions
    from app.application.outfit_review.request_assessment_candidate import CompiledReviewClause
    catalog=dict(inventory=[dict(alias='item'+str(n),id=g['id'],label=g['category']) for n,g in enumerate(inventory,1)],facts={k:r['value'] for k,r in refs.items() if r['state']=='confirmed'},references=refs,confirmation_sha256='1'*64)
    assessment['requirements']=review_feedback._requirement_results(assessment['request'],catalog,clause_model=CompiledReviewClause,requirement_reader=review_conditions)
    assert assessment['requirements'][0]['truth'] is False  # Black trousers do not make the white shirt black.
    assert 'No confirmed' in feedback.evaluate(assessment,inventory,refs,data)['overall']


@pytest.mark.parametrize('raw,context,question',[
    ('Does this outfit include black trousers?',None,True),
    ('Is my black T-shirt suitable for shopping?','everyday.shopping',False)])
def test_two_genuine_failures_corrected_by_taxonomy_and_owned_subject_replay(monkeypatch,raw,context,question):
    install(monkeypatch);value=reviewer.interpret(raw,'','')
    assert not value['unresolved']
    assert {e['interpretation']['context'] for e in value['occasions']}==({context} if context else set())
    assert bool([c for c in value['clauses'] if c.get('question_kind')==reviewer.QUESTION]) is question


def test_garment_occasion_projection_does_not_adopt_foreign_possession(monkeypatch):
    install(monkeypatch)
    from app.application.outfit_review import shared_occasion_adapter_v2 as adapter
    from app.development.mixed_wardrobe import semantic_model as models
    raw='Is my black T-shirt suitable for shopping?';doc=models.load()[0](raw)
    assert adapter.activity_source(raw,list(doc))[0]=='shopping'
    # Authored dependency control differs only in possessor; no model execution.
    from spacy.tokens import Doc
    foreign=Doc(doc.vocab,words=[('her' if t.lower_=='my' else t.text) for t in doc],spaces=[bool(t.whitespace_) for t in doc],heads=[t.head.i for t in doc],deps=[t.dep_ for t in doc],pos=[t.pos_ for t in doc],lemmas=[('her' if t.lower_=='my' else t.lemma_) for t in doc])
    assert adapter.activity_source(foreign.text,list(foreign))[0]==foreign.text
