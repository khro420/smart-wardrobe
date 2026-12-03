"""Diagnose an unresolved reference; never silently choose another garment."""
from . import review_reference as original
from .review_feedback_v141 import name,join


def diagnose(selectors,inventory,refs,attributes=()):
    selected,error=original.bind(selectors,inventory,refs,attributes)
    if not error:return selected,None,None
    for selector in selectors:
        # Diagnose the failed member of a multi-member reference, not an earlier
        # member that independently binds correctly.
        if original.bind([selector],inventory,refs,attributes)[1] is None:continue
        if selector.get('required_count') is not None:return [],error,dict(issue='required_count',evidence_refs=[])
        key='category' if selector.get('category') else 'role';target=selector.get('category') or selector['role']
        attrs=[a for a in (*selector.get('reference_attributes',[]),*attributes) if not(a['attribute']=='category' and selector.get('category'))]
        if any(a['attribute'] not in original.FIELDS for a in attrs):return [],error,dict(issue='unsupported_descriptor',evidence_refs=[])
        rows=list(enumerate(inventory,1));exact=[];unknown=[]
        for n,g in rows:
            value=original.fact(n,g,key,refs)
            if not value or value==['unknown']:unknown.append((n,g))
            elif target=='all_selected' or value==[target]:exact.append((n,g))
        wanted_colours=[a['value'] for a in attrs if original.FIELDS[a['attribute']]=='colours']
        def attributes_match(n,g,descriptors=None):
            # Reuse the original descriptor semantics (including patterned and
            # shade), with a single member and its original qualified refs.
            local={k.replace(f'item{n}.','item1.',1):v for k,v in refs.items() if k.startswith(f'item{n}.')}
            _,problem=original.bind([dict(role=g['role'],category=g['category'],reference_attributes=attrs if descriptors is None else descriptors)], [g],local)
            return problem is None
        matching=[(n,g) for n,g in exact if attributes_match(n,g)]
        def detail(issue,text,rows,fields=('category','colours')):
            return [],text,dict(issue=issue,requested_category=selector.get('category'),garment_ids=[g['id'] for n,g in rows],evidence_refs=[f'item{n}.{f}' for n,g in rows for f in fields if original.fact(n,g,f,refs)])
        if len(matching)>1 and not selector.get('explicit_group'):
            return detail('multiple_matches','More than one confirmed garment matches that clothing type and description. Which one do you mean?',matching)
        if not exact:
            generic=[(n,g) for n,g in rows if original.fact(n,g,'category',refs)==['top'] and selector.get('role')=='upper']
            if generic or unknown:
                text='The clothing type is not confirmed precisely enough to identify '+str(target).replace('_','-')+'. '
                if generic:text+='A generic Top does not establish Shirt or T-shirt. '
                return detail('unknown_category',text+'Check the clothing type; keep Unknown if you cannot confirm it.',generic or unknown,('category',))
            alternatives=[(n,g) for n,g in rows if original.fact(n,g,'role',refs)==[selector.get('role')] and original.fact(n,g,'category',refs) and attributes_match(n,g)]
            if len(alternatives)==1:
                n,g=alternatives[0];colours=original.fact(n,g,'colours',refs) if wanted_colours else []
                label=(join(colours)+' ' if colours else '')+name(g);requested=(join(wanted_colours)+' ' if wanted_colours else '')+str(target).replace('_','-').replace('t-shirt','T-shirt')
                return detail('category_mismatch','The outfit contains a confirmed '+label+', but no confirmed '+requested+'. Did you mean the '+name(g)+'?',alternatives)
            return detail('missing_garment','No confirmed '+str(target).replace('_','-')+' matches that reference in this outfit. Check which garment you want assessed.',alternatives,('category',))
        missing_colours=[(n,g) for n,g in exact if wanted_colours and not original.fact(n,g,'colours',refs)]
        if missing_colours:
            return detail('unknown_colour','The clothing type is confirmed, but its colour is Unknown or uncertain. Confirm the colour if you can; otherwise leave it Unknown.',missing_colours,('category',))
        colour_descriptors=[a for a in attrs if original.FIELDS[a['attribute']]=='colours']
        if wanted_colours and not any(attributes_match(n,g,colour_descriptors) for n,g in exact):
            colours=sorted({v for n,g in exact for v in original.fact(n,g,'colours',refs) or []})
            return detail('colour_mismatch','The confirmed '+str(target).replace('_','-')+' colour is '+join(colours)+', rather than '+join(wanted_colours)+'. Please check which garment you mean.',exact)
        return detail('unresolved_attributes',error,exact)
    return [],error,dict(issue='unresolved_reference',evidence_refs=[])
