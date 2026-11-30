"""Bounded named-pattern observations using the existing pattern convention."""
from itertools import combinations
from .contract import PATTERNS
from .review_reference import fact
from .review_feedback_v141 import join,name,plural
from . import review_colour
from .requirement_coverage import digest
from app.development.mixed_wardrobe.fashion_policy import policy,POLICY_SHA256

VERSION='review-confirmed-patterns-1.0.0'
POLICY=dict(version=VERSION,shared_policy_sha256=POLICY_SHA256,patterns=sorted(PATTERNS),
    shared_pattern_convention=policy()['pattern_rule'],
    conventions=['plain_counterpart','repeated_pattern','different_patterns_can_be_intentional','conditional_simplification'],
    unmeasured=['scale','density','placement','prominence'],human_validated=False)
POLICY_SHA=digest(POLICY)


def evaluate(inventory,refs):
    known=[(n,g,fact(n,g,'pattern',refs)) for n,g in enumerate(inventory,1) if fact(n,g,'pattern',refs) and set(fact(n,g,'pattern',refs))<=PATTERNS]
    missing=[g for n,g in enumerate(inventory,1) if not fact(n,g,'pattern',refs)]
    plain=[(n,g,p) for n,g,p in known if p==['plain']];patterned=[(n,g,p) for n,g,p in known if p!=['plain']]
    labels=lambda rows:join('your '+join(p)+' '+name(g) for n,g,p in rows)
    relation='insufficient';state='unresolved'
    if not known:text='The pattern of '+join('your '+name(g) for g in missing)+' is not confirmed. Leave anything you cannot check Unknown.'
    elif len(inventory)==1:
        relation='single_piece';state='positive';text=labels(known).capitalize()+(' are' if plural(known[0][1]) else ' is')+' the only selected piece. Its pattern is known, but there is no cross-garment pattern combination to compare.'
    elif len(known)<2:text='Only the pattern of '+labels(known)+' is confirmed. Check '+join('your '+name(g) for g in missing)+' if you want their pattern relationship assessed.'
    elif not patterned:
        relation='simple';state='positive';text='The plain pieces keep the pattern combination simple, without competing prints.'
    elif plain and len(patterned)==1:
        relation='plain_counterpart';state='positive';text=labels(plain).capitalize()+(' give ' if len(plain)>1 or plural(plain[0][1]) else ' gives ')+labels(patterned)+' a plain counterpart. This keeps the pattern mix simpler than combining several patterned pieces.'
    elif len({tuple(p) for n,g,p in patterned})==1 and all(p!=['patterned'] for n,g,p in patterned):
        relation='repeated';state='positive';text=labels(patterned).capitalize()+' repeat the same pattern type. Repetition can connect the pieces, although it does not establish that their pattern sizes match.'
    else:
        relation='potentially_busy';state='mixed';text=labels(patterned).capitalize()+' combine different patterns. That can create a busier look; mixing patterns can also be intentional, so a clash is not established.'
    if len(patterned)>=2:
        text+=' Pattern size, density and placement have not been checked.'
    # Recorded garment palettes can link pieces; never assign a hue to a
    # particular stripe, check or print component from unordered names.
    colour_rows={r['garment_id']:r for r in review_colour.project(inventory,refs)};colour_links=[]
    for (n,g,p),(m,h,q) in combinations(patterned,2):
        a,b=colour_rows[g['id']],colour_rows[h['id']]
        if not(a['confirmed'] and b['confirmed']):continue
        shared=set(a['confirmed_names']) & set(b['confirmed_names'])
        families={tuple(v) for v in a['semantic_family_groups'] if len(v)==1}&{tuple(v) for v in b['semantic_family_groups'] if len(v)==1}
        if shared:
            note='The shared '+join(sorted(shared))+' in your '+name(g)+' and '+name(h)+' provides a colour link between them.'
        elif families:
            note='Related '+join(v[0] for v in sorted(families))+'-family colours in your '+name(g)+' and '+name(h)+' can provide a colour link.'
        else:continue
        text+=' '+note+' Their placement within the prints is not recorded.'
        colour_links.append(dict(garment_ids=[g['id'],h['id']],evidence_refs=[f'item{n}.colours',f'item{m}.colours'],shared_names=sorted(shared),shared_families=[list(v) for v in sorted(families)],pattern_component_colours=None))
    if missing and known:text+=' The pattern of '+join('your '+name(g) for g in missing)+' remains Unknown; this finding covers only the checked pieces.'
    return dict(dimension='pattern',state=state,text=text,garment_ids=[g['id'] for n,g,p in known],
        evidence_refs=[f'item{n}.pattern' for n,g,p in known]+[r for l in colour_links for r in l['evidence_refs']],
        rule='confirmed_pattern_relationship',relation=relation,complete=len(known)==len(inventory),
        patterned_ids=[g['id'] for n,g,p in patterned],colour_links=colour_links,source_policy_sha256=POLICY_SHA,
        shared_policy_sha256=POLICY_SHA256,scale=None,density=None,placement=None,display=True)
