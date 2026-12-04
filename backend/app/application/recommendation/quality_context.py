"""Additive set-valued style coverage; explicit restrictions stay authoritative."""
from dataclasses import dataclass,asdict
from fractions import Fraction as F
from app.application.recommendation.general_context_evaluator import GeneralContextEvaluator,EvaluatorSpecification
from app.application.recommendation.context_relevance_policy import ContextRelevancePolicy
from app.application.recommendation.garment_evidence_mapper import GarmentEvidenceMapper
from app.domain.value_objects.recommendation_score import ComponentScore,ScoreEvidence
from .quality_policy import POLICY_HASH
from app.development.mixed_wardrobe.fashion_policy import RULES


def relation(style,target):
    if style==target:return F(1)
    return F(3,4) if [style,target] in RULES['adjacent_styles'] or [target,style] in RULES['adjacent_styles'] else F(0)


@dataclass(frozen=True)
class QualityEvaluatorSpecification:
    original:EvaluatorSpecification
    policy_sha256:str=POLICY_HASH
    mapper_profile:str|None=None

    def construct(self):
        if type(self) is not QualityEvaluatorSpecification or self.policy_sha256!=POLICY_HASH:raise ValueError('Unregistered quality evaluator')
        if self.mapper_profile not in (None,'registered_practical_style_aliases_v1','registered_manual_style_sets_v1'):raise ValueError('Unregistered saved-style mapper')
        self.original.construct()
        return QualityContextEvaluator(self.original,self.mapper_profile)


class QualityContextEvaluator(GeneralContextEvaluator):
    def __init__(self,original,mapper_profile=None):
        super().__init__(specification=original)
        if mapper_profile not in (None,'registered_practical_style_aliases_v1','registered_manual_style_sets_v1'):raise ValueError('Unregistered saved-style mapper')
        self.quality_specification=QualityEvaluatorSpecification(original,mapper_profile=mapper_profile)
        if mapper_profile is not None:
            from .practical_evidence import practical_mapper
            self.mapper=self.legacy.mapper=self.resolver.mapper=practical_mapper()
        # Each generator/verifier constructs its own evaluator. Resolve the
        # immutable request policy once per evaluator, never across passes.
        self._quality_objective_request=None
        self._quality_objective=None

    def _objective_for(self,request):
        if self._quality_objective_request != request:
            self._quality_objective=ContextRelevancePolicy.load(bundle_id=request.context.bundle_id).resolve(request).objective
            self._quality_objective_request=request
        return self._quality_objective

    def summary(self,request):
        result=super().summary(request)
        result['quality_policy_sha256']=POLICY_HASH
        result['legacy_evidence_contract']=result.get('evidence_contract')
        result['evidence_contract']='qualified_style_set_quality_v1'
        objective=self._objective_for(request)
        if objective is not None and request.context.dress_code.state!='Known' and request.context.formality.state!='Known' and request.formality is None:
            old=result.get('policy_note')
            note='No dress code was supplied. The recorded appearance target guides ranking; it does not exclude other qualified known styles or establish event compliance.'
            result['legacy_policy_note']=old
            result['assumptions']=[note if value==old else value for value in result['assumptions']]
            result['policy_note']=None if note in result['assumptions'] else note
        if request.context.situation.value=='activity.sports_exercise':
            result['limits_note']='Based on recorded sporty appearance only. Breathability, stretch, moisture-wicking, comfort, safety, protection and sport-specific performance have not been verified.'
            result['policy_note']='Only recorded sporty style can establish this provisional exercise appearance suggestion.'
            return result
        result['limits_note']='Recorded style labels are provisional appearance evidence. An implicit appearance target ranks known styles rather than imposing an unstated clothing requirement. Explicit restrictions remain mandatory; an external dress code is not verified.'
        return result

    def member_condition(self,garment,request,field):
        original=super().member_condition(garment,request,field)
        if original[0]!='Unknown' or original[1] not in ('insufficient_saved_style','uncovered_saved_style'):return original
        plan=self.plan(request)
        # A primary style proxy cannot discharge a separate contextual binding.
        if plan.secondary:return original
        sports=request.context.situation.value=='activity.sports_exercise'
        if sports and self.quality_specification.mapper_profile!='registered_manual_style_sets_v1':return original
        if plan.binding.evidence_contract!='saved_singleton_style_provisional_v1':return original
        style=self.mapper.classify(garment).style;source=garment.saved_attribute_evidence
        if style.state!='Known' or not style.values or garment.contextual_suitability.review_state=='Malformed' or source.state!='Absent' and not source.current(garment):return original
        allowed=tuple(plan.predicate.value)
        exact=bool(set(style.values)&set(allowed))
        if sports and not exact:return original
        # Explicit codes/formality require actual matching recorded labels.
        inferred=self.inferred_interview_default(request)
        explicit=request.context.dress_code.state=='Known' or request.context.formality.state=='Known' or request.formality is not None and not inferred
        objective=self._objective_for(request)
        implicit=not explicit and field=='occasion' and objective is not None
        # The inferred appearance objective ranks a known style; it is not an
        # unstated mandatory style ban. Exact/adjacent/other earn 1/3/4/0 in R.
        # Explicit denies, requirements and unqualified evidence never reach it.
        if exact or implicit:return 'Pass','saved_style_set_match' if exact else 'implicit_appearance_ranking_only',POLICY_HASH
        return original

    def explain(self,candidate,request):
        result=super().explain(candidate,request)
        result['quality_policy_sha256']=POLICY_HASH
        for member in result['members']:
            for condition in member['conditions']:
                if condition['rule']==POLICY_HASH:
                    condition['legacy_binding_results']=condition.pop('binding_results',[])
                    condition['binding_results']=[{'state':condition['state'],'basis':condition['basis'],'rule':POLICY_HASH}]
        return result


class QualityAlignmentFacts:
    def __init__(self,garments,objective,*,independent=False,mapper=None):
        self.objective=objective;self.rows={};self.independent=independent
        mapper=mapper or GarmentEvidenceMapper()
        for garment in garments:
            style=mapper.classify(garment).style;source=garment.saved_attribute_evidence
            valid=(style.state=='Known' and bool(style.values) and garment.contextual_suitability.state!='Malformed' and garment.contextual_suitability.review_state!='Malformed' and (source.state=='Absent' or source.current(garment)))
            value=None
            if valid and objective:
                if independent:
                    values=[]
                    for label in style.values:
                        values.append(F(1) if label==objective.target else F(3,4) if any(set(pair)=={label,objective.target} for pair in RULES['adjacent_styles']) else F(0))
                    value=sorted(values)[-1]
                else:value=max(relation(label,objective.target) for label in style.values)
            self.rows[garment.garment_id]=(garment,value)

    def component(self,verified):
        values=[self.rows[m.garment.garment_id][1] for m in verified.candidate.members if m.role!='outerwear']
        known=sum(v is not None for v in values)
        if known!=len(values):return ComponentScore(ScoreEvidence('relative_style_alignment',None,'Unknown',known,len(values),(POLICY_HASH,)))
        return ComponentScore(ScoreEvidence('relative_style_alignment',sum(values,F())/len(values),'Available',known,len(values),(POLICY_HASH,)))
