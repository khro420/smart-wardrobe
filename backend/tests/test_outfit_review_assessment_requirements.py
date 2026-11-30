"""Reviewer-only exact-category controls; no NLP or recognition execution."""
from copy import deepcopy
from types import SimpleNamespace
import json

import pytest
from app.application.outfit_review import review_requirements as policy, requirement_coverage as old
from tests.test_outfit_review_request_feedback import (
    active, env, source, no_execution, interpreted, body, evaluate, clause, condition,
)


def inventory(rows):
    c = dict(inventory=[], facts={}, references={}, confirmation_sha256='d'*64)
    for n, (category, role, style) in enumerate(rows, 1):
        alias = f'item{n}'; gid = f'g{n}'
        c['inventory'].append(dict(alias=alias, id=gid, label=category))
        for field, value in dict(category=category, role=role, style=style).items():
            values = [] if value == 'unknown' else [value]
            c['references'][alias+'.'+field] = dict(state='confirmed' if values else 'unknown', value=values, garment_ids=[gid])
            if values:c['facts'][alias+'.'+field] = values
    return c


def project(c, *, values=('shorts',), role='lower', quantifier='exists', extra=(), request=None, optional=False):
    predicates = [dict(attribute='category', operator='in', values=list(values)), *extra]
    group = dict(role=role, quantifier=quantifier, conditions=predicates)
    document = dict(source=dict(start=0, end=4, text='test'), request=request or {},
                    hard_intent=None if optional else dict(conditions=dict(groups=[group])),
                    optional=dict(role=role, quantifier=quantifier, predicates=predicates) if optional else None)
    occasion = SimpleNamespace(original_text='test', dress_code=None, formality=None,
                               interpretation_sha256='a'*64, requirements=(json.dumps(document),))
    return policy.catalog(occasion, c), occasion


@pytest.mark.parametrize('categories,q,expected', [
    (['shorts'],'exists',True), (['shorts'],'none',False), (['shorts'],'all_present',True),
    (['trousers'],'exists',False), (['trousers'],'none',True), (['trousers'],'all_present',False),
    (['shorts','trousers'],'exists',True), (['shorts','trousers'],'none',False), (['shorts','trousers'],'all_present',False),
    (['unknown'],'exists',None), (['unknown'],'none',None), (['unknown'],'all_present',None),
    (['shorts','unknown'],'exists',True), (['shorts','unknown'],'none',False), (['shorts','unknown'],'all_present',None),
    (['trousers','unknown'],'exists',None), (['trousers','unknown'],'none',None),
    ([], 'exists',False), ([], 'none',True), ([], 'all_present',None),
])
def test_exact_quantifiers_and_three_valued_evidence(categories,q,expected):
    c=inventory([(category,'lower','casual') for category in categories])
    catalog,_=project(c,quantifier=q);row=catalog['requirements'][0]
    assert policy.comparison(row,c)[0] is expected
    assert row['quantifier']==q


@pytest.mark.parametrize('mutation', ['uncertain','unconfirmed','alternative','foreign_id','unmapped','unknown_role'])
def test_untrusted_categories_do_not_establish_a_match_or_prohibition(mutation):
    c=inventory([('shorts','lower','casual')]);ref=c['references']['item1.category']
    if mutation in ('uncertain','unconfirmed'):ref['state']=mutation
    elif mutation=='alternative':ref['value']=c['facts']['item1.category']=['shorts','skirt']
    elif mutation=='foreign_id':ref['garment_ids']=['other-garment']
    elif mutation=='unmapped':ref['value']=c['facts']['item1.category']=['unregistered-category']
    else:del c['facts']['item1.role']
    catalog,_=project(c,quantifier='none')
    assert policy.comparison(catalog['requirements'][0],c)==(None,'unknown_attributes')


@pytest.mark.parametrize('values', [('skirt','shorts'),('trousers','skirt')])
def test_category_or_is_same_predicate_alternatives(values):
    c=inventory([('shorts','lower','casual')]);catalog,_=project(c,values=values)
    row=catalog['requirements'][0]
    assert row['predicates'][0]['values']==list(values)
    assert policy.comparison(row,c)[0] is ('shorts' in values)


@pytest.mark.parametrize('values', [('long_sleeve_top','short_sleeve_top'),('shorts','invented'),('jeans',)])
def test_no_taxonomy_broadening_or_guessing(values):
    c=inventory([('shorts','lower','casual')]);catalog,_=project(c,values=values)
    assert policy.comparison(catalog['requirements'][0],c)==(None,'unsupported_criteria')


def test_scope_same_member_and_negation_not_cross_garment():
    c=inventory([('shorts','lower','casual'),('trousers','lower','sporty')])
    style=dict(attribute='style',operator='contains_any',values=['sporty'])
    for q,expected in [('exists',False),('none',True),('all_present',False)]:
        catalog,_=project(c,role='all_selected',quantifier=q,extra=[style])
        assert policy.comparison(catalog['requirements'][0],c)[0] is expected
    catalog,_=project(c,role='upper',quantifier='none')
    assert catalog['requirements'][0]['applicable_items']==[]
    assert policy.comparison(catalog['requirements'][0],c)[0] is True


def test_matching_category_does_not_supply_cotton_or_primary_colour():
    c=inventory([('shorts','lower','sporty')])
    for attribute,operator,value in [('material','contains_any','cotton'),('primary_colour','in','black')]:
        catalog,_=project(c,extra=[dict(attribute=attribute,operator=operator,values=[value])])
        row=catalog['requirements'][0]
        assert policy.comparison(row,c)==(None,'unsupported_criteria')
        assert row['evidence_refs']==['item1.category','item1.role']


