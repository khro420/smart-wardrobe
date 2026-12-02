"""Retained real dependencies and controlled NLI matrices, never model accuracy."""
import json
from pathlib import Path
from copy import deepcopy
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from app.development.mixed_wardrobe import semantic_corrected as language,semantic_context_scope as scope
from app.development.mixed_wardrobe import semantic_corrected_garments as garments
from app.development.mixed_wardrobe import semantic_model as models
from app.domain.value_objects.attribute_conditions import AttributeRequestError
from tests.recommender_language_replay import annotations,install
from tests.test_active_minilm_context import matrix

BANK=json.loads((Path(__file__).with_name('fixtures')/'recommender_correction_syntax.json').read_text())
def retained(ident):
    row=next(v for v in BANK['cases'] if v['id']==ident);ts=row['tokens']
    doc=Doc(English().vocab,words=[v['text'] for v in ts],spaces=[bool(v['space']) for v in ts],
        heads=[v['head'] for v in ts],deps=[v['dep'] for v in ts],pos=[v['pos'] for v in ts],
        tags=[v['tag'] for v in ts],lemmas=[v['lemma'] for v in ts],sent_starts=[v['sent_start'] for v in ts])
    return row['raw'],doc


def test_nominal_style_and_exclusion_use_independent_existing_groups():
    raw,doc=retained('M05');hard,spans,optional,coverage,units,coarse=garments.garments(doc.text,doc)
    groups=hard.to_dict()['groups']
    assert groups[0]['role']=='all_selected' and groups[0]['quantifier']=='all_present'
    assert groups[0]['conditions'][0]['values']==['casual']
    assert groups[1]['role']=='lower' and groups[1]['quantifier']=='none'
    assert [(c['attribute'],c['values']) for c in groups[1]['conditions']]==[('category',['trousers']),('material',['denim'])]
    assert optional is None and coarse==[]
    assert len({c['id'] for g in groups for c in g['conditions']})==3
    assert all(doc.text[s['start']:s['end']]==s['text'] for s in spans)


def test_third_party_event_is_background_only_with_independent_self_request():
    _,doc=retained('M08');indices=scope.background(doc)
    assert {t.lemma_ for t in doc if t.i in indices}>={'friend','attend','wedding'}
    assert not {'need','black','shirt'} & {t.lemma_ for t in doc if t.i in indices}


@pytest.mark.parametrize('ident',['B03','B08'])
def test_helping_or_preparing_for_another_participant_is_not_own_occasion(ident):
    _,doc=retained(ident)
    assert scope.views(doc,doc.text,[])[0]==[]


def test_own_celebration_does_not_mean_the_wearer_is_getting_married():
    _,doc=retained('C05');marry=next(t for t in doc if t.lemma_=='marry')
    assert scope.activity_actor(marry) is False
    assert scope.context_actor(marry) is True
    assert scope.views(doc,doc.text,[])[0]


def test_source_only_activity_views_remove_companions_and_dangling_connector():
    _,doc=retained('M01');views,_=scope.views(doc,doc.text,[])
    core=next(v for v in views if v['kind']=='activity_without_companion')
    assert 'retail therapy' in core['premise'] and 'friend' not in core['premise']
    _,doc=retained('M02');views,_=scope.views(doc,doc.text,[])
    assert not views[0]['premise'].endswith('and') and 'cotton' not in views[0]['premise']
    for v in views:
        assert all(doc.text[a:b]==doc[i].text for i,(a,b) in zip(v['token_indices'],v['source_spans']))


def test_companion_cannot_establish_otherwise_unsupported_activity():
    strong=matrix('everyday.casual_outing');weak=matrix('everyday.casual_outing',e=-1,c=3,n=2)
    thresholds=language.policy()['thresholds']
    observations=[{'frame':{'kind':kind},'scores':s,'decision':language.decide(s,thresholds)} for kind,s in [('complete_activity',strong),('activity_without_companion',weak)]]
    assert not language.choose(observations,thresholds,require_companion_activity=True)['accepted']


def test_complete_group_activity_is_not_vetoed_by_removing_its_participants():
    strong=matrix('academic.group_study');partial=matrix('academic.group_study',e=1,c=-3,n=1)
    thresholds=language.policy()['thresholds']
    observations=[{'frame':{'kind':kind},'scores':s,'decision':language.decide(s,thresholds)} for kind,s in [('complete_activity',strong),('activity_without_companion',partial)]]
    assert language.choose(observations,thresholds)['context']=='academic.group_study'


