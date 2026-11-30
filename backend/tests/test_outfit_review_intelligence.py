"""Development appearance conventions, not independent fashion accuracy labels."""
from copy import deepcopy
import pytest
from app.application.outfit_review import colour_naming,appearance_evaluation
from app.application.outfit_review.colour_proposals import proposals
from tests.test_outfit_review_request_feedback import active,env,source,no_execution,interpreted,body,evaluate,event,clause,condition


@pytest.mark.parametrize('hex_value,expected',[('#000000','black'),('#151518','black'),('#251d1e','black'),('#3f3839','grey'),
    ('#5b0b11','red'),('#932128','red'),('#440309','red'),('#cccccc','grey'),('#f5f5f5','white'),
    ('#000080','navy'),('#a52a2a','brown'),('#008000','green'),('#110607','black')])
def test_reviewer_shade_names_and_existing_anchors(hex_value,expected):
    result=colour_naming.name(hex_value)
    assert result['suggested_family']==expected and result['confirmed'] is False
    assert result['policy_sha256']==colour_naming.POLICY_SHA256


@pytest.mark.parametrize('hex_value',[None,'bad','#2b2729','#eeeeee'])
def test_invalid_and_boundary_shades_abstain(hex_value):
    result=colour_naming.name(hex_value)
    assert result['suggested_family'] is None and result['confirmed'] is False


def test_no_palette_dropping_or_reclassification_of_raw_capture():
    source=dict(supporting=[dict(source_item_id='lower',extracted_palette=dict(palette=[dict(hex='#151518',percentage=.7913),dict(hex='#2b2729',percentage=.1643)]))])
    before=deepcopy(source);result=proposals(source);palette=result['rows'][0]['palette']
    assert source==before and len(palette)==2
    assert palette[0]['suggested_family']=='black'
    assert palette[1]['suggested_family'] is None and palette[1]['alternatives']==['black','grey']
    assert [(p['hex'],p['percentage']) for p in palette]==[('#151518',.7913),('#2b2729',.1643)]


def styled_data(style='sporty',pattern='patterned'):
    value=body();upper,lower=value['garments']
    upper.update(style=dict(state='observed',values=[style]),pattern=dict(state='observed',values=[pattern]),colours=dict(state='observed',values=['grey','black','red']))
    lower.update(style=dict(state='observed',values=[style]),pattern=dict(state='observed',values=['plain']),colours=dict(state='observed',values=['black']))
    return value


def assessment(active,value):
    result=evaluate(active,value)['occasion_feedback']
    return result,result['review_assessment']['appearance_evaluation']


def test_complete_sporty_outfit_earns_qualified_positive_not_only_jersey_cue(active,interpreted):
    value=styled_data();value['garments'][0]['category']='top'
    result,analysis=assessment(active,value)
    assert analysis['overall'].startswith('Yes')
    dims={d['dimension']:d for d in analysis['dimensions']}
    assert all(dims[d]['state']=='positive' for d in ('occasion','colour','style','pattern'))
    assert dims['occasion']['evidence_refs']==['item1.category','item1.role','item1.style','item2.category','item2.role','item2.style']
    assert 'quieter counterpart' in dims['pattern']['text']
    assert 'No major appearance change' in result['presentation']['improvement']
    assert analysis['scores'] is None and result['review_assessment']['overall_suitability'] is None
    assert not analysis['advice']


def test_formal_athletic_contrast_is_explained_without_physical_performance_claim(active,interpreted):
    result,analysis=assessment(active,styled_data('formal'))
    occasion=next(d for d in analysis['dimensions'] if d['dimension']=='occasion')
    assert occasion['state']=='tension' and 'formal rather than athletic' in occasion['text']
    assert 'mismatch' in analysis['overall'] and analysis['advice'][0]['verified_alternative'] is False
    assert all(word not in result['presentation']['explanation'].lower() for word in ('sweat','grip','injury','absorbent'))


@pytest.mark.parametrize('context',['everyday.shopping','social.cafe_meetup','social.date','academic.library_study'])
def test_existing_context_registry_is_reused_for_casual_appearance(active,interpreted,context):
    interpreted['occasions'][0]['interpretation']=event(context,'unspecified')
    result,analysis=assessment(active,styled_data('casual'))
    occasion=next(d for d in analysis['dimensions'] if d['dimension']=='occasion')
    assert occasion['state']=='positive' and occasion['source_policy']['sha256']
    assert occasion['rule']=='existing_context_guideline'
    assert analysis['overall'].startswith('Yes')


