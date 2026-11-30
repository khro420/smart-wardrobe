"""One reviewer-only descriptor binder; exact typed requirements stay separate."""
from . import review_colour
from .contract import PATTERNS,SLEEVES,ROLL

ALIASES={'pattern':{'stripe':'striped','check':'checked'},
    'style':{'smart casual':'smart_casual'},
    'sleeve_length':{'wrist-length':'long','elbow-length':'elbow'}}
FIELDS={'primary_colour':'colours','palette_colour':'colours','pattern':'pattern','style':'style',
    'sleeve_length':'sleeve_length','sleeve_state':'sleeve_state','reference_shade':'reference_shade'}


def fact(n,g,field,refs):
    ref=refs.get(f'item{n}.{field}',{});v=g.get(field)
    actual=v.get('values') if isinstance(v,dict) else [v] if v is not None else None
    if ref.get('state')!='confirmed' or ref.get('garment_ids')!=[g['id']] or not ref.get('value'):return None
    if actual is not None:
        if isinstance(v,dict) and v.get('state')!='observed' or ref['value']!=actual:return None
    elif field not in ('sleeve_length','sleeve_state') or ref.get('origin')!='authenticated_user_inventory_confirmation':return None
    return ref['value']


def normalize(field,value):return ALIASES.get(field,{}).get(value,value)


def bind(selectors,inventory,refs,attributes=()):
    selected=[]
    for selector in selectors:
        key='category' if selector.get('category') else 'role';target=selector.get('category') or selector['role']
        attrs=[a for a in (*selector.get('reference_attributes',[]),*attributes) if not(a['attribute']=='category' and selector.get('category'))]
        fields={FIELDS.get(a['attribute'],a['attribute']) for a in attrs};display={'colours':'colour','pattern':'pattern','style':'style','sleeve_length':'sleeve length','sleeve_state':'sleeves worn','reference_shade':'shade'}
        detail=', '.join(sorted(display.get(f,f.replace('_',' ')) for f in fields)) or 'clothing type'
        if any(f not in set(FIELDS.values()) for f in fields):
            wording=', '.join(a.get('text') or a['value'].replace('_',' ') for a in attrs if a['attribute'] not in FIELDS)
            return [],'I cannot use "'+wording+'" to identify a garment from these checked details. Name the piece using a detail you can verify.'
        matches=[];uncertain=False
        for n,g in enumerate(inventory,1):
            category=fact(n,g,key,refs)
            if not category or category==['unknown']:uncertain=True;continue
            if target!='all_selected' and category!=[target]:continue
            okay=True
            for a in attrs:
                f=FIELDS[a['attribute']];v=normalize(f,a['value'])
                if f=='reference_shade':
                    colours=fact(n,g,'colours',refs)
                    if not colours:uncertain=True;okay=False;break
                    if not(v=='dark' and 'navy' in colours):okay=False
                    continue
                values=fact(n,g,f,refs)
                if not values:uncertain=True;okay=False;break
                if f=='colours':okay=okay and any(v==c or v==review_colour.family(c) for c in values)
                elif f=='pattern' and v=='patterned':okay=okay and bool(values) and all(p in PATTERNS and p!='plain' for p in values)
                else:okay=okay and v in values
            if okay:matches.append((n,g))
        if selector.get('required_count') is not None and len(matches)!=selector['required_count']:return [],'You referred to both garments, but exactly two checked pieces are not established. Identify the pieces you want to keep.'
        if uncertain or not matches or len(matches)>1 and not selector.get('explicit_group'):
            return [],'Which garment do you mean? Check its '+detail+' description; the match is missing, uncertain or not unique.'
        selected.extend(matches)
    return list({g['id']:(n,g) for n,g in selected}.values()),None
