"""Exposed observations and hand-authored syntax controls, not fresh NLP data."""
from copy import deepcopy
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from tests.recommender_meaning_replay import CASES,row,documents
from tests.test_fashion_compatibility_v2 import scope,frozen
from app.development.recommender_language import meaning,meaning_dialogue,evaluation,partial,next_source,coverage,verified_source,verified_candidate
from app.development.mixed_wardrobe import semantic_model,core


def synthetic(words,heads,deps,pos,lemmas=None):
    return Doc(English().vocab,words=words,spaces=[True]*(len(words)-1)+[False],heads=heads,deps=deps,pos=pos,lemmas=lemmas or words)


def read(ident):
    r=row(ident)
    return meaning.interpret(r['raw'],documents()[ident],evidence=r['evidence'])


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('No inference or legacy interpretation')
    for name in ('load','ready'):monkeypatch.setattr(semantic_model,name,forbidden)
    for module,name in ((partial,'understand'),(next_source,'analyze'),(coverage,'finish'),(verified_source,'analyze'),(verified_candidate,'compile_analysis')):
        monkeypatch.setattr(module,name,forbidden)
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())


@pytest.mark.parametrize('ident',[r['id'] for r in CASES[:44] if r['id'] not in ('H07','H37')])
def test_retained_roots_and_controls(ident):
    value=read(ident)
    assert evaluation.evaluate(value,row(ident))['exact'],value
    if value['document']:
        assert value['document']['research_only'] and value['document']['publication']=='withheld'
        assert value['document']['source_evidence']==row(ident)['evidence']
    else:assert all(i.get('message') for i in value['issues'])


@pytest.mark.parametrize('ident',['H07','H37'])
def test_retained_indirect_role_and_negation_scope_are_corrected(ident):
    value=read(ident)
    assert value['selection_permitted'] and value['status']=='ready'
    assert evaluation.evaluate(value,row(ident))['exact']


@pytest.mark.parametrize('change',['source','probabilities','model','premise'])
def test_retained_evidence_identity_is_not_optional(change):
    r=row('H01');e=deepcopy(r['evidence'])
    if change=='source':e['source_sha256']='0'*64
    elif change=='model':e['model_identity']['version']='other'
    elif change=='premise':e['premise']='different'
    else:e['context_probabilities']['social.meal']=[1,0,0]
    with pytest.raises(ValueError):meaning.interpret(r['raw'],documents()['H01'],evidence=e)


def test_event_and_conditions_do_not_share_whole_request_admission():
    v=read('H25')
    assert v['known']['context']['situation']==row('H25')['expected']['context']
    assert v['known']['hard_conditions'] and not v['selection_permitted']
    assert any(i['code']=='unverified_physical_requirement' for i in v['issues'])
    assert {e['context'] for e in read('H27')['known']['events']}==set(row('H27')['expected']['contexts'])


@pytest.mark.parametrize('verb',['build','assemble','select','suggest'])
def test_request_verb_is_not_a_clothing_grammar_whitelist(verb):
    d=synthetic([verb,'a','black','top'],[0,3,3,0],['ROOT','det','amod','dobj'],['VERB','DET','ADJ','NOUN'])
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted']
    assert any(c['values']==['black'] for g in evaluation.conditions(v) for c in g['conditions'])


