"""Facts-first CPU controls;no real AI,template execution or fashion-accuracy claim."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json,sys
import pytest
from jsonschema import Draft202012Validator

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
import outfit_review_separated_feedback as s
from tests.test_outfit_review_qwen35_adapter import a,Harness
import tests.test_outfit_review_qwen35_adapter as old_tests

NEGATIVE=json.loads((Path(__file__).parent/'fixtures/outfit_review_qwen35_a3_negative.json').read_text(encoding='utf-8'))


@pytest.fixture(autouse=True)
def no_real_inference(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('No real native execution or network allowed in CPU preparation')
    monkeypatch.setattr(a.subprocess,'Popen',forbidden)
    monkeypatch.setattr(a.urllib.request,'urlopen',forbidden)


def proposal(case='A01',text='The repeated navy can read as a visual link between these pieces,if a connected palette is your aim.',refs=None):
    return dict(evidence_ids=refs or ['item2.colours','item4.colours'],insights=[text],suggestion=None)


@pytest.mark.parametrize('case',['R01','A01','W01','M01','U01','S01'])
def test_source_specific_automatic_facts_without_model_or_human_approval(case):
    e=s.evidence(case);v=s.compose(case)
    assert v['source_sha256']==e['input_sha256']
    assert [i['id'] for i in v['outfit_overview']]==[i['id'] for i in e['inventory']]
    assert [r['disposition'] for r in v['occasion_suitability']['requirements']]==[r['disposition'] for r in e['requirements']]
    assert v['scores'] is None and not v['scoring_performed']
    assert not v['styling_insight'] and v['optional_improvement'] is None
    assert v['outfit_overview'] and v['commentary_state']=='missing'
    assert 'research_commentary_audit' not in v


@pytest.mark.parametrize('case,disposition',[('R01','supported_conflict'),('W01','supported_alignment')])
def test_independent_alignment_conflict_cannot_be_overwritten_by_model(case,disposition):
    raw=json.dumps(dict(evidence_ids=['item1.style'],insights=['Everything complies with all occasion requirements.'],suggestion=None))
    base=s.compose(case);v=s.compose(case,raw)
    assert v['occasion_suitability']==base['occasion_suitability']
    assert v['occasion_suitability']['requirements'][0]['disposition']==disposition
    assert v['commentary_state']=='withheld_unverified_prose'
    assert not v['styling_insight'] and 'Everything complies' not in json.dumps(v)


def test_a3_original_negative_raw_stays_exact_and_is_not_repaired():
    raw=NEGATIVE['raw'];assert sha256(raw.encode()).hexdigest()==NEGATIVE['sha256']
    c=s.compose('R01',raw);audit=s.inspect_commentary('R01',raw)
    assert audit['raw']==raw and audit['raw_sha256']==NEGATIVE['sha256']
    assert audit['state']=='invalid' and not c['styling_insight']
    assert c['occasion_suitability']['requirements'][0]['disposition']=='supported_conflict'
    # Verbatim retained excerpt in a scripted NEW-protocol envelope is a CPU
    # negative,not a fabricated successful historical Qwen response.
    excerpt=raw[raw.index('This ensemble'):raw.index('\n\nSuggested improvement:')]
    v=dict(evidence_ids=['item1.style'],insights=[excerpt],suggestion=None)
    wrapped=s.inspect_commentary('R01',json.dumps(v))
    assert wrapped['state']=='withheld_unverified_prose' and wrapped['candidate']['insights']==[excerpt]
    assert s.compose('R01',json.dumps(v))['occasion_suitability']==c['occasion_suitability']


def test_unknown_and_uncertain_attributes_stay_unqualified():
    e=s.evidence('U01');v=s.factual_view('U01')
    assert any(x['attribute']=='pattern' and x['state']=='uncertain' for x in v['unknown_details'])
    assert any(x['attribute']=='style' and x['state']=='unknown' for x in v['unknown_details'])
    assert 'stripe' not in ' '.join(i['text'] for i in v['outfit_overview'])
    assert 'item1.pattern' not in s.model_input('U01')['confirmed_visual_evidence']
    bad=dict(evidence_ids=['item1.pattern'],insights=['Definitely striped.'],suggestion=None)
    assert s.inspect_commentary('U01',json.dumps(bad))['state']=='invalid'
    assert e['references']['item1.pattern']['state']=='uncertain'


@pytest.mark.parametrize('attribute,values,role,quantifier,expected',[
    ('material',['cotton'],'upper','exists','unresolved'),
    ('palette_colour',['black'],'lower','exists','supported_alignment'),
    ('palette_colour',['black'],'upper','exists','supported_conflict'),
    ('palette_colour',['red'],'all_selected','none','supported_alignment'),
    ('palette_colour',['red','green'],'upper','exists','supported_alignment'),
])
def test_scoped_conditions_negation_or_and_unresolved_criteria_are_preserved(monkeypatch,attribute,values,role,quantifier,expected):
    _,p,o=s.pilot.load_case('R01')
    group=dict(id='g1',role=role,quantifier=quantifier,conditions=[dict(id='x1',attribute=attribute,operator='contains_any',values=values)])
    o=o.model_copy(update=dict(requirements=('Required group: '+json.dumps(group),),dress_code=None,formality=None))
    context=s.pilot.source_reader.compile_context(p,o)
    monkeypatch.setattr(s,'evidence',lambda case:context)
    v=s.compose('R01')
    assert v['occasion_suitability']['requirements'][0]['disposition']==expected
    assert v['occasion_suitability']['requirements'][0]['predicates']==group['conditions']


def test_no_event_dress_code_is_invented_and_mixed_styles_are_not_penalized():
    v=s.compose('S01');assert not v['occasion_suitability']['requirements']
    assert 'no dress code is assumed' in v['occasion_suitability']['message']
    mixed=s.compose('M01')
    row=next(r for r in mixed['recorded_relationships'] if 'style labels differ' in r['text'])
    assert 'no aesthetic strength or problem' in row['text']
    assert mixed['scores'] is None


def test_actual_colour_repetition_and_layer_members_are_deterministic():
    v=s.factual_view('A01');c=s.evidence('A01')
    layer=c['references']['layer1']['value']
    row=next(r for r in v['recorded_relationships'] if 'layer1' in r['evidence_ids'])
    assert row['garment_ids']==[layer['over'],layer['under']]
    assert 'jacket' in row['text'] and 'shirt' in row['text']
    assert any('colour navy repeats' in r['text'] and r['garment_ids']==['A01-g2','A01-g4'] for r in v['recorded_relationships'])
    assert not any('weather' in r['text'] or 'comfort' in r['text'] for r in v['recorded_relationships'])


@pytest.mark.parametrize('case',['R01','A01','W01','M01','U01','S01'])
def test_model_task_contains_visual_evidence_but_no_authoritative_decision_slot(case):
    data=s.model_input(case);refs=data['confirmed_visual_evidence']
    assert not any(r.startswith(('context.','requirement.')) for r in refs)
    assert 'occasion' not in data and 'requirements' not in data
    assert 'independent_requirement_comparisons' not in data
    schema=s.schema(case);Draft202012Validator.check_schema(schema)
    assert set(schema['properties'])=={'evidence_ids','insights','suggestion'}
    assert schema['properties']['insights']['maxItems']==2
    assert '50-90' in s.messages(case)[0]['content']


@pytest.mark.parametrize('bad',['missing_refs','unknown_ref','duplicate','score','overwrite_requirement','too_many','duplicate_key','empty','oversize'])
def test_small_interface_refuses_invalid_protocol_without_rewriting_or_losing_fallback(bad):
    v=proposal();raw=None
    if bad=='missing_refs':v['evidence_ids']=[]
    elif bad=='unknown_ref':v['evidence_ids']=['item1.material']
    elif bad=='duplicate':v['evidence_ids']*=2
    elif bad=='score':v['score']=99
    elif bad=='overwrite_requirement':v['requirements']=[dict(disposition='supported_alignment')]
    elif bad=='too_many':v['insights']*=3
    elif bad=='duplicate_key':raw=json.dumps(v).replace('"insights":','"insights": [], "insights":',1)
    elif bad=='empty':v['insights']=['  ']
    else:raw='x'*8193
    raw=raw if raw is not None else json.dumps(v)
    out=s.inspect_commentary('A01',raw)
    assert out['state']=='invalid' and out['raw']==raw
    fallback=s.compose('A01',raw)
    assert fallback['outfit_overview'] and not fallback['styling_insight']
    assert fallback['recorded_relationships']==s.factual_view('A01')['recorded_relationships']


def test_known_citations_do_not_admit_unsupported_or_even_plausible_natural_text():
    for text in ('This jacket keeps you warm in wet weather.','The repeated navy can read as a visual link between these pieces.'):
        v=proposal(text=text)
        out=s.inspect_commentary('A01',json.dumps(v))
        assert out['state']=='withheld_unverified_prose' and not out['automatic_semantic_verification']
        assert out['candidate']['insights']==[text] and not out['display_insights']
        assert not s.compose('A01',json.dumps(v))['styling_insight']


def test_absent_ai_text_is_valid_and_needs_no_reviewer_to_display_facts():
    raw=json.dumps(dict(evidence_ids=[],insights=[],suggestion=None))
    assert s.inspect_commentary('A01',raw)['state']=='missing'
    assert s.compose('A01',raw)['outfit_overview']
    assert not hasattr(s,'SemanticDecision')


def test_new_adapter_profile_preserves_baseline_and_candidate_resource_settings():
    old=a.prepare('A01');v=a.prepare_for_profile('A01',s.PROFILE)
    assert old['plan']['max_tokens']==384 and v['plan']['max_tokens']==256
    assert old['candidate']==v['candidate'] and old['runtime']==v['runtime'] and old['resource_profile']==v['resource_profile']
    assert v['plan']['messages']==s.messages('A01') and v['plan']['word_target']==[50,90]
    assert v['plan']['request_settings']['response_format']['json_schema']['schema']==s.schema('A01')
    assert a.prepare('A01')==old
    with pytest.raises(PermissionError):a.require_approval(old_tests.approval(),'A01',s.PROFILE)


def test_mock_short_commentary_workflow_never_publishes_ai_or_overwrites_requirement(tmp_path,monkeypatch):
    original_approval=old_tests.approval
    monkeypatch.setattr(old_tests,'approval',lambda mode='feedback':{**original_approval(mode),'feedback_profile':s.PROFILE})
    h=Harness(tmp_path);original_http=h.http
    def http(proc,port,folder,guard):
        lower=original_http(proc,port,folder,guard)
        def call(endpoint,body=None,timeout=5):
            if endpoint!='/v1/chat/completions':return lower(endpoint,body,timeout)
            h.posts+=1
            assert body['max_tokens']==256 and 'response_format' in body
            raw=json.dumps(dict(evidence_ids=['item1.style'],insights=['Everything meets the occasion.'],suggestion=None))
            return dict(choices=[dict(finish_reason='stop',message=dict(content=raw))],usage=dict(completion_tokens=20))
        return call
    r=h.run(feedback_profile=s.PROFILE,_http=http)
    assert h.spawns==h.posts==1 and not h.alive
    assert r['provenance']['feedback_profile']==s.PROFILE
    assert r['feedback']['presentation']['occasion_suitability']['requirements'][0]['disposition']=='supported_conflict'
    assert not r['feedback']['presentation']['styling_insight'] and not r['feedback']['publication']
