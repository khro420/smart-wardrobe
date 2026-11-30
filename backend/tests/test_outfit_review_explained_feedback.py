"""CPU source/presentation contracts, not independently labelled fashion quality."""
import copy,json
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from app.application.outfit_review import assessment_v131 as a,assessment_v13 as old
from tests.test_outfit_review_relational_feedback import BANK,fixture,proposal
from tests.test_outfit_review_reasoned_feedback import wardrobe,confirmed,occasion
from tests.test_outfit_review_observation import fact


def check(proof,context,out):
    schema=a.decoding_schema(proof,context);Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(out)
    return a.assess(proof,context,json.dumps(out),proof.review.original.run)


def contrast_fixture():
    value=wardrobe()
    for i,colour in zip(value['items'],('red','green','white')):i['colours']=fact(colour)
    proof=confirmed(value);return proof,occasion('Library')


@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_existing_diverse_contract_cases_keep_exact_scores_and_abstention(case):
    proof,context=fixture(case);out=proposal(proof,context,case=case)
    result=check(proof,context,out)
    legacy=old.assess(proof,context,json.dumps(out),proof.review.original.run)
    assert result['version']=='outfit-review-feedback-1.3.1'
    assert result['raw_judgments']==legacy['raw_judgments']
    for key in ('score','exact_score','weights_redistributed','version'):
        assert result['rubric'][key]==legacy['rubric'][key]
    for before,after in zip(legacy['rubric']['dimensions'],result['rubric']['dimensions']):
        assert {k:v for k,v in before.items() if k!='explanation'}=={k:v for k,v in after.items() if k!='explanation'}


def test_exposed_c04_role_only_repetition_stays_rejected_without_repair():
    value=wardrobe()
    for item,colour,category,pattern in zip(value['items'],('red','green','yellow'),('t_shirt','shorts','footwear'),('graphic','plain','plain')):
        item.update(category=category,colours=fact(colour),pattern=fact(pattern))
    proof=confirmed(value)
    context=occasion('Formal interview').model_copy(update={'context':'professional.job_interview','role':'candidate','dress_code':'formal','formality':'formal'})
    path=Path(__file__).parent/'fixtures/outfit_review_roles_rejected.v13.json';original=path.read_bytes()
    raw=json.loads(original);raw['catalog_sha256']=old.prepare(proof,context)[3]['sha256'] # Test-instance binding, no historical rewrite.
    Draft202012Validator(old.decoding_schema(proof,context)).validate(raw)
    assert list(Draft202012Validator(a.decoding_schema(proof,context)).iter_errors(raw))
    for reader in (old.assess,a.assess):
        with pytest.raises(ValueError,match='Repetition needs'):reader(proof,context,json.dumps(raw),proof.review.original.run)
    assert path.read_bytes()==original


@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_every_generated_partial_mechanism_passes_the_unchanged_semantic_predicates(case):
    proof,context=fixture(case);c=old.prepare(proof,context)[3]
    schema=a.decoding_schema(proof,context)
    for name,slot in zip(old.base.DIMENSIONS,schema['properties']['dimensions']['prefixItems']):
        branch=next(b for b in slot['anyOf'] if b['properties']['anchor']['const']=='not_assessable')
        for plan in branch['properties']['relationships'].get('anyOf',[]):
            if 'const' in plan:continue
            p=plan['prefixItems'][0]['properties']
            for mechanism in p['mechanism']['enum']:
                for goal in p['goal']['enum']:
                    r=old.Relationship.model_validate_json(json.dumps({'effect':p['effect']['enum'][0],
                        'basis':p['basis']['const'],'mechanism':mechanism,'goal':goal,'significance':'supporting'}))
                    old._validate_relation(r,name,c,context,False,len(c['inventory']))
                    assert old._render(r,name,c)


@pytest.mark.parametrize('dimension,basis,mechanism',[
    (1,['item2.colours','item3.colours'],'repetition'),
    (2,['item1.role','item1.style','item2.role','item2.style'],'repetition'),
    (3,['item1.pattern','item2.pattern'],'repetition')])
def test_partial_repetition_is_bound_to_its_actual_attributes(dimension,basis,mechanism):
    proof=confirmed(wardrobe());context=occasion('Library');out=proposal(proof,context)
    d=out['dimensions'][dimension];d.update(anchor='not_assessable',relationships=[{'effect':'cohesion','mechanism':mechanism,
        'goal':'visual_continuity','significance':'supporting','basis':basis}])
    result=check(proof,context,out)
    assert result['rubric']['dimensions'][dimension]['score'] is None
    assert 'Limited insight only' in result['rubric']['dimensions'][dimension]['explanation']
    assert result['rubric']['score'] is None


