"""No model calls: genuine retained scores plus labelled syntax/score controls."""
from copy import deepcopy
import pytest
from tests.test_recommender_meaning import synthetic
from tests.test_fashion_compatibility_v2 import scope,frozen
from tests.recommender_meaning_conversation_replay import BY_ID,documents
from app.development.recommender_language import meaning,meaning_dialogue,evaluation
from app.development.mixed_wardrobe import core,semantic_model
from app.domain.value_objects.attribute_conditions import digest
from pathlib import Path
import json

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('No pretrained models or new syntax execution authorized')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    import spacy
    monkeypatch.setattr(spacy,'load',forbidden)
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())

def evidence(doc,context='professional.office_day',strong=False):
    p=meaning.prepare(doc.text,doc)
    v=dict(source_sha256=p['source_sha256'],normalized_sha256=p['normalized_sha256'],premise=doc.text,model_identity=p['model_identity'],context_probabilities={c:[.2,.01,.79] for c in meaning.CONTEXTS},origin=dict(kind='synthetic_cpu_control_not_observed_model_output'))
    v['context_probabilities'][context]=[.01,.9,.09] if strong else [.03,.3,.67]
    v['identity_sha256']=digest(v);return v

def open_retained(ident='T16'):
    r=BY_ID[ident];s=meaning_dialogue.Conversation();v=s.open(r['raw'],documents()[ident],evidence=r['evidence'],owner='owner',wearer='wearer',catalog=scope());return s,v

def submit(s,v,ident):
    r=BY_ID[ident];return s.submit(v['id'],r['raw'],documents()[ident],evidence=r['evidence'],owner='owner',wearer='wearer',revision=v['revision'],catalog=scope())

def confirm(s,v,context):
    return s.confirm_context(v['id'],context,owner='owner',wearer='wearer',revision=v['revision'],catalog=scope())

@pytest.mark.parametrize('ident,context',[('T16','professional.office_day'),('T51','leisure.city_sightseeing')])
def test_genuine_low_entailment_rank_is_an_option_never_an_automatic_verdict(ident,context):
    s,v=open_retained(ident);under=v['understanding']
    assert not under['selection_permitted'] and v['result'] is None
    assert under['known']['context'] is None
    offered=under['event']['context_proposals']
    assert offered[0]['context']==context and offered[0]['probabilities'][1]<.55
    assert offered[0]['authority']=='tentative_model_proposal'
    child=confirm(s,v,context)
    assert child['understanding']['selection_permitted'],child
    assert child['understanding']['document']['context_resolution']['kind']=='explicit_context_selection'
    assert child['understanding']['document']['event_source']['raw']==BY_ID[ident]['raw']
    assert s.view(v['id'])==v

def test_all_established_conditions_preferences_and_pending_alternative_survive_choice():
    s,v=open_retained()
    for ident in ['T17','T18','T19','T20']:v=submit(s,v,ident)
    assert not v['understanding']['selection_permitted'] and v['result'] is None
    expected_hard=evaluation.group_signature(evaluation.conditions(v['understanding']))
    expected_wishes=evaluation.group_signature(evaluation.wishes(v['understanding']),wishes=True)
    before=s.view(v['id'])
    child=confirm(s,v,'professional.office_day');under=child['understanding']
    assert under['selection_permitted'] and child['alternative_requested']
    assert evaluation.group_signature(evaluation.conditions(under))==expected_hard
    assert evaluation.group_signature(evaluation.wishes(under),wishes=True)==expected_wishes
    assert under['document']['event_source']['raw']==BY_ID['T16']['raw']
    assert s.view(v['id'])==before

@pytest.mark.parametrize('changed',['owner','wearer','revision','catalog','context'])
def test_choice_is_bound_to_owner_wearer_catalog_current_revision_and_offered_option(changed):
    s,v=open_retained();args=dict(owner='owner',wearer='wearer',revision=v['revision'],catalog=scope(),context='professional.office_day')
    args[changed]=dict(scope(),modified=True) if changed=='catalog' else 'unoffered-or-foreign'
    with pytest.raises(ValueError):s.confirm_context(v['id'],**args)
    assert s.view(v['id'])==v

def test_expired_choice_fails_closed():
    s,v=open_retained();s.states[v['id']]['expires']=0
    with pytest.raises(LookupError):confirm(s,v,'professional.office_day')

