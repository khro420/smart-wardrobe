"""Same source projections, with an explicitly bound Reviewer-purpose fragment."""
from .semantic_context_scope import *
from .semantic_context_scope import views as previous_views

def views(doc,text,coverage,*,feature='assistant',query_source=None):
 result,reason=previous_views(doc,text,coverage)
 if result or feature!='reviewer':return result,reason
 from .semantic_requested_actions import subjects
 if any(subjects(s.root) for s in doc.sents):return [],reason
 from .semantic_frames import refuse
 if any(t.is_quote or t.dep_=='neg' or t.lower_ in ('not','no','if','unless','might','maybe','perhaps','either','or') for t in doc):return [],'nonasserted_activity'
 if any(context_actor(t) is False for t in doc if t.pos_=='VERB'):return [],'other_participant_activity'
 covered=lambda t:any(s['reason'] not in ('event_anchor','negated_event','negated_event_operator') and s['start']<=t.idx and t.idx+len(t)<=s['end'] for s in coverage)
 tokens=[t for t in doc if not covered(t) and not t.is_punct and not t.is_space]
 # Only source-bound event/appearance-purpose fragments reach this entry. No
 # generated English, role substitution or clothing-condition deletion.
 from .semantic_model import GARMENTS
 if any(t.lemma_ in GARMENTS for t in tokens):return [],'unbound_clothing_in_activity'
 content=[t for t in tokens if t.pos_ in ('NOUN','PROPN','VERB','ADJ')]
 if len(content)<2:return [],'insufficient_activity_content'
 ids=sorted(t.i for t in tokens);chars=[' ']*len(text)
 for t in tokens:chars[t.idx:t.idx+len(t)]=text[t.idx:t.idx+len(t)]
 result=[dict(kind='reviewer_source_purpose',premise=' '.join(''.join(chars).split()),token_indices=ids,source_spans=[[t.idx,t.idx+len(t)] for t in tokens])]
 if query_source is not None:
  from .semantic_typed_source import normalize
  original=query_source['text'];a,b=query_source['activity_start'],query_source['activity_end']
  if original[a:b].casefold()!=text.casefold():raise ValueError('Reviewer question/activity binding changed')
  result.insert(0,dict(kind='complete_reviewer_query',premise=normalize(original)['normalized_text'],token_indices=ids,source_spans=[[t.idx,t.idx+len(t)] for t in tokens],premise_origin='original_reviewer_component',premise_source_spans=[[0,len(original)]],query_source=query_source))
 return result,'source_bound_reviewer_purpose'