def test_hard_conflict_has_priority_over_positive_appearance(active,interpreted):
    interpreted['clauses']=[clause([condition('shorts',role='lower',quantifier='none',attribute='category',operator='in')])]
    result,analysis=assessment(active,styled_data())
    assert 'requirement conflicts' in analysis['overall']
    requirement=next(d for d in analysis['dimensions'] if d['dimension']=='requirements')
    assert requirement['state']=='tension' and requirement['garment_ids']==['lower2']
    assert requirement['evidence_refs']==['item2.category','item2.role']
    assert 'No major' not in analysis['improvement']


def test_material_unknown_is_preserved_even_when_all_appearance_criteria_positive(active,interpreted):
    interpreted['clauses']=[clause([condition('cotton',attribute='material')])]
    result,analysis=assessment(active,styled_data())
    assert 'clarification' in analysis['overall']
    assert result['review_assessment']['requirements'][0]['truth'] is None
    assert 'garment label' in analysis['improvement']


def test_optional_unknown_does_not_block_positive_occasion_or_become_required(active,interpreted):
    interpreted['clauses']=[clause([],dict(role='upper',quantifier='exists',predicates=[dict(attribute='material',operator='contains_any',values=['cotton'])]))]
    _,analysis=assessment(active,styled_data())
    assert analysis['overall'].startswith('Yes')
    assert next(d for d in analysis['dimensions'] if d['dimension']=='requirements')['optional'] is True


def test_unknown_styles_do_not_gain_positive_sports_assessment_from_category_alone(active,interpreted):
    result,analysis=assessment(active,body())
    assert next(d for d in analysis['dimensions'] if d['dimension']=='occasion')['state']=='unresolved'
    assert not analysis['overall'].startswith('Yes')
    assert not any(d['dimension']=='style' for d in analysis['dimensions'])


def test_colour_only_question_shows_relevant_dimension_and_no_missing_footwear_nag(active,interpreted):
    interpreted['occasions']=[];interpreted['intents']=[dict(kind='colour_coordination',covered=True)]
    value=styled_data();value['occasion']='';value['occasion_review']['occasion_text']=''
    _,analysis=assessment(active,value)
    assert [d['dimension'] for d in analysis['dimensions']]==['colour']
    assert 'Footwear' not in str(analysis['limitations'])


def test_multiple_patterns_need_scale_not_automatic_clash_or_forced_replacement(active,interpreted):
    interpreted['intents']=[dict(kind='improvement',covered=True)]
    value=styled_data();value['garments'][1]['pattern']=dict(state='observed',values=['checked'])
    _,analysis=assessment(active,value)
    pattern=next(d for d in analysis['dimensions'] if d['dimension']=='pattern')
    assert pattern['state']=='unresolved' and 'scale and placement' in pattern['text']
    advice=next(a for a in analysis['advice'] if a['dimension']=='pattern')
    assert advice['hypothetical'] and not advice['verified_alternative'] and 'If you want' in advice['text']


def test_nonadjacent_styles_are_mixed_not_automatic_failure(active,interpreted):
    value=styled_data('formal');value['garments'][1]['style']=dict(state='observed',values=['sporty'])
    _,analysis=assessment(active,value)
    style=next(d for d in analysis['dimensions'] if d['dimension']=='style')
    assert style['state']=='mixed' and not any(a['dimension']=='style' for a in analysis['advice'])


def test_unresolved_source_prevents_full_positive_but_keeps_supported_findings(active,interpreted):
    interpreted['unresolved']=[dict(source=dict(field='goal'),reason='Different supported event meanings')]
    _,analysis=assessment(active,styled_data())
    assert 'clarification' in analysis['overall']
    assert any(d['dimension']=='colour' and d['state']=='positive' for d in analysis['dimensions'])


