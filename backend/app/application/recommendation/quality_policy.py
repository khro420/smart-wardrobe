"""Versioned wardrobe ranking decisions; no model predictions or dress codes.

Raw missing evidence remains raw missing evidence. Neutral decision references
are explicit conventions, not earned fashion/preference observations.
"""
from dataclasses import dataclass,field,asdict,replace
from fractions import Fraction as F
from collections import Counter
import hashlib,json
from app.domain.value_objects.recommendation_score import ComponentScore,ScoreEvidence,RecommendationScore
from app.development.mixed_wardrobe.fashion import FashionFacts
from app.development.mixed_wardrobe.fashion_policy import RULES as ORIGINAL_RULES,POLICY_SHA256 as ORIGINAL_HASH
from app.application.recommendation.compatibility_decision_policy import CompatibilityDecisionPolicy

PROFILE='registered_wardrobe_quality_v1'
VERSION='registered-wardrobe-quality-1.0.0'
SCORE_PROFILE='wardrobe_quality_scoring_v1'
POLICY_VERSION='wardrobe-quality-decisions-1.0.0'
RULES={'version':POLICY_VERSION,'original_fashion_policy':ORIGINAL_HASH,
    'weights':['3/5','1/5','1/5'],'no_pair_reference':'1/2',
    'preference_sources':'explicit exact-complete-outfit judgment takes precedence; otherwise unchanged stored preferences; neutral only if neither source is available',
    'no_feedback_reference':'1/2','feedback_values':{'like':'1','dislike':'0'},
    'context_style':'implicit appearance ranks rather than bans qualified known styles; max exact=1 / existing adjacent=3/4 / other known=0; explicit restrictions unchanged',
    'diversity':'highest TOTAL score ties only; least exposed base then garments then R/C/P and stable identity',
    'alternatives':'exclude complete outfits; mandatory conditions unchanged; no inferred appearance floor',
    'human_fashion_validation':'NOT_ESTABLISHED'}
POLICY_HASH=hashlib.sha256(json.dumps(RULES,sort_keys=True,separators=(',',':')).encode()).hexdigest()


@dataclass(frozen=True,kw_only=True)
class FeedbackPreference(ComponentScore):
    feedback:str|None
    decision_version:str=field(default='exact-outfit-preference-decision-1.0.0',init=False)

    def __post_init__(self):
        super().__post_init__()
        if self.feedback not in (None,'like','dislike'):raise ValueError('Invalid explicit outfit feedback')

    @property
    def contribution(self):
        if self.feedback is not None:return F(int(self.feedback=='like'))
        if self.summary.state in ('NoPreferences','NoSupportedPreferences','NotApplicable'):return F(1,2)
        return super().contribution


def outfit_key(key):return tuple(tuple(x) for x in key)
def base_key(key):return tuple(tuple(x) for x in key if x[0]!='outerwear')


class QualityFashion(FashionFacts):
    def apply(self,key,score):
        raw=self.component(key)
        if raw.summary.state=='NotApplicable':
            # Reuse the existing independently checked no-pair decision adapter.
            empty=ComponentScore(ScoreEvidence('compatibility',None,'NotApplicable'),
                tuple(ScoreEvidence(n,None,'NotApplicable') for n in ('colour_coordination','style_consistency')))
            raw=CompatibilityDecisionPolicy.load().apply(empty,'dress')
        return RecommendationScore(score.request_match,raw,score.preference,
            F(3,5)*score.request_match.contribution+F(1,5)*raw.contribution+F(1,5)*score.preference.contribution,
            SCORE_PROFILE,POLICY_VERSION,(F(3,5),F(1,5),F(1,5)))

    @staticmethod
    def retag(score):return replace(score,profile_name=SCORE_PROFILE,policy_version=POLICY_VERSION)

    def describe(self,key):
        result=super().describe(key)
        no_pair=self.component(key).summary.state=='NotApplicable'
        result.update(profile=SCORE_PROFILE,policy_version=POLICY_VERSION,policy_sha256=POLICY_HASH,
            original_policy_sha256=ORIGINAL_HASH,
            decision={'basis':'NoPairReference' if no_pair else 'ObservedLowerBound',
                'value':'1/2' if no_pair else result['compatibility']['value'],
                'note':'A neutral ranking reference, not a measured dress rating.' if no_pair else 'Unknown active attributes receive no earned contribution.'})
        return result


