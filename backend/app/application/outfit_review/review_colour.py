"""Named-colour adapter for confirmed review palettes, never ranking evidence.

Reuses the pinned fashion policy's neutrals, hue ring and pair convention. The
additional UI-name descriptions below are explicit reviewer-only conventions;
they are not retroactively claimed to exist in the shared closed ontology.
No hex, primary channel, coverage, intensity or finish is inferred from a name.
"""
from itertools import combinations,product
from .contract import COLOURS
from .review_feedback_v14 import _known
from .review_feedback_v141 import join,name
from .requirement_coverage import digest
from app.development.mixed_wardrobe.fashion_policy import policy,pair_value,POLICY_SHA256

VERSION='review-confirmed-colour-names-1.0.0'
# Operational naming conventions only. Teal/khaki retain more than one possible
# hue family; this is not a claim that the physical garment has several colours.
FAMILIES={**{v:(v,) for v in ('black','white','grey','blue','green','brown','beige','red','orange','yellow','purple')},
    'navy':('blue',),'olive':('green',),'tan':('brown',),'pink':('red',),
    'teal':('blue','green'),'khaki':('brown','green','yellow'),'silver':('grey',),'gold':('yellow',),
    'multicoloured':()}
NEUTRAL_NAMES=set(policy()['neutral_colours']) & set(COLOURS) | {'tan','khaki','silver'}
EARTH={'olive','green','brown','tan','khaki','beige'}
POLICY=dict(version=VERSION,shared_policy_sha256=POLICY_SHA256,shared_neutrals=policy()['neutral_colours'],
    hue_ring=policy()['hue_ring'],families=FAMILIES,additional_neutral_names=['tan','khaki','silver'],
    basis='Reviewer-only qualitative interpretation of existing selectable names, owner-authorized colour-correction scope',
    certainty='confirmed_names_only; family projection is conventional, not a measured hue or primary channel',
    overlapping_labels='collapse within-member semantic families only; physical colour count remains unknown',
    human_validated=False,changes_recommender=False)
POLICY_SHA=digest(POLICY)


def family(value):
    values=FAMILIES.get(value,())
    return values[0] if len(values)==1 else value


def project(inventory,refs):
    rows=[]
    for n,g in enumerate(inventory,1):
        confirmed=_known(n,g,'colours',refs) and bool(g['colours']['values'])
        names=list(g['colours']['values']) if confirmed else []
        unknown=[v for v in names if v not in FAMILIES or v=='multicoloured']
        groups=[]
        for v in names:
            if v in unknown:continue
            values=FAMILIES[v]
            # Olive + green is one semantic family. Raw values are preserved.
            if values not in groups:groups.append(values)
        rows.append(dict(garment_id=g['id'],label=name(g),evidence_ref=f'item{n}.colours',
            confirmed=bool(confirmed),confirmed_names=names,semantic_family_groups=[list(v) for v in groups],
            unrepresented_names=unknown,neutral=bool(names) and not unknown and all(v in NEUTRAL_NAMES for v in names),
            primary_colour=None,coverage=None,brightness=None,saturation=None,physical_colour_count=None))
    return rows


