"""Reason-aware display metadata only; never licenses a recommendation policy."""
import re
from app.development.mixed_wardrobe.semantic_consolidated_source import INTERVIEW_SPECIALISTS


def specialist_interview(text):
    if not isinstance(text,str) or len(text)>500:return None
    # Use the existing specialist inventory, not new occasion aliases. Quoted,
    # conditional or competing specialist descriptions do not get a guessed label.
    if any(c in text for c in ('"','“','”')) or re.search(r'\b(if|unless|or)\b',text,re.I):return None
    kinds=set(re.findall(r'\b('+'|'.join(sorted(INTERVIEW_SPECIALISTS))+r')\s+interviews?\b',text.casefold()))
    if len(kinds)!=1:return None
    kind=next(iter(kinds))
    return dict(version='specialist-interview-clarification-1.0.0',context=kind+'_interview',
        question='Do you have specific clothing requirements or dress-code instructions for your '+kind+' interview?',
        policy_available=False,submit_complete_request=True)


def refusal(error,raw):
    value=dict(status=error.status,outcome=error.status,context_reason=error.reason,complete=False)
    if error.reason=='semantic_context_clarification':
        detail=specialist_interview(raw)
        if detail:value['clarification']=detail
    return value
