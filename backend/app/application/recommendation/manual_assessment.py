"""Explain the actual shared-policy style match without changing ranking."""
from .selection_assessment import AssessmentRanking as PreviousRanking, assess as previous_assess
from .shared_occasion_policy import appearance

VERSION = 'recommendation-evidence-assessment-1.0.1'


class AssessmentRanking(PreviousRanking):
    pass


def assess(decision, ranking):
    result = previous_assess(decision, ranking)
    result['version'] = VERSION
    if decision['status'] != 'Selected':
        return result
    context = decision.get('context', {})
    summary = context.get('summary', {})
    frame = summary.get('context', {})
    role = frame.get('role', {}).get('values', [])
    situation = summary.get('situation')
    rule = appearance(situation, role[0] if role else 'unspecified', summary.get('dress_code')) if situation else None
    if not rule:
        return result
    result['assumptions'] = (["Ordinary guest attendance is assumed; you did not state a guest role."]
                             if rule['assumed_role'] else [])
    if result['kind'] != 'context_requirements_only':
        return result
    selected = context.get('selected_evidence', {}).get('members', [])
    base_ids = {gid for role, gid in decision['selected']['key'] if role != 'outerwear'}
    members = [m for m in selected if m['garment_id'] in base_ids]
    if (len(members) == len(base_ids) and members
            and all(m['observed_styles']['state'] == 'Known'
                    and rule['target'] in m['observed_styles']['values']
                    and all(c['state'] == 'Pass' for c in m['conditions']) for m in members)):
        result.update(kind='recorded_target_match', title='Matches the recorded appearance target',
                      target=rule['target'], target_authority='prototype_convention',
                      explanation='The main pieces have saved style labels matching the '+rule['target']+
                      ' appearance convention. This is a recorded-style match, not verified dress-code compliance.')
    return result