def evaluate(inventory,refs):
    rows=project(inventory,refs);usable=[r for r in rows if r['confirmed'] and not r['unrepresented_names']]
    missing=[r for r in rows if not r['confirmed']];unmapped=[r for r in rows if r['unrepresented_names']]
    ids=[r['garment_id'] for r in usable];evidence=[r['evidence_ref'] for r in usable]
    complete=len(usable)==len(rows);pairs=[]
    for left,right in combinations(usable,2):
        for a,b in product(left['semantic_family_groups'],right['semantic_family_groups']):
            # Neutral treatment comes from the shared convention, augmented
            # only by explicit existing-UI neutral-name conventions above.
            relation='neutral' if left['neutral'] or right['neutral'] else None
            distances=[]
            if relation is None:
                for x,y in product(a,b):
                    score=pair_value('colour',x,y)
                    if x==y:distances.append('same')
                    elif x in policy()['hue_ring'] and y in policy()['hue_ring']:
                        ring=policy()['hue_ring'];d=min((ring.index(x)-ring.index(y))%len(ring),(ring.index(y)-ring.index(x))%len(ring))
                        distances.append('analogous' if d==1 else 'complementary' if d==3 else 'contrast')
                    elif score is not None:distances.append('neutral')
                    else:distances.append('unrepresented')
                relation=distances[0] if len(set(distances))==1 else 'uncertain_family'
            pairs.append(dict(garment_ids=[left['garment_id'],right['garment_id']],families=[a,b],relation=relation))
    names=join(v for r in usable for v in r['confirmed_names'])
    names=names[0].upper()+names[1:] if names else ''
    relation='insufficient';state='unresolved'
    if len(usable)<2:
        details=[]
        for r in missing:details.append('The colours of your '+r['label']+' are not confirmed. Leave them Unknown if you cannot check them.')
        for r in unmapped:details.append('Your '+r['label']+' is recorded as '+join(r['unrepresented_names'])+'. Named colour details are needed for a hue comparison; that label does not establish its component colours.')
        text=' '.join(details) or 'Only one garment is selected, so there is no second garment colour to compare.'
    else:
        all_names={v for r in usable for v in r['confirmed_names']}
        accents={FAMILIES[v] for r in usable for v in r['confirmed_names'] if v not in NEUTRAL_NAMES}
        relations={p['relation'] for p in pairs}
        if all_names<=EARTH and any(r['neutral'] for r in usable) and any(not r['neutral'] for r in usable):
            neutral_names=join(v for r in usable if r['neutral'] for v in r['confirmed_names'])
            accent_names=join(dict.fromkeys(v for r in usable if not r['neutral'] for group in r['semantic_family_groups'] for v in group))
            relation='earthy';state='positive';text=names+' can create a coordinated earthy combination. The '+accent_names+' family pairs with '+neutral_names+' as a neutral base, giving an earthy direction.'
        elif all(r['neutral'] for r in usable):
            relation='neutral_base';state='positive';text=names+' form a restrained neutral base. Neutral colours can work together without competing hue families.'
        elif len(accents)==1 and any(r['neutral'] for r in usable):
            relation='neutral_accent';state='positive';text=names+' can work together: the neutral pieces give the colour family a simple counterpart.'
        elif len(accents)>2:
            relation='potentially_busy';state='mixed';text=names+' introduce several colour families. That can look busy if they compete for attention; repetition or a neutral piece is an optional way to simplify it.'
        elif relations<= {'same','neutral'}:
            relation='related';state='positive';text=names+' repeat or share related colour families across the pieces. This gives colour continuity without proving that the outfit will suit every taste.'
        elif 'uncertain_family' in relations or 'unrepresented' in relations:
            relation='limited_hue';text=names+' are confirmed, but these names allow more than one hue relationship. I can describe the palette without deciding that it clashes.'
        elif relations<= {'analogous','same','neutral'}:
            relation='analogous';state='positive';text=names+' use neighbouring families on the existing hue ring. They can give a related colour direction.'
        elif 'complementary' in relations:
            relation='intentional_contrast';state='mixed';text=names+' include complementary families on the existing hue ring. They create a contrasting colour direction that can be intentional, rather than automatically clashing.'
        else:
            relation='stronger_contrast';state='mixed';text=names+' use different, non-neighbouring hue families. This can make a more contrasting palette; it is not proof of a clash.'
        if not complete:
            text+=' This comparison covers the pieces whose named colours are confirmed.'
            for r in missing:text+=' The colours of your '+r['label']+' remain unconfirmed.'
            for r in unmapped:text+=' Your '+r['label']+' is '+join(r['unrepresented_names'])+'; its component hues remain unspecified.'
    overlaps=[r for r in usable if len(r['confirmed_names'])>len(r['semantic_family_groups'])]
    if overlaps:text+=' '+join('Olive and green on your '+r['label']+' are overlapping green-family labels' if set(r['confirmed_names'])=={'olive','green'} else 'Related labels on your '+r['label']+' overlap at family level' for r in overlaps)+', so they have not been counted as separate accent families.'
    repeats=sorted({v for r in usable for v in r['confirmed_names'] if sum(v in other['confirmed_names'] for other in usable)>1})
    if repeats and len(usable)>=2:text+=' Repeated '+join(repeats)+' links the pieces at the colour-name level.'
    return dict(dimension='colour',state=state,text=text,garment_ids=ids,evidence_refs=evidence,
        rule='confirmed_named_palette_adapter',relation=relation,complete=complete,projection=rows,pair_relationships=pairs,
        source_policy_sha256=POLICY_SHA,shared_policy_sha256=POLICY_SHA256,primary_colour_inferred=False,display=True)