@pytest.mark.parametrize('metadata,remaining', [
    ({'intent':'outfit_recommendation'},0),
    ({'intent':'outfit_recommendation','waterproof':True},1),
    ({'intent':'purchase'},1),
    ({'unknown_requirement':'waterproof'},1),
])
def test_only_exact_internal_annotation_is_excluded_and_original_identity_retained(metadata,remaining):
    c=inventory([('shorts','lower','sporty')]);before=deepcopy(c)
    catalog,occasion=project(c,request=metadata)
    original=old.catalog(occasion,c)
    assert len(catalog['requirements'])==1+remaining
    assert catalog['interpretation_sha256']==occasion.interpretation_sha256
    assert catalog['source_catalog_sha256']==original['sha256'] and c==before
    assert old.catalog(occasion,c)==original
    assert catalog['requirements'][0]['source_identity_sha256']==original['requirements'][0]['identity_sha256']
    if metadata.get('intent')=='outfit_recommendation':
        assert catalog['non_requirement_metadata'][0]['value']=={'intent':'outfit_recommendation'}
    if remaining:assert policy.comparison(catalog['requirements'][-1],c)==(None,'unsupported_criteria')


def test_http_category_prohibition_conflicts_with_confirmed_shorts_and_persists(active,interpreted):
    document=clause([condition('shorts',role='lower',quantifier='none',attribute='category',operator='in')])
    document['document']['request']={'intent':'outfit_recommendation'}
    interpreted['clauses']=[document];before=deepcopy(interpreted)
    value=body();result=evaluate(active,value)
    actual=result['occasion_feedback']['review_assessment'];row,=actual['requirements']
    assert row['truth'] is False and row['evidence_refs']==['item2.category','item2.role']
    assert actual['request']['clauses'][0]['document']==document['document'] and interpreted==before
    assert actual['requirement_projections'][0]['non_requirement_metadata']
    assert result['occasion_feedback']['presentation']['summary'].startswith('A stated requirement conflicts')
    assert 'shorts' in result['occasion_feedback']['presentation']['explanation']
    assert evaluate(active,value)==result
    assert 'supported_conflict' in str(active[0].get('/api/v1/outfit-reviews/clothes/history').json())


def test_http_optional_category_conflict_is_not_mandatory(active,interpreted):
    optional=dict(role='lower',quantifier='exists',predicates=[dict(attribute='category',operator='in',values=['trousers'])])
    interpreted['clauses']=[clause([],optional)]
    result=evaluate(active,body())['occasion_feedback'];row,=result['review_assessment']['requirements']
    assert row['truth'] is False and row['optional'] is True
    assert not result['presentation']['summary'].startswith('A stated requirement conflicts')
    assert not any(s['kind']=='requirement_check' for s in result['review_assessment']['suggestions'])


def test_formal_alignment_has_no_phantom_metadata_requirement(active,interpreted):
    document=clause([condition('formal')]);document['document']['request']={'intent':'outfit_recommendation'}
    interpreted['clauses']=[document];value=body()
    for g in value['garments']:g['style']=dict(state='observed',values=['formal'])
    result=evaluate(active,value)['occasion_feedback'];row,=result['review_assessment']['requirements']
    assert row['truth'] is True and row['reason'] is None
    assert not any(s['kind']=='clarify_request' for s in result['review_assessment']['suggestions'])
    assert not any('cannot be established' in s for s in result['presentation']['uncertainties'])


def test_occasion_encoded_conditions_use_same_projection_without_mutating_event(active,interpreted):
    encoded=dict(source=dict(start=0,end=len('Playing a sport'),text='Playing a sport'),
                 request={'intent':'outfit_recommendation','unsupported_requirement':'waterproof'},
                 hard_intent=dict(conditions=dict(groups=[condition('shorts',role='lower',quantifier='none',attribute='category',operator='in')])))
    interpreted['occasions'][0]['interpretation']['requirements']=[json.dumps(encoded)]
    interpreted['occasions'][0]['interpretation'].pop('activity_class')
    before=deepcopy(interpreted)
    value=body();value['occasion']='Playing a sport';value['occasion_review']['occasion_text']=value['occasion']
    result=evaluate(active,value)['occasion_feedback']['review_assessment']
    assert interpreted==before
    assert len(result['requirements'])==2
    assert result['requirements'][0]['truth'] is False
    assert result['requirements'][1]['truth'] is None
    assert result['requirements'][1]['typed']=={'unsupported_requirement':'waterproof'}
    assert result['request']['occasions'][0]['interpretation']['requirements']==[json.dumps(encoded)]


def test_empty_separate_occasion_only_allowed_for_versioned_full_request(active,interpreted):
    interpreted['occasions']=[]
    interpreted['intents']=[dict(kind='colour_coordination',covered=True)]
    value=body();value['occasion']='';value['occasion_review']['occasion_text']=''
    result=evaluate(active,value)['occasion_feedback']
    assert result['review_assessment']['request']['sources']['occasion']==''
    assert result['review_assessment']['context'] is None and result['review_assessment']['category_signal'] is None
    client,_,_,photo,_,_=active
    value.pop('review_request_version')
    response=client.post(f'/api/v1/outfit-reviews/clothes/photos/{photo}/evaluate',json=value)
    assert response.status_code==422