class QualityRanking:
    def __init__(self,personal):self.personal=personal

    @staticmethod
    def seen_key(key):return outfit_key(key)

    def preference(self,key,raw):
        vote=next((r['verdict'] for r in self.personal['feedback'] if outfit_key(r['outfit'])==outfit_key(key)),None)
        return FeedbackPreference(raw.summary,raw.details,feedback=vote)

    def finalize(self,key,score):
        p=self.preference(key,score.preference)
        return replace(score,preference=p,total=F(3,5)*score.request_match.contribution+F(1,5)*score.compatibility.contribution+F(1,5)*p.contribution)

    def choose(self,scores,selected,optional,seen):
        if optional:return selected,{'profile':PROFILE,'applied':False,'reason':'optional_policy_preserved','eligible_ties':0}
        ties=[k for k,s in scores.items() if s.total==scores[selected].total]
        exposure=[r['outfit'] for r in self.personal['recent']]+list(seen)
        base=Counter(base_key(key) for key in exposure)
        garments=Counter(g for key in exposure for _,g in key)
        def order(key):
            s=scores[key]
            return (base[base_key(key)],sum(garments[g] for _,g in key),-s.request_match.contribution,-s.compatibility.contribution,-s.preference.contribution,key)
        chosen=min(ties,key=order)
        return chosen,{'profile':PROFILE,'applied':chosen!=selected,'reason':'highest_total_tie_diversity','eligible_ties':len(ties),
            'policy_sha256':POLICY_HASH,'scores_unchanged':True,'history_window':len(self.personal['recent']),'lineage_exposure':len(seen)}


def score_from_data(data):
    """Strict v1 reader, additive to all previous score readers."""
    from app.application.recommendation.decision_score_codec import component,evidence,fraction,score_from_json
    from app.domain.value_objects.compatibility_decision import DecisionCompatibilityComponent
    if set(data)!={'request_match','compatibility','preference','total','profile_name','policy_version','weights'} or data['policy_version']!=POLICY_VERSION:raise ValueError('Invalid quality score envelope')
    if data['profile_name']!=SCORE_PROFILE or tuple(fraction(x) for x in data['weights'])!=(F(3,5),F(1,5),F(1,5)):raise ValueError('Invalid quality score identity/weights')
    c=data['compatibility']
    if 'decision' in c:
        # The frozen old codec independently validates every no-pair invariant.
        old=CompatibilityDecisionPolicy.load()
        bridge=dict(data,profile_name=old.name,policy_version=old.version,preference={'summary':data['preference']['summary'],'details':data['preference']['details']})
        # Recompute only the bridge envelope: its P intentionally lacks v1's
        # separate feedback decision. The supplied v1 total is checked below.
        r=component(data['request_match']);p=component(bridge['preference'])
        bridge['total']={'numerator':(F(3,5)*r.contribution+F(1,5)*F(1,2)+F(1,5)*p.contribution).numerator,'denominator':(F(3,5)*r.contribution+F(1,5)*F(1,2)+F(1,5)*p.contribution).denominator}
        compatibility=score_from_json(json.dumps(bridge)).compatibility
        if not isinstance(compatibility,DecisionCompatibilityComponent) or compatibility.decision.basis!='NoPairReference':raise ValueError('Invalid no-pair convention')
    else:
        from app.development.mixed_wardrobe.fashion_contract import PROFILE as OLD_PROFILE,POLICY_VERSION as OLD_VERSION
        bridge=dict(data,profile_name=OLD_PROFILE,policy_version=OLD_VERSION,preference={'summary':data['preference']['summary'],'details':data['preference']['details']})
        r=component(data['request_match']);p=component(bridge['preference']);raw=component(c)
        total=F(3,5)*r.contribution+F(1,5)*raw.contribution+F(1,5)*p.contribution
        bridge['total']={'numerator':total.numerator,'denominator':total.denominator}
        compatibility=score_from_json(json.dumps(bridge)).compatibility
    p=data['preference']
    if set(p)!={'summary','details','feedback','decision_version'} or p['decision_version']!='exact-outfit-preference-decision-1.0.0':raise ValueError('Invalid feedback decision')
    preference=FeedbackPreference(evidence(p['summary']),tuple(evidence(x) for x in p['details']),feedback=p['feedback'])
    return RecommendationScore(component(data['request_match']),compatibility,preference,fraction(data['total']),SCORE_PROFILE,POLICY_VERSION,(F(3,5),F(1,5),F(1,5)))