def test_unsupported_material_or_performance_condition_cannot_be_cleared_by_occasion_choice():
    d=synthetic(['i','need','a','waterproof','top','for','an','unlisted','activity'],[1,1,4,4,1,4,8,8,5],['nsubj','ROOT','det','amod','dobj','prep','det','amod','pobj'],['PRON','VERB','DET','ADJ','NOUN','ADP','DET','ADJ','NOUN'])
    s=meaning_dialogue.Conversation();v=s.open(d.text,d,evidence=evidence(d),owner='owner',wearer='wearer',catalog=scope())
    child=confirm(s,v,'professional.office_day')
    assert not child['understanding']['selection_permitted'] and child['result'] is None
    assert any(i['field']=='condition' for i in child['understanding']['issues'])

def test_choice_cannot_drop_a_second_explicit_occasion():
    s,v=open_retained('T60')
    with pytest.raises(ValueError):confirm(s,v,'ceremony.wedding')

def test_unmatched_purpose_with_garment_modifier_stays_pending():
    d=synthetic(['choose','a','top','for','an','unlisted','activity','with','black','trousers'],[0,2,0,2,6,6,3,6,9,7],['ROOT','det','dobj','prep','det','amod','pobj','prep','amod','pobj'],['VERB','DET','NOUN','ADP','DET','ADJ','NOUN','ADP','ADJ','NOUN'])
    v=meaning.interpret(d.text,d)
    assert v['event']['unresolved_context'] and not v['selection_permitted']
    assert any(g['role']=='lower' for g in evaluation.conditions(v))

