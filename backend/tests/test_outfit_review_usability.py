"""Pure/disposable controls. Synthetic evidence is not fashion validation."""
from copy import deepcopy
import pytest
from app.application.outfit_review.colour_proposals import proposals
from app.application.outfit_review.review_feedback import outfit_findings
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy,mapped_colour_family
from tests.test_outfit_review_request_feedback import active,env,source,no_execution,interpreted,body,evaluate,event,clause,condition


def test_palette_adapter_preserves_every_pixel_source_and_never_confirms():
    value=dict(supporting=[dict(source_item_id='lower',extracted_palette=dict(palette=[dict(hex='#010101',percentage=.7),dict(hex='#cf1010',percentage=.3)]))])
    before=deepcopy(value);result=proposals(value)
    assert value==before
    palette=result['rows'][0]['palette']
    assert [(p['hex'],p['percentage']) for p in palette]==[('#010101',.7),('#cf1010',.3)]
    assert [p['suggested_family'] for p in palette]==['black','red']
    assert all(p['confirmed'] is False for p in palette)
    assert result['qualification']=='suggestions_only_not_primary_colour_evidence'


def test_unknown_palette_family_not_forced_into_nearest_colour():
    rules=AttributeEvidencePolicy.load().snapshot()['automatic_primary_colour_families']
    assert mapped_colour_family('#1b1919',rules) is None
    assert mapped_colour_family('invalid',rules) is None


@pytest.mark.parametrize('categories,roles',[(['top','shorts'],['upper','lower']),(['shirt','trousers'],['upper','lower']),(['dress'],['one_piece']),(['jacket','shirt','jeans'],['outerwear','upper','lower'])])
def test_generic_and_varied_combinations_produce_bound_facts_not_suitability(categories,roles):
    inventory=[];refs={}
    for n,(category,role) in enumerate(zip(categories,roles),1):
        g=dict(id=f'g{n}',category=category,role=role,colours=dict(state='unknown',values=[]),style=dict(state='unknown',values=[]),pattern=dict(state='unknown',values=[]))
        inventory.append(g)
        for f in ('category','role'):refs[f'item{n}.{f}']=dict(state='confirmed',value=[g[f]],garment_ids=[g['id']])
    value=outfit_findings(inventory,refs,[]);row=value[0]
    assert row['base_combination_recorded'] is True and row['suitability'] is None
    assert row['garment_ids']==[g['id'] for g in inventory]
    assert not any(v['kind']=='layering' for v in value)
    assert 'jersey' not in row['text']


def test_unknown_top_does_not_invent_category_colour_or_style(active,interpreted):
    value=body();value['garments'][0]['category']='top'
    for g in value['garments']:
        for f in ('colours','style','pattern'):g[f]=dict(state='unknown',values=[])
    result=evaluate(active,value)['occasion_feedback'];a=result['review_assessment']
    assert a['category_signal'] is None and a['overall_suitability'] is None
    assert a['outfit_findings'][0]['garment_ids']==['shirt1','lower2']
    # The 1.2 presentation evaluates relevant dimensions without re-listing inventory.
    occasion=next(d for d in a['appearance_evaluation']['dimensions'] if d['dimension']=='occasion')
    assert occasion['state']=='unresolved'
    assert not a['appearance_evaluation']['overall'].startswith('Yes')
    assert 'jersey' not in result['presentation']['explanation']


@pytest.mark.parametrize('context',['academic.library_study','social.cafe_meetup','social.date','everyday.shopping'])
def test_context_reuses_registry_with_complete_outfit_and_no_forced_change(active,interpreted,context):
    interpreted['occasions'][0]['interpretation']=event(context,'unspecified')
    value=body()
    for g in value['garments']:g.update(category='shirt' if g['role']=='upper' else 'trousers',style=dict(state='observed',values=['casual']))
    result=evaluate(active,value)['occasion_feedback'];a=result['review_assessment']
    assert a['context']['state']=='alignment' and a['context']['policy']['sha256']
    assert a['overall_suitability'] is None and not a['context']['venue_compliance']
    assert 'shared casual styling' in result['presentation']['explanation']
    assert 'replacement' not in result['presentation']['improvement']


def test_explicit_prohibition_keeps_priority_over_whole_outfit_observations(active,interpreted):
    interpreted['clauses']=[clause([condition('shorts',role='lower',quantifier='none',attribute='category',operator='in')])]
    result=evaluate(active,body())['occasion_feedback']
    assert result['presentation']['summary'].startswith('A stated requirement conflicts')
    assert result['review_assessment']['requirements'][0]['truth'] is False
    assert not any(s.get('replacement') for s in result['review_assessment']['suggestions'])


def test_no_cross_garment_unknown_transfer_or_automatic_mixed_style_penalty(active,interpreted):
    value=body();a,b=value['garments']
    a['style']=dict(state='observed',values=['sporty']);b['style']=dict(state='observed',values=['classic'])
    a['colours']=dict(state='observed',values=['red']);b['colours']=dict(state='uncertain',values=['blue','grey'])
    result=evaluate(active,value)['occasion_feedback']['review_assessment']
    mixed=next(f for f in result['outfit_findings'] if f['kind']=='style_relationship')
    assert mixed['aesthetic_verdict'] is None and 'intentional mix' in mixed['text']
    assert not any(f['kind']=='colour_relationship' for f in result['outfit_findings'])
    assert not any(f['kind']=='layering' for f in result['outfit_findings'])
