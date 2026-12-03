"""Small relevance extension; C/P, optional promotion and diversity unchanged."""
from fractions import Fraction as F
from . import manual_assessment as parent,occasion_garment_preferences as policy
from app.domain.value_objects.recommendation_score import ComponentScore,ScoreEvidence
VERSION='recommendation-evidence-assessment-1.1.0'


class AssessmentRanking(parent.AssessmentRanking):
    def relevance(self,verified,original,rows,data):
        from app.development.mixed_wardrobe.core import fact
        activity=data['semantic_metadata'].get('activity_context')
        groups=(data.get('hard_intent') or {}).get('conditions',{}).get('groups',[])
        disabled=policy.suppressed(groups,bool(data.get('optional')))
        rules=policy.defaults(activity,disabled);byid={r.snapshot.garment_id:r for r in rows};observations=[]
        for member in verified.candidate.members:
            if member.role not in rules:continue
            row=byid[member.garment.garment_id]
            category=fact(row,'category','category_preference','in')
            sleeve=fact(row,'sleeve_length','category_preference','in') if 'sleeve_length' in rules[member.role] else None
            c=category.values[0] if category.state=='Known' and len(category.values)==1 else None
            s=sleeve.values if sleeve is not None and sleeve.state=='Known' else None
            observations.append(dict(garment_id=row.snapshot.garment_id,role=member.role,category=c,
                sleeve_length=list(s) if s is not None else None,matched=policy.match(c,s,rules[member.role]),
                category_source=category.source,sleeve_source=sleeve.source if sleeve else None))
        key=verified.candidate.key
        if not hasattr(self,'category_evidence'):self.category_evidence={}
        value=policy.relevance(original.contribution,observations)
        self.category_evidence[key]=dict(activity=activity,disabled_roles=disabled,observations=observations,
            applied=bool(observations),original_style=str(original.contribution),relevance=str(value),policy_sha256=policy.HASH)
        if not observations:return original
        earned=F(sum(r['matched'] is True for r in observations),len(observations))
        return ComponentScore(ScoreEvidence('occasion_style_and_category',value,'Available',len(observations),len(observations),(policy.HASH,)),
            (original.summary,ScoreEvidence('soft_category_earned_match',earned,'Available',sum(r['matched'] is not None for r in observations),len(observations),(policy.HASH,))))


def assess(decision,ranking):
    value=parent.assess(decision,ranking);value['version']=VERSION
    if decision['status']!='Selected':return value
    key=tuple(tuple(x) for x in decision['selected']['key']);evidence=getattr(ranking,'category_evidence',{}).get(key)
    if evidence and value.get('pool'):
        base=[F(e['original_style']) for k,e in ranking.category_evidence.items() if k in ranking.scores]
        value['pool'].update(exact_target_outfits=sum(v==1 for v in base),maximum_alignment=str(max(base)),selected_alignment=evidence['original_style'])
    if not evidence or not evidence['applied']:return value
    if F(evidence['original_style'])==1 and value['kind'] in ('available_style_compromise','ranking_tradeoff','appearance_unknown'):
        value.update(kind='recorded_target_match',title='Matches the recorded appearance target',
                     explanation='The confirmed main pieces match the sporty appearance target. The activity category default is a separate soft preference.')
    value['category_preference']=evidence;activity=evidence['activity']['subtype']
    # The existing expandable pool is explicitly labelled a style comparison.
    # Keep its style-only meaning after adding a category term to total R.
    lower=next((r for r in evidence['observations'] if r['role']=='lower'),None)
    if lower:
        value['category_explanation']=('Shorts were preferred for recreational '+activity+'.' if lower['matched'] else
            'Shorts are a preferred option for this activity, but this combination ranked highest among your eligible outfits. Trousers remain an allowed alternative.')
    value['limits'].append(policy.policy()['limits'])
    return value