def test_foreign_category_reference_cannot_establish_positive_occasion():
    # Pure counterexample: a confirmed label belonging to another member is not evidence.
    value=styled_data();inventory=value['garments'];refs={}
    for n,g in enumerate(inventory,1):
        for field in ('role','category','colours','style','pattern'):
            refs[f'item{n}.{field}']=dict(state='confirmed',garment_ids=[g['id']],value=g[field]['values'] if isinstance(g[field],dict) else [g[field]])
    refs['item2.category']['garment_ids']=['wrong-member']
    review=dict(request=dict(intents=[dict(kind='occasion_appearance',covered=True)],occasions=[dict(interpretation=event())],unresolved=[]),requirements=[],context=None)
    result=appearance_evaluation.evaluate(review,inventory,refs,value)
    assert next(d for d in result['dimensions'] if d['dimension']=='occasion')['state']=='unresolved'


def test_satisfied_hard_formality_is_not_overridden_by_sports_heuristic(active,interpreted):
    interpreted['clauses']=[clause([condition('formal')])]
    _,analysis=assessment(active,styled_data('formal'))
    assert next(d for d in analysis['dimensions'] if d['dimension']=='requirements')['state']=='positive'
    assert 'explicit clothing requirement takes priority' in analysis['improvement']
    assert not any(a['dimension']=='occasion' for a in analysis['advice'])


@pytest.mark.parametrize('colours,state',[(['red','blue'],'mixed'),(['red','orange'],'positive'),(['red','green'],'positive'),(['teal','pink'],'unresolved')])
def test_existing_hue_relationships_are_qualitative_not_absolute_clashes(active,interpreted,colours,state):
    interpreted['occasions']=[];interpreted['intents']=[dict(kind='colour_coordination',covered=True)]
    value=styled_data()
    for g,c in zip(value['garments'],colours):g['colours']=dict(state='observed',values=[c])
    _,analysis=assessment(active,value);dimension=next(d for d in analysis['dimensions'] if d['dimension']=='colour')
    assert dimension['state']==state and analysis['scores'] is None
    if state=='mixed':assert 'not proof of a clash' in dimension['text']


def test_smart_casual_and_classic_are_related_styles_not_an_arbitrary_penalty(active,interpreted):
    value=styled_data('classic');value['garments'][1]['style']=dict(state='observed',values=['smart_casual'])
    _,analysis=assessment(active,value);style=next(d for d in analysis['dimensions'] if d['dimension']=='style')
    assert style['state']=='positive' and 'coherent' in style['text']


def test_one_piece_can_meet_explicit_formal_style_without_inventing_pattern_or_colour(active,interpreted):
    interpreted['occasions']=[];interpreted['clauses']=[clause([condition('formal')])]
    value=styled_data('formal');value['garments']=value['garments'][:1]
    value['garments'][0].update(category='dress',role='one_piece')
    _,analysis=assessment(active,value)
    assert 'meet your stated clothing requirement' in analysis['overall']
    assert not any(d['dimension'] in ('colour','style','pattern') for d in analysis['dimensions'])


def test_no_wedding_dress_code_inferred_from_sporty_outfit(active,interpreted):
    interpreted['occasions'][0]['interpretation']=event('review.ceremonial_activity','guest')
    _,analysis=assessment(active,styled_data())
    assert next(d for d in analysis['dimensions'] if d['dimension']=='occasion')['state']=='unresolved'
    assert not analysis['overall'].startswith('Yes')
    assert not any('formal' in a['text'] for a in analysis['advice'])


def test_known_contrasting_footwear_style_is_not_ignored_in_whole_outfit(active,interpreted):
    value=styled_data();shoe=deepcopy(value['garments'][1]);shoe.update(id='shoe3',category='footwear',role='footwear',style=dict(state='observed',values=['formal']))
    value['garments'].append(shoe)
    _,analysis=assessment(active,value)
    occasion=next(d for d in analysis['dimensions'] if d['dimension']=='occasion')
    assert occasion['state']=='mixed' and occasion['garment_ids']==['shirt1','lower2','shoe3']
    assert not analysis['overall'].startswith('Yes')


def test_supported_occasion_judgment_does_not_require_every_optional_dimension(active,interpreted):
    value=styled_data()
    for g in value['garments']:
        g['colours']=dict(state='unknown',values=[]);g['pattern']=dict(state='unknown',values=[])
    _,analysis=assessment(active,value)
    assert analysis['overall'].startswith('Yes')
    assert {d['dimension'] for d in analysis['dimensions']}=={'occasion','style'}