def test_strong_anchor_requires_defining_primary_without_forcing_a_score():
    proof=confirmed(wardrobe());context=occasion('Library');out=proposal(proof,context)
    out['dimensions'][1]['anchor']='strong'
    assert list(Draft202012Validator(a.decoding_schema(proof,context)).iter_errors(out))
    with pytest.raises(ValueError,match='defining'):a.assess(proof,context,json.dumps(out),proof.review.original.run)
    out['dimensions'][1]['relationships'][0]['significance']='defining'
    result=check(proof,context,out)
    assert result['rubric']['exact_score']=='315/4'
    out['dimensions'][1]['anchor']='coherent';out['dimensions'][1]['relationships'][0]['significance']='supporting'
    assert check(proof,context,out)['rubric']['exact_score']=='75'


def test_genuine_mixed_judgment_remains_distinct_visible_and_exact():
    proof,context=contrast_fixture();out=proposal(proof,context)
    out['dimensions'][1].update(anchor='mixed',relationships=[
        {'effect':'cohesion','mechanism':'balance','goal':'visual_continuity','significance':'supporting','basis':['item1.colours','item2.colours']},
        {'effect':'competition','mechanism':'balance','goal':'focal_balance','significance':'supporting','basis':['item2.colours','item3.colours']}])
    result=check(proof,context,out)
    assert result['rubric']['exact_score']=='275/4'
    assert len(result['display_relationship_groups']['colour_coordination'])==2
    assert result['strengths'] and result['potential_improvements']
    bad=copy.deepcopy(out);bad['dimensions'][1]['relationships'][1]['basis']=bad['dimensions'][1]['relationships'][0]['basis']
    with pytest.raises(ValueError,match='Repeated or contradictory'):a.assess(proof,context,json.dumps(bad),proof.review.original.run)


def test_redundant_subset_is_grouped_for_display_only_after_acceptance():
    proof=confirmed(wardrobe());context=occasion('Library');out=proposal(proof,context)
    primary=out['dimensions'][0]['relationships'][0]
    out['dimensions'][0]['relationships'].append({**primary,'basis':['item1.role','item1.style','item2.role','item2.style']})
    result=check(proof,context,out)
    original=old.assess(proof,context,json.dumps(out),proof.review.original.run)
    assert original['sections'][0]['text'].lower().count('black top')==2
    assert result['sections'][0]['text'].count('black top')==1
    assert result['display_relationship_groups']['occasion_suitability']==[[0,1]]
    assert len(result['rubric']['dimensions'][0]['relationships'])==2
    assert result['raw_judgments']==json.dumps(out)
    assert result['rubric']['exact_score']==original['rubric']['exact_score']=='75'


def test_different_mechanisms_are_not_collapsed_as_repetition():
    proof=confirmed(wardrobe());context=occasion('Library');out=proposal(proof,context)
    primary=out['dimensions'][1]['relationships'][0]
    out['dimensions'][1]['relationships']=[{**primary,'mechanism':'contrast'},
        {**primary,'mechanism':'repetition','basis':['item2.colours','item3.colours']}]
    result=check(proof,context,out)
    assert len(result['display_relationship_groups']['colour_coordination'])==2
    assert 'Repeating blue' in result['sections'][1]['text']


@pytest.mark.parametrize('role',['candidate','interviewer'])
def test_explicit_requirement_explanation_names_actual_purpose_and_role_without_new_rules(role):
    case=copy.deepcopy(next(c for c in BANK['cases'] if c['id']=='casual-formal-tension'));case['role']=role
    proof,context=fixture(case);out=proposal(proof,context,case=case)
    result=check(proof,context,out);text=result['sections'][0]['text']
    assert 'formal' in text and 'job interview' in text and role in text
    assert 'newly assumed event rule' in text and 'not verification of venue compliance' in text
    assert result['rubric']['dimensions'][0]['score']==25


def test_unknowns_cannot_become_known_or_force_redistribution():
    value=wardrobe();value['items'][0]['colours']={'state':'uncertain','values':['grey','blue']};value['items'][0]['pattern']=fact()
    proof=confirmed(value);context=occasion('Library');result=check(proof,context,proposal(proof,context))
    assert result['rubric']['score'] is None and result['rubric']['exact_score'] is None
    assert not result['rubric']['weights_redistributed']
    assert result['reasoning_catalog']['uncertain_observations']['item1.colours']['state']=='uncertain'
    assert 'item1.colours' not in result['reasoning_catalog']['facts']
    assert 'denim' not in json.dumps(result['sections'])


def test_explained_runner_is_additive_and_uses_the_same_guard(monkeypatch,tmp_path):
    from app.application.outfit_review import runtime
    proof=confirmed(wardrobe());context=occasion('Library');capture=[]
    monkeypatch.setattr(runtime.QwenExplainedAssessor,'guarded',lambda self,execute:execute(tmp_path,tmp_path/'fixture.exe'))
    def run(self,image,png,folder,exe,*,task):
        capture.append(task);return task['parse'](json.dumps(proposal(proof,context)),proof.review.original.run)
    monkeypatch.setattr(runtime.QwenObserver,'_run',run)
    result=runtime.QwenExplainedAssessor().generate(proof,context)
    assert result['version']==a.FEEDBACK_VERSION and capture[0]['text_only']
    assert runtime.QwenReasonedAssessor.assessment_module=='assessment_v12'
    assert runtime.QwenRelationalAssessor.assessment_module=='assessment_v13'
