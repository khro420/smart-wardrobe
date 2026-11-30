"""Explain captured ranking evidence without asserting human fashion suitability.

No new ranking weights, suitability threshold, garment inference or dress code.
The pool is the actual post-constraint, post-continuation ranking pool.
"""
from fractions import Fraction as F
from .quality_policy import QualityRanking,outfit_key
from app.development.mixed_wardrobe.core import digest

VERSION='recommendation-evidence-assessment-1.0.0'

class AssessmentRanking(QualityRanking):
    def __init__(self,personal,optional_compare=None):
        super().__init__(personal);self.optional_compare=optional_compare

    def choose(self,scores,selected,optional,seen):
        self.scores=dict(scores)
        if optional and self.optional_compare is not None:
            state=self.optional_compare(selected,optional).state
            selected_score=scores[selected]
            def vector(s):return s.total,s.request_match.contribution,s.compatibility.contribution,s.preference.contribution
            equivalent={k:s for k,s in scores.items() if vector(s)==vector(selected_score) and self.optional_compare(k,optional).state==state}
            key,display=super().choose(equivalent,selected,None,seen)
            display.update(reason='optional_equivalent_tie_diversity',optional_state_unchanged=True)
            return key,display
        return super().choose(scores,selected,optional,seen)

def assess(decision,ranking):
    context=decision.get('context',{});status=decision['status']
    result=dict(version=VERSION,kind='unavailable',title='No supported recommendation',
        explanation='',limits=[],next_step=None,garment_ids=[],
        actual_occasion_suitability='not_independently_established',
        target=None,target_authority=None,pool=None,optional_state=None,
        source_sha256=digest({k:decision[k] for k in ('status','intent','mandatory','selected') if k in decision}))
    if status!='Selected':
        result.update(kind='required_evidence_missing' if status=='InsufficientEvidence' else 'no_required_match',
            title='Required clothing information is missing' if status=='InsufficientEvidence' else 'No outfit meeting your required conditions was found',
            explanation='A substitute that violates a required condition was not returned.',
            next_step='Review the missing clothing details or edit your request. A required condition will only change if you change it.')
        return result
    key=outfit_key(decision['selected']['key']);scores=ranking.scores;chosen=scores[key]
    result['garment_ids']=[gid for _,gid in key]
    result['explicit_outfit_rating_at_selection']=getattr(chosen.preference,'feedback',None)
    if result['explicit_outfit_rating_at_selection']=='dislike':result['limits'].append('You had disliked this exact combination at selection time. It remained the highest eligible choice; that is not evidence that your dislike was resolved.')
    objective=context.get('objective_resolution',{}).get('objective')
    unknown=context.get('coverage',{}).get('unresolved_candidates',0)
    unknown_required=decision.get('mandatory',{}).get('unknown',0)
    optional=decision.get('optional')
    if optional:
        result['optional_state']=optional['state']
        if optional['state']!='Satisfied':result['limits'].append('Your optional wish was not met.' if optional['state']=='Unsatisfied' else 'Your optional wish could not be verified from the saved facts.')
    if unknown or unknown_required:
        result['limits'].append('Some otherwise possible outfits could not be fully checked. This is not proof that no better outfit exists in your wardrobe.')
    result['limits'].append('Saved style labels and compatibility rules do not independently establish attractiveness, physical fit, comfort or dress-code compliance.')
    if not objective:
        if context:
            result.update(kind='context_requirements_only',title='Recorded context conditions checked',
                explanation='This outfit passed the recorded request conditions. A differentiated appearance judgment for the situation was not established.')
            if context.get('interview_default',{}).get('inferred'):result['limits'].append('The smart-casual interview default is a prototype convention, not a verified employer requirement.')
        else:
            required=bool(decision['intent'].get('hard_intent') or decision['intent']['request'].get('garment_categories'))
            result.update(kind='request_facts_satisfied' if required else 'ranked_combination',
                title='Matches your required clothing facts' if required else 'A ranked wardrobe combination',
                explanation='The stated required clothing conditions were preserved.' if required else 'Selected using the available garment facts and your recorded preferences. No occasion-specific suitability was established.')
        return result
    result.update(target=objective['target'],target_authority=objective['authority'])
    if context.get('selection_mode')!='best_evidenced_with_coverage_v1':
        result.update(kind='appearance_unknown',title='Not enough information to assess appearance',
            explanation='The recorded style evidence could not establish alignment with the appearance target. The returned combination is a baseline selection, not a suitability judgment.',
            next_step='Check the missing style descriptions before relying on an appearance assessment.')
        return result
    values=[s.request_match.contribution for s in scores.values()]
    maximum=max(values);selected=chosen.request_match.contribution
    exact=sum(v==1 for v in values)
    result['pool']=dict(eligible_computable=len(values),exact_target_outfits=exact,
        maximum_alignment=str(maximum),selected_alignment=str(selected),
        unresolved_appearance_candidates=unknown,unresolved_required_candidates=unknown_required)
    if selected==1:
        result.update(kind='recorded_target_match',title='Matches the recorded appearance target',
            explanation=f'The base garments have saved labels matching the {objective["target"]} target. This supports recorded-style alignment, not a verified judgment that the outfit suits the actual situation.')
    elif selected<maximum:
        peers=[(k,s) for k,s in scores.items() if s.request_match.contribution==maximum]
        other,contrast=min(peers,key=lambda pair:(-pair[1].total,pair[0]))
        drivers=[]
        if chosen.compatibility.contribution>contrast.compatibility.contribution:drivers.append('higher recorded compatibility contribution')
        if chosen.preference.contribution>contrast.preference.contribution:drivers.append('higher exact-outfit feedback contribution' if getattr(chosen.preference,'feedback',None) is not None else 'higher stored preference contribution')
        result.update(kind='ranking_tradeoff',title='A ranking trade-off, not the closest style match',
            explanation='An eligible combination has closer saved-style alignment. This result was selected under the combined ranking and tie-breaks.',
            comparison=dict(garment_ids=[gid for _,gid in other],alignment=str(maximum),total=str(contrast.total),differences=drivers),
            next_step=f'If the {objective["target"]} appearance is important, make that style an explicit requirement when editing your request.')
    else:
        result.update(kind='available_style_compromise',title='Best available compromise for the recorded target',
            explanation=f'No fully computable eligible combination has an exact base-style match to the {objective["target"]} target. This is a relative choice among the checked combinations, not proof of suitability.',
            next_step=f'Check whether the {objective["target"]} appearance is actually needed for your situation before treating this result as suitable.')
    if objective['authority']=='prototype_convention':result['limits'].insert(0,'This appearance target is a prototype default, not a dress code. Other styles may still be suitable for the real occasion.')
    return result