def test_unmatched_compound_occasion_cannot_disappear_behind_a_known_garment():
    d=synthetic(['choose','a','festival','outfit','with','a','blue','top'],[0,3,3,0,3,7,7,4],['ROOT','det','compound','dobj','prep','det','amod','pobj'],['VERB','DET','NOUN','NOUN','ADP','DET','ADJ','NOUN'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and v['known']['context'] is None
    assert v['event']['unresolved_scopes'][0]['text']=='festival'

def test_pure_clothing_request_does_not_gain_a_context_from_an_irrelevant_model_rank():
    d=synthetic(['choose','a','blue','top'],[0,3,3,0],['ROOT','det','amod','dobj'],['VERB','DET','ADJ','NOUN'])
    v=meaning.interpret(d.text,d,evidence=evidence(d,'travel.journey',strong=True))
    assert v['selection_permitted'] and not v['event']['occasion_requested'] and v['known']['context'] is None

def test_hypothetical_strong_model_evidence_does_not_require_caption_word_overlap():
    # Synthetic score control, not a changed observation or accuracy result.
    d=documents()['T16'];v=meaning.interpret(d.text,d,evidence=evidence(d,strong=True))
    assert v['selection_permitted'] and v['known']['context']['situation']=='professional.office_day'
    assert any(m['authority']=='pretrained_semantic_observation' for m in v['event']['mentions'])

def test_contradicted_options_are_not_offered_and_unknown_intent_still_blocks():
    d=documents()['T16'];e=evidence(d)
    e['context_probabilities']={c:[.8,.01,.19] for c in meaning.CONTEXTS};e['identity_sha256']=digest({k:v for k,v in e.items() if k!='identity_sha256'})
    v=meaning.interpret(d.text,d,evidence=e)
    assert not v['selection_permitted'] and not v['event']['context_proposals']

def test_candidate_selection_boundary_rejects_unresolved_context_even_if_a_caller_drops_the_question():
    s,v=open_retained();draft=deepcopy(s.states[v['id']]['draft']);draft['event_provenance']=v['understanding']['event']
    with pytest.raises(ValueError,match='unresolved occasion'):meaning.select_outfit(scope(),draft,'wearer',draft['soft_wishes'])

def test_interview_context_selection_still_requires_a_source_bound_participant_role():
    s,v=open_retained()
    assert 'professional.job_interview' in v['understanding']['issues'][0]['choices']
    child=confirm(s,v,'professional.job_interview')
    assert not child['understanding']['selection_permitted']
    assert any(i['field']=='role' for i in child['understanding']['issues'])
    ready=submit(s,child,'T02')
    assert ready['understanding']['selection_permitted']
    assert ready['understanding']['known']['context']['role']=='candidate'

def test_new_unresolved_purpose_cannot_inherit_an_executable_old_occasion():
    s,v=open_retained('T46')
    d=synthetic(['now','i','need','this','for','an','unlisted','activity'],[2,2,2,2,2,7,7,4],['advmod','nsubj','ROOT','dobj','prep','det','amod','pobj'],['ADV','PRON','VERB','PRON','ADP','DET','ADJ','NOUN'])
    child=s.submit(v['id'],d.text,d,evidence=evidence(d),owner='owner',wearer='wearer',revision=v['revision'],catalog=scope())
    assert not child['understanding']['selection_permitted'] and child['result'] is None
    assert child['understanding']['known']['context'] is None
    assert evaluation.group_signature(evaluation.conditions(child['understanding']))==evaluation.group_signature(evaluation.conditions(v['understanding']))

def test_pending_rephrase_replaces_the_question_not_the_clothing_inventory():
    s,v=open_retained()
    d=synthetic(['i','mean','an','unlisted','setting'],[1,1,4,4,1],['nsubj','ROOT','det','amod','dobj'],['PRON','VERB','DET','ADJ','NOUN'])
    child=s.submit(v['id'],d.text,d,evidence=evidence(d),owner='owner',wearer='wearer',revision=v['revision'],catalog=scope())
    assert len([q for q in child['understanding']['issues'] if q['field']=='occasion'])==1
    ready=confirm(s,child,'professional.office_day')
    assert ready['understanding']['selection_permitted']
    assert evaluation.group_signature(evaluation.conditions(ready['understanding']))==evaluation.group_signature(evaluation.conditions(v['understanding']))
    assert ready['understanding']['context_resolution']['source_sha256']==digest(d.text)

def test_additional_occasion_cannot_silently_replace_the_first():
    s,v=open_retained('T46')
    d=synthetic(['also','choose','an','outfit','for','the','office'],[1,1,3,1,3,6,4],['advmod','ROOT','det','dobj','prep','det','pobj'],['ADV','VERB','DET','NOUN','ADP','DET','NOUN'])
    child=s.submit(v['id'],d.text,d,evidence=None,owner='owner',wearer='wearer',revision=v['revision'],catalog=scope())
    assert not child['understanding']['selection_permitted']
    issue=next(i for i in child['understanding']['issues'] if i['code']=='multiple_occasions_across_turns')
    assert issue['context_alternatives']==['travel.journey','professional.office_day']
    with pytest.raises(ValueError):confirm(s,child,'professional.office_day')
    edit=synthetic(['use','the','office','occasion','instead'],[0,3,3,0,0],['ROOT','det','compound','dobj','advmod'],['VERB','DET','NOUN','NOUN','ADV'])
    ready=s.submit(child['id'],edit.text,edit,evidence=None,owner='owner',wearer='wearer',revision=child['revision'],catalog=scope())
    assert ready['understanding']['selection_permitted'],ready
    assert evaluation.group_signature(evaluation.conditions(ready['understanding']))==evaluation.group_signature(evaluation.conditions(v['understanding']))

def test_occasion_alternative_is_not_rewritten_as_a_combined_date_meal():
    d=synthetic(['choose','an','outfit','for','dinner','or','a','date'],[0,2,0,2,3,4,7,4],['ROOT','det','dobj','prep','pobj','cc','det','conj'],['VERB','DET','NOUN','ADP','NOUN','CCONJ','DET','NOUN'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert any(q['code']=='multiple_occasions' for q in v['issues'])
    assert not v['event']['facets']

def test_colour_alternative_does_not_remove_a_genuine_dinner_date_facet():
    d=synthetic(['choose','navy','or','grey','trousers','for','a','dinner','date'],[0,4,1,1,0,4,8,8,5],['ROOT','amod','cc','conj','dobj','prep','det','compound','pobj'],['VERB','ADJ','CCONJ','ADJ','NOUN','ADP','DET','NOUN','NOUN'])
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted'],v
    assert v['event']['context']=='social.date' and v['event']['facets']==['meal:dinner']

def test_two_unresolved_goals_cannot_be_resolved_by_selecting_only_one():
    s,v=open_retained()
    d=synthetic(['also','i','need','this','for','another','unlisted','activity'],[2,2,2,2,2,7,7,4],['advmod','nsubj','ROOT','dobj','prep','det','amod','pobj'],['ADV','PRON','VERB','PRON','ADP','DET','ADJ','NOUN'])
    child=s.submit(v['id'],d.text,d,evidence=evidence(d),owner='owner',wearer='wearer',revision=v['revision'],catalog=scope())
    assert not child['understanding']['selection_permitted']
    issue=next(q for q in child['understanding']['issues'] if q['code']=='multiple_occasions_across_turns')
    assert issue['context_alternatives']==[]
    assert issue['previous_source_sha256']!=issue['current_source_sha256']
    with pytest.raises(ValueError):confirm(s,child,'professional.office_day')

def test_clarifying_a_role_does_not_bypass_a_previously_stated_unsupported_code():
    d=synthetic(['choose','a','top','for','an','unlisted','activity','.','the','dress','code','is','formal'],[0,2,0,2,6,6,3,0,10,10,11,11,11],['ROOT','det','dobj','prep','det','amod','pobj','punct','det','compound','nsubj','ROOT','acomp'],['VERB','DET','NOUN','ADP','DET','ADJ','NOUN','PUNCT','DET','NOUN','NOUN','AUX','ADJ'],['choose','a','top','for','an','unlisted','activity','.','the','dress','code','be','formal'])
    s=meaning_dialogue.Conversation();v=s.open(d.text,d,evidence=evidence(d,'professional.job_interview'),owner='owner',wearer='wearer',catalog=scope())
    chosen=confirm(s,v,'professional.job_interview')
    assert not chosen['understanding']['selection_permitted']
    child=submit(s,chosen,'T02')
    assert not child['understanding']['selection_permitted'] and child['result'] is None
    assert any(q['code']=='reported_code_policy_unavailable' for q in child['understanding']['issues'])


def temporal_observation():
    from spacy.lang.en import English
    from spacy.tokens import Doc
    row=json.loads((Path(__file__).parent/'fixtures/recommender_context_temporal_retained.json').read_text())
    ts=row['tokens']
    doc=Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    return row,doc


def test_retained_working_day_uses_genuine_semantic_evidence_without_a_new_alias():
    row,doc=temporal_observation()
    value=meaning.interpret(row['raw'],doc,evidence=row['evidence'])
    assert value['selection_permitted']
    assert value['known']['context']['situation']=='professional.office_day'
    assert value['event']['mentions'][0]['authority']=='pretrained_semantic_observation'
    assert not value['event'].get('context_resolution')
    assert value['source_conditions']['conditions']['groups'][0]['conditions'][-1]['values']==['navy']


@pytest.mark.parametrize('time',['day','evening','week'])
def test_time_noun_with_unresolved_location_cannot_disappear_or_inherit_old_context(time):
    doc=synthetic(['choose','an','outfit','for','a',time,'at','an','unlisted','location'],[0,2,0,2,5,3,5,9,9,6],['ROOT','det','dobj','prep','det','pobj','prep','det','amod','pobj'],['VERB','DET','NOUN','ADP','DET','NOUN','ADP','DET','ADJ','NOUN'])
    value=meaning.interpret(doc.text,doc,evidence=evidence(doc),parent_context='social.date')
    assert not value['selection_permitted']
    assert value['event']['unresolved_context'] and value['event']['context'] is None
    assert value['event']['unresolved_scopes'][0]['text'].endswith('location')


def test_bare_time_reference_does_not_hallucinate_an_occasion_from_model_ranking():
    doc=synthetic(['choose','navy','trousers','for','tomorrow'],[0,2,0,2,3],['ROOT','amod','dobj','prep','pobj'],['VERB','ADJ','NOUN','ADP','NOUN'])
    value=meaning.interpret(doc.text,doc,evidence=evidence(doc,strong=True))
    assert value['selection_permitted'] and value['known']['context'] is None


def test_measurement_detects_executable_lost_occasion_even_when_ready_was_expected():
    row,doc=temporal_observation();value=meaning.interpret(row['raw'],doc,evidence=row['evidence'])
    value['known']['context']=None;value['document']['request']['context']=None
    case=dict(raw=row['raw'],expected=dict(status='ready',context='professional.office_day',hard_groups=evaluation.conditions(value),wish_groups=[]))
    grade=evaluation.evaluate(value,case)
    assert not grade['permission_safe']
    assert 'requested_occasion_dropped_before_execution' in grade['errors']
