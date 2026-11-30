"""Reviewer-only category-free sleeve scope; exact category groups stay exact."""
from . import review_requirement_source as original,requirement_coverage as coverage
VERSION='review-exact-source-conditions-1.0.1'


def catalog(occasion,inventory):
    value=original.catalog(occasion,inventory)
    for row in value['requirements']:
        if row['role']!='upper' or not row['predicates'] or any(p['attribute']!='sleeve_length' for p in row['predicates']):continue
        row['source_identity_sha256']=row['identity_sha256']
        aliases=[i['alias'] for i in inventory['inventory']]
        row['applicable_items']=[a for a in aliases if inventory['facts'].get(a+'.role',['unknown'])[0] in ('upper','outerwear','one_piece','unknown')]
        row['scope_uncertain']=any(a+'.role' not in inventory['facts'] for a in row['applicable_items'])
        row['evidence_refs']=sorted({a+'.'+f for a in row['applicable_items'] for f in ('role','category','sleeve_length','sleeve_state') if a+'.'+f in inventory['facts']})
        row['sleeve_scope']='category_free_sleeved_garment'
        row['identity_sha256']=coverage.digest(dict(projection_version=VERSION,**{k:v for k,v in row.items() if k!='identity_sha256'}))
    value['version']=VERSION;value['sha256']=coverage.digest({k:v for k,v in value.items() if k!='sha256'})
    return value


def comparison(entry,inventory):
    truth,reason=original.comparison(entry,inventory)
    if entry.get('sleeve_scope') and truth is True:
        # Sleeve length alone does not establish exposed coverage when rolled.
        aliases=entry['applicable_items']
        lengths={v for p in entry['predicates'] for v in p['values']}
        if lengths & {'wrist-length','long'}:
            matching=[a for a in aliases if inventory['facts'].get(a+'.sleeve_length')==['long']]
            if matching and all(inventory['facts'].get(a+'.sleeve_state')==['rolled'] for a in matching):return None,'unknown_attributes'
    return truth,reason