@pytest.mark.parametrize('value',['waterproof','breathable','invisible'])
def test_unimplemented_garment_properties_are_not_discarded(value):
    d=synthetic(['choose','a',value,'top'],[0,3,3,0],['ROOT','det','amod','dobj'],['VERB','DET','ADJ','NOUN'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and v['known']['hard_conditions']


def test_conditional_clothing_is_not_promoted_to_unconditional():
    d=synthetic(['if','i','wear','shorts','choose','a','black','top'],[2,2,4,2,4,7,7,4],['mark','nsubj','advcl','dobj','ROOT','det','amod','dobj'],['SCONJ','PRON','VERB','NOUN','VERB','DET','ADJ','NOUN'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert v['known']['hard_conditions'] is None


def test_same_role_category_or_is_one_alternative_not_two_required_garments():
    d=synthetic(['choose','a','skirt','or','trousers'],[0,2,0,2,2],['ROOT','det','dobj','cc','conj'],['VERB','DET','NOUN','CCONJ','NOUN'],['choose','a','skirt','or','trouser'])
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted']
    assert len(evaluation.conditions(v))==1
    assert evaluation.conditions(v)[0]['conditions'][0]['values']==['skirt','trousers']


def test_other_persons_role_does_not_become_wearers_role():
    d=synthetic(['my','brother','is','the','interviewer','for','the','job','interview'],[1,2,2,4,2,4,8,8,5],['poss','nsubj','ROOT','det','attr','prep','det','compound','pobj'],['PRON','NOUN','AUX','DET','NOUN','ADP','DET','NOUN','NOUN'],['my','brother','be','the','interviewer','for','the','job','interview'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and v['known']['context']['role']=='unspecified'


def test_employment_object_is_not_the_wearer_role():
    assert read('H05')['known']['context']['role']=='interviewer'


@pytest.mark.parametrize('patient,expected',[('me','candidate'),('us','candidate'),('him','unspecified')])
def test_interview_patient_and_interviewer_are_distinct_semantic_roles(patient,expected):
    d=synthetic(['the','manager','will','interview',patient,'for','the','job'],[1,3,3,3,3,3,7,5],['det','nsubj','aux','ROOT','dobj','prep','det','pobj'],['DET','NOUN','AUX','VERB','PRON','ADP','DET','NOUN'])
    v=meaning.interpret(d.text,d)
    assert v['known']['context']['role']==expected
    assert v['selection_permitted']==(expected=='candidate')


def test_optional_clauses_do_not_soften_separate_mandatory_clauses():
    v=read('H35');assert not v['issues']
    assert any(g['role']=='lower' and any(c['values']==['black'] for c in g['conditions']) for g in evaluation.conditions(v))
    assert not any(w['role']=='lower' for w in v['document']['soft_wishes'])
    # Parser attaches "no skirt" to an interjection in H22, not the head.
    assert any(g['quantifier']=='none' for g in evaluation.conditions(read('H22')))


def test_all_member_style_is_not_an_existential_or_fashion_fact():
    value=read('H32')
    assert any(g['role']=='all_selected' and g['quantifier']=='all_present' for g in evaluation.conditions(value))
    assert not any('suitable' in str(g) for g in evaluation.conditions(value))


def open_case(session,ident):
    r=row(ident)
    if r['parent']:return submit(session,open_case(session,r['parent']),ident)
    return session.open(r['raw'],documents()[ident],evidence=r['evidence'],owner='owner',wearer='wearer',catalog=scope())


def submit(session,parent,ident):
    r=row(ident)
    return session.submit(parent['id'],r['raw'],documents()[ident],evidence=r['evidence'],owner='owner',wearer='wearer',revision=parent['revision'],catalog=scope())


@pytest.mark.parametrize('ident',['H45','H46','H47','H48'])
def test_actual_retained_role_reply_continues_actual_parent(ident):
    session=meaning_dialogue.Conversation();r=row(ident);opened=open_case(session,r['parent']);before=session.view(opened['id'])
    reply=submit(session,opened,ident);value=reply['understanding']
    assert evaluation.evaluate(value,r)['exact'],value
    assert reply['parent_preserved'] and session.view(opened['id'])==before
    assert value['document']['role_source']['raw']==r['raw']
    assert evaluation.inherited(opened['understanding']['document'] or session.states[opened['id']]['draft'],value['document'])
    assert reply['result'] is not None


@pytest.mark.parametrize('ident',[f'H{i:02d}' for i in range(49,61)])
def test_refinements_execute_on_native_parent_and_preserve_ownership(ident):
    session=meaning_dialogue.Conversation();r=row(ident);opened=open_case(session,r['parent']);before=session.view(opened['id'])
    reply=submit(session,opened,ident)
    assert evaluation.evaluate(reply['understanding'],r)['exact'],reply
    assert session.view(opened['id'])==before
    if reply['understanding']['selection_permitted']:assert reply['result'] is not None


@pytest.mark.parametrize('change',['owner','wearer','revision','catalog'])
def test_foreign_or_stale_continuation_is_rejected(change):
    s=meaning_dialogue.Conversation();p=open_case(s,'H31');r=row('H55')
    args=dict(evidence=r['evidence'],owner='owner',wearer='wearer',revision=p['revision'],catalog=scope())
    args[change]=dict(scope(),extra=True) if change=='catalog' else 'foreign'
    with pytest.raises(ValueError):s.submit(p['id'],r['raw'],documents()['H55'],**args)


def test_expired_native_session_cannot_be_resurrected():
    s=meaning_dialogue.Conversation(ttl=-1);p=open_case(s,'H31')
    with pytest.raises(LookupError):submit(s,p,'H55')


def test_source_binding_changes_never_touch_legacy_candidate():
    # The historical interpreter is preserved. Its aggregate dependency hash
    # changes when the additive offline wish evaluator gains group negation;
    # default, non-group-negative behaviour is tested by the old regressions.
    from hashlib import sha256
    from pathlib import Path
    assert sha256(Path(partial.__file__).read_bytes()).hexdigest()=='3da346ef8e0c807f45e6c9f969b1a22cbc46b7e47cb0a6b2653f5770a90fe1e7'
    from app.development.recommender_language import current_candidate
    assert current_candidate() is meaning


def test_explicit_axis_replacement_and_addition_have_different_logic():
    s=meaning_dialogue.Conversation()
    d=synthetic(['choose','a','blue','top'],[0,3,3,0],['ROOT','det','amod','dobj'],['VERB','DET','ADJ','NOUN'])
    p=s.open(d.text,d,evidence=None,owner='owner',wearer='wearer',catalog=scope())
    for word,expected in [('instead','ready'),('too','pending')]:
        edit=synthetic(['make','it','black',word],[0,0,0,0],['ROOT','dobj','acomp','advmod'],['VERB','PRON','ADJ','ADV'])
        v=s.submit(p['id'],edit.text,edit,evidence=None,owner='owner',wearer='wearer',revision=p['revision'],catalog=scope())
        assert v['understanding']['status']==expected
        if word=='instead':
            assert v['operation']=='replace_required_axis'
            assert v['understanding']['document']['revoked_conditions']
            assert not any(c['values']==['blue'] for g in evaluation.conditions(v['understanding']) for c in g['conditions'])
        else:assert not v['understanding']['selection_permitted']
    assert s.view(p['id'])==p


def test_role_certificate_and_hard_conditions_survive_a_later_edit():
    s=meaning_dialogue.Conversation();p=open_case(s,'H45');v=submit(s,p,'H49')
    d=v['understanding']['document']
    assert d['role_source']['raw']==row('H45')['raw']
    assert d['normalization']['original_text']==row('H21')['raw']
    assert evaluation.inherited(p['understanding']['document'],d)
    assert [t['raw'] for t in d['source_turns']]==[row(i)['raw'] for i in ('H21','H45','H49')]


def test_explicit_occasion_change_removes_only_occasion_specific_defaults():
    s=meaning_dialogue.Conversation();p=open_case(s,'H46');v=submit(s,p,'H50')
    assert p['understanding']['document']['interview_default']
    assert 'interview_default' not in v['understanding']['document']
    assert evaluation.inherited(p['understanding']['document'],v['understanding']['document'])


def test_restatement_establishes_a_new_occasion_and_preserves_source():
    s=meaning_dialogue.Conversation();p=open_case(s,'H02');v=submit(s,p,'H58')
    event=v['understanding']['event']
    assert event['context']=='academic.library_study'
    assert event['mentions']
    assert v['understanding']['document']['source_turns'][-1]['raw']==row('H58')['raw']


def test_pending_edit_cannot_destroy_an_accepted_revision():
    s=meaning_dialogue.Conversation();p=open_case(s,'H17');v=submit(s,p,'H60')
    assert not v['understanding']['selection_permitted'] and v['result'] is None
    assert s.view(p['id'])==p and p['result'] is not None


def test_ambiguous_pronoun_does_not_revoke_either_garments_condition():
    s=meaning_dialogue.Conversation();p=open_case(s,'H29')
    edit=synthetic(['make','it','black','instead'],[0,0,0,0],['ROOT','dobj','acomp','advmod'],['VERB','PRON','ADJ','ADV'])
    v=s.submit(p['id'],edit.text,edit,evidence=None,owner='owner',wearer='wearer',revision=p['revision'],catalog=scope())
    assert not v['understanding']['selection_permitted']
    assert any(i['kind']=='genuine_ambiguity' for i in v['understanding']['issues'])
    assert s.view(p['id'])==p


def test_conversation_turn_and_capacity_limits_are_not_bypassed():
    s=meaning_dialogue.Conversation();p=open_case(s,'H31');s.states[p['id']]['depth']=9
    with pytest.raises(ValueError,match='turn limit'):submit(s,p,'H55')
    s=meaning_dialogue.Conversation()
    for _ in range(16):open_case(s,'H21')
    with pytest.raises(ValueError,match='capacity'):open_case(s,'H21')