@pytest.fixture
def replay(monkeypatch):
    install(monkeypatch)
    for row in BANK['cases']:
        _,doc=retained(row['id']);annotations()[doc.text]=doc
    monkeypatch.setattr(language,'score',lambda _:matrix('everyday.shopping'))


def test_third_party_background_does_not_assign_context_or_drop_black_shirt(replay):
    raw,_=retained('M08');p=language.propose(raw);d=language.document(raw,p)
    assert p['slots']['context']=='none'
    assert any(c['attribute']=='primary_colour' and c['values']==['black'] for g in p['analysis']['hard']['groups'] for c in g['conditions'])
    assert any(c['reason']=='separate_third_party_background' for c in p['analysis']['coverage'])
    assert d['request']['occasion'] is None


def test_semantic_context_hmac_and_source_views_are_rechecked(replay):
    raw,_=retained('M01');p=language.propose(raw)
    assert p['slots']['context']=='everyday.shopping'
    language.document(raw,p)
    bad=deepcopy(p);bad['analysis']['context_resolution']['evidence']['frames'][0]['premise']='different activity'
    with pytest.raises(AttributeRequestError):language.document(raw,bad)


def test_corrected_profile_is_explicit_and_preserves_both_checkpoint_readers(monkeypatch):
    from app.application.recommendation import registered_recommendations as dispatch
    monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,'active_minilm_v2')
    assert dispatch.active().language is language
    assert dispatch.capabilities()['grammar_version']=='hybrid-semantic-intent-1.5.1'
    assert dispatch._reader('registered-wardrobe-quality-1.3.0').language.GRAMMAR=='hybrid-semantic-intent-1.5.0'
    assert dispatch._reader('registered-wardrobe-quality-1.2.1').language.GRAMMAR=='hybrid-semantic-intent-1.4.5'


def test_pre_correction_catalogue_authority_is_exact():
    from app.application.recommendation.registered_archive_resources import accepts_resources
    p=Path(__file__).parents[1]/'app/application/recommendation/config/registered_pre_correction_resources.v1.json'
    resources=json.loads(p.read_text())['resources']
    for version,value in resources.items():
        assert accepts_resources(value,{},version)
        changed=deepcopy(value);changed['grammar_sha256']='0'*64
        assert not accepts_resources(changed,{},version)


def test_jeans_exclusion_is_same_member_and_unknown_is_not_non_denim():
    from dataclasses import replace
    from tests.test_fashion_compatibility_v2 import frozen
    from app.development.mixed_wardrobe import core
    rows=frozen();upper,black,blue,shorts=rows[0],rows[2],rows[3],rows[4]
    black=replace(black,declaration={**black.declaration,'material':['cotton']})
    blue=replace(blue,declaration={**blue.declaration,'material':['denim']})
    group=[dict(id='g01',role='lower',quantifier='none',conditions=[dict(id='c01',attribute='category',operator='in',values=['trousers']),dict(id='c02',attribute='material',operator='contains_any',values=['denim'])])]
    def result(lower):
        items={r.snapshot.garment_id:r for r in (upper,lower)};key=(('upper',upper.snapshot.garment_id),('lower',lower.snapshot.garment_id))
        assert core.first_hard(key,group,items,'controlled')==core.independent_hard(key,group,items,'controlled')
        return core.first_hard(key,group,items,'controlled')
    assert result(black)=='Pass'
    assert result(blue)=='Fail'
    assert result(shorts)=='Pass'  # Known non-trousers do not need denim evidence.
    assert result(replace(black,declaration={k:v for k,v in black.declaration.items() if k!='material'}))=='Unknown'


def test_black_and_cotton_cannot_be_borrowed_from_different_garments():
    from dataclasses import replace
    from tests.test_fashion_compatibility_v2 import frozen
    from app.development.mixed_wardrobe import core
    rows=frozen();black=replace(rows[0],declaration={**rows[0].declaration,'primary_colour':'black','material':['polyester']})
    cotton=replace(rows[1],declaration={**rows[1].declaration,'primary_colour':'white','material':['cotton']})
    group=[dict(id='g01',role='upper',quantifier='exists',conditions=[dict(id='c01',attribute='primary_colour',operator='in',values=['black']),dict(id='c02',attribute='material',operator='contains_any',values=['cotton'])])]
    key=(('upper',black.snapshot.garment_id),('lower',rows[3].snapshot.garment_id));items={r.snapshot.garment_id:r for r in (black,cotton,rows[3])}
    assert core.first_hard(key,group,items,'controlled')=='Fail'
    black=replace(black,declaration={**black.declaration,'material':['cotton']});items[black.snapshot.garment_id]=black
    assert core.first_hard(key,group,items,'controlled')=='Pass'
