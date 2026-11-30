"""Partial meaning, atomic clarification and source-bound attribute controls."""
from copy import deepcopy
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from tests.test_recommender_semantic_authority_replay import row,docs
from tests.test_recommender_model_assisted import fabricated
from tests.test_fashion_compatibility_v2 import scope,frozen
from app.development.recommender_language import partial
from app.development.recommender_language.issues import ImplementationLimit
from app.development.mixed_wardrobe import semantic_model,core
from app.domain.value_objects.attribute_conditions import AttributeRequestError

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    monkeypatch.setattr(semantic_model,'load',lambda:(_ for _ in ()).throw(AssertionError('No new inference')))

def evidence(raw,doc,context='social.meal',role=None):return fabricated(partial.prepare(raw,doc),context,role)

def answer_doc():
    return Doc(English().vocab,words=['i','am','the','presenter','.'],spaces=[True,True,True,False,False],heads=[1,1,3,1,1],deps=['nsubj','ROOT','det','attr','punct'],pos=['PRON','AUX','DET','NOUN','PUNCT'],lemmas=['i','be','the','presenter','.'])

def test_real_context_can_survive_failed_role_understanding():
    r=row('M06');d=docs()['M06'];value=partial.understand(r['raw'],d,evidence=r['model_evidence'])
    assert value['status']=='pending' and not value['selection_permitted']
    assert value['known']['context']['situation']=='academic.presentation'
    assert value['issues'][0]['field']=='role' and value['issues'][0]['kind']=='implementation_limit'

@pytest.mark.parametrize('ident',['M24','M25','M26','M29','M31','M32','M36','M38'])
def test_attribute_relation_families_improve_on_retained_real_parses(ident):
    r=row(ident);d=docs()[ident];parts=partial.parts(r['raw'],d)
    # These are exposed parser/binding tests, not new model-validation evidence.
    value=partial.understand(r['raw'],d,evidence=evidence(r['raw'],d))
    assert value['status']=='ready',(ident,value['issues'])
    if ident in ('M29','M31','M32','M36','M38'):assert parts.wishes
    if ident=='M26':
        gs=parts[0].to_dict()['groups']
        assert any(g['role']=='upper' and any(c['attribute']=='primary_colour' and c['values']==['black'] for c in g['conditions']) for g in gs)
        assert any(g['role']=='lower' and any(c['attribute']=='primary_colour' and c['values']==['white'] for c in g['conditions']) for g in gs)

def test_clarification_is_atomic_owner_bound_and_preserves_original_source(monkeypatch):
    r=row('M06');doc=docs()['M06'];catalog=scope();session=partial.Conversation();monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    opened=session.open(r['raw'],doc,evidence=r['model_evidence'],owner='owner',wearer='wearer',catalog=catalog)
    with pytest.raises(ImplementationLimit):session.execute(opened['id'],owner='owner',wearer='wearer',revision=opened['revision'],catalog=catalog)
    reply=answer_doc();ev=evidence(reply.text,reply,'academic.presentation','presenter')
    with pytest.raises(ValueError):session.answer(opened['id'],reply.text,reply,evidence=ev,owner='foreign',wearer='wearer',revision=opened['revision'],catalog=catalog)
    answered=session.answer(opened['id'],reply.text,reply,evidence=ev,owner='owner',wearer='wearer',revision=opened['revision'],catalog=catalog)
    assert answered['understanding']['status']=='ready'
    document=answered['understanding']['document']
    assert document['normalization']['original_text']==r['raw']
    assert document['role_clarification']['source']['raw']==reply.text
    assert document['semantic_metadata']['role_authority']=='user_clarification'
    assert opened['understanding']['known']['hard_conditions']==answered['understanding']['known']['hard_conditions']
    assert session.execute(answered['id'],owner='owner',wearer='wearer',revision=answered['revision'],catalog=catalog)==session.execute(answered['id'],owner='owner',wearer='wearer',revision=answered['revision'],catalog=catalog,independent=True)
    with pytest.raises(ValueError):session.answer(opened['id'],reply.text,reply,evidence=ev,owner='owner',wearer='wearer',revision=opened['revision'],catalog=catalog)

def test_expired_partial_session_cannot_be_resurrected():
    r=row('M06');s=partial.Conversation(ttl=-1);v=s.open(r['raw'],docs()['M06'],evidence=r['model_evidence'],owner='owner',wearer='wearer',catalog=scope())
    with pytest.raises(LookupError):s.execute(v['id'],owner='owner',wearer='wearer',revision=v['revision'],catalog=scope())

def test_known_clothing_facts_remain_available_when_an_attribute_is_unimplemented():
    old=docs()['M22'];ts=list(old);words=['waterproof' if t.text=='plain' else t.text for t in ts]
    d=Doc(English().vocab,words=words,spaces=[bool(t.whitespace_) for t in ts],heads=[t.head.i for t in ts],deps=[t.dep_ for t in ts],pos=[t.pos_ for t in ts],lemmas=['waterproof' if t.text=='plain' else t.lemma_ for t in ts])
    v=partial.understand(d.text,d,evidence=evidence(d.text,d))
    assert v['status']=='pending' and v['issues'][0]['kind']=='implementation_limit'
    assert v['known']['hard_conditions']
    assert not v['selection_permitted']

@pytest.mark.parametrize('words,lemmas',[
    (['i','am','not','the','presenter','.'],['i','be','not','the','presenter','.']),
    (['i','am','the','presenter','in','cotton','.'],['i','be','the','presenter','in','cotton','.']),
])
def test_rejected_answer_keeps_original_partial_state(words,lemmas):
    r=row('M06');session=partial.Conversation();catalog=scope()
    opened=session.open(r['raw'],docs()['M06'],evidence=r['model_evidence'],owner='owner',wearer='wearer',catalog=catalog)
    d=Doc(English().vocab,words=words,spaces=[True]*(len(words)-2)+[False,False],
        heads=[1]*len(words),deps=['nsubj','ROOT']+['dep']*(len(words)-2),
        pos=['PRON','AUX']+['NOUN']*(len(words)-2),lemmas=lemmas)
    with pytest.raises(AttributeRequestError):
        session.answer(opened['id'],d.text,d,evidence=evidence(d.text,d,'academic.presentation','presenter'),owner='owner',wearer='wearer',revision=opened['revision'],catalog=catalog)
    assert session.view(opened['id'])==opened

def test_changed_model_source_scores_are_not_accepted():
    r=row('M06');ev=deepcopy(r['model_evidence']);ev['plan_sha256']='0'*64
    with pytest.raises(ValueError):partial.understand(r['raw'],docs()['M06'],evidence=ev)

def test_refinement_reuses_verified_executor_and_does_not_change_parent(monkeypatch):
    from app.development.recommender_language import next_candidate,turn_execution
    # Retained parsed text only; the parent belongs to the synthetic CPU wardrobe.
    from tests.recommender_comparison_replay import BANK,run,documents
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
    r=next(v for v in BANK['cases'] if v['id']=='V47');parent=run(r,next_candidate)
    start=turn_execution.start(scope(),parent,'wearer',parent_id='test-parent');before=deepcopy(start['state'])
    follow=next(v for v in BANK['cases'] if v['id']=='V49');d=documents()['V49']
    result=partial.refine(scope(),start['state'],follow['raw'],d,owner='owner',wearer='wearer',parent_id='test-parent',evidence=evidence(follow['raw'],d))
    assert result['publication']=='withheld' and start['state']==before
