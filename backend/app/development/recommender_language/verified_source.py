"""Pure source assembler extracted from the frozen 1.4.3 event policy.

One caller-supplied parse; no model execution. Existing event/role policies stay.
The candidate substitutes dependency-based fragments and a coverage ledger.
"""
import re,json
from app.development.mixed_wardrobe.semantic_typed_source import (NEG,SOFT,resources,semantic_model,normalize,original_span,refuse,AttributeConditions,descriptor_matches)
from .next_binding import garments
from app.development.mixed_wardrobe.semantic_dialogue_relations import occasion_links,context_details
from .framing import fallback_events,role_bindings,supplement
from .coverage import finish
from . import semantic_intent,verified_semantics

def analyze(raw,doc,evidence,*,established=None,fragments_override=None,allow_request_frames=False):
 if type(raw) is not str or not raw.strip() or len(raw)>500:refuse('semantic_invalid_input')
 if re.search(r'[0-9"\u201c\u201d]',raw) or any(ord(c)<32 and c not in '\r\n\t' for c in raw):refuse('semantic_unsupported_requirement')
 mapping=normalize(raw);text=mapping['normalized_text']
 if doc.text!=text:refuse("semantic_source_grounding")
 from . import next_actions as semantic_requested_actions
 actions=semantic_requested_actions.analyze(doc,text)
 target_text=list(text)
 for a,b in actions['mask_spans']:
  for i in range(a,b):
   if text[i] not in ',;.!?':target_text[i]=' '
 fragments=fragments_override if fragments_override is not None else garments(''.join(target_text),doc)
 hard,spans,optional,coverage,units,coarse=fragments;wishes=fragments.wishes
 coverage.extend(actions['coverage'])
 occupied=lambda t:any(s['start']<=t.idx and t.idx+len(t)<=s['end'] for s in coverage)
 free=[t for t in doc if not occupied(t)];lemmas={t.lemma_.lower() for t in free};words={t.lower_ for t in free}
 details=[]
 def mark(t,why):coverage.append(dict(start=t.idx,end=t.idx+len(t),reason=why))
 ts=lambda *ws:[t for t in free if t.lemma_.lower() in ws or t.lower_ in ws]
 plan=semantic_intent.plan(raw,doc,fragments)
 resolved=established if established is not None else verified_semantics.resolve(plan,evidence,doc)
 if resolved['plan']!=plan or resolved['evidence']!=evidence:raise ValueError('Established context source changed')
 context=resolved['context'];anchors=[doc[i] for i in plan['seed_indices']] if context!='none' else []
 _,registry,_=resources();situation=next((s for s in registry.situations if s.identifier==context),None)
 lemmas={t.lemma_.lower() for t in free};words={t.lower_ for t in free}
 studying=ts('study','revise','revision');birthday=ts('birthday');people=ts('friend','friends','mate','pal','buddy');home=[]
 observations=semantic_model._context_observations(doc,mapping)
 if context=='none' and any(o['slot']!='temporal' for o in observations):refuse('semantic_clarification_required')
 if context in ('everyday.academic_attendance','academic.presentation') and not any(o['slot']=='venue' for o in observations):
  institution=ts('university','uni','campus','college')
  if institution:
   t=institution[0];observations.append({'slot':'venue','value':'university','quote':original_span(mapping,t.idx,t.idx+len(t))['text']})
 # Normalize companion aliases only in a real companion relation, not possessor.
 for t in people:
  if (t.dep_=='pobj' and t.head.lemma_=='with' or t.dep_ in ('dobj','obj') and t.head.lemma_ in ('meet','see')) and not any(x['slot']=='companions' for x in observations):
   observations.append({'slot':'companions','value':'friends','quote':original_span(mapping,t.idx,t.idx+len(t))['text']})
 if home and context=='social.house_gathering':observations.append({'slot':'venue','value':'friend_home','quote':original_span(mapping,home[0].idx,home[0].idx+len(home[0]))['text']})
 role=resolved['role'];role_span=[resolved['role_spans'][0]['start'],resolved['role_spans'][0]['end']] if resolved.get('role_spans') else [anchors[0].idx,anchors[0].idx+len(anchors[0])] if anchors and role!='unspecified' else None
 if context=='ceremony.wedding' and any(t.lemma_=='wedding' and any(c.dep_=='poss' and c.lower_ in ('my','our') for c in t.children) for t in doc):refuse('non_guest_wedding_policy_unavailable')
 if role_span:coverage.append(dict(start=role_span[0],end=role_span[1],reason='semantic_role_bound_to_event_source'))
 formality=None;dress=None;appearance=[]
 for m in re.finditer(r'\b(?:smart casual|black tie|formal|casual)\b',text):
  if any(s['start']<=m.start() and m.end()<=s['end'] for s in coverage):continue
  tokens=[t for t in doc if m.start()<=t.idx<m.end()]
  # Adjective on a social event describes the approved event, not clothing.
  if all(t.head.lemma_ in ('outing','gathering') or t.lemma_=='casual' and t.pos_=='ADV' for t in tokens):continue
  prefix=text[max(0,m.start()-30):m.start()]
  if NEG.search(prefix):refuse('semantic_unsupported_requirement')
  value=m[0].replace(' ','_');field='dress_code' if 'dress code' in prefix else 'formality' if context!='none' else 'style'
  if field=='dress_code':
   if dress and dress!=value:refuse('semantic_clarification_required')
   dress=value
  else:
   if formality and formality!=value:refuse('semantic_clarification_required')
   formality=value
  appearance.append({'slot':field,'value':value,'start':m.start(),'end':m.end()});coverage.append({'start':m.start(),'end':m.end(),'reason':field})
 if context=='none' and formality and not words&{'outfit','clothes','clothing'}:refuse('semantic_clarification_required')
 if context=='none':
  # The B1-enabled predecessor treats neutral "formal/casual outfit" as an
  # all-present style requirement, not the contextual formality projection.
  # Keep that evidence and R-applicability contract in the direct compiler.
  gs=hard.to_dict()['groups'] if hard else []
  for item in appearance:
   if item['slot']!='style':continue
   cid=f'c{sum(len(g["conditions"]) for g in gs)+1:02d}'
   gs.append({'id':f'g{len(gs)+1:02d}','role':'all_selected','quantifier':'all_present',
              'conditions':[{'id':cid,'attribute':'style','operator':'contains_any','values':[item['value'].replace('_',' ')]}]})
   spans.append({'condition_id':cid,'source':'nlp','start':item['start'],'end':item['end'],'text':text[item['start']:item['end']]})
  hard=AttributeConditions.from_dict({'version':'attribute-conditions-1.0.0','groups':gs}) if gs else None
 # Slot spans and event vocabulary are consumed in their grammatical scope.
 for obs in observations:
  for t in doc:
   if obs['quote'].casefold().find(t.text.casefold())>=0 and t.lemma_ in ('family','friend','colleague','classmate','hotel','office','restaurant','university','uni','campus','library','cinema','cafe','city','today','tonight','tomorrow','later'):mark(t,'context_'+obs['slot'])
 if context!='none':semantic_intent.cover(resolved,doc,coverage)
 details=context_details(doc,context,anchors,coverage)
 coverage.extend(supplement(doc,context,anchors))
 # Closed grammatical/speech words are scoped to a complete recognized intent.
 if coarse and (context!='none' or hard is not None or optional is not None or len(coarse)>1):refuse('semantic_modifier_scope')
 meaningful=bool(wishes) or any(u['kind']=='outfit_request' for u in units) or bool(coarse) or hard is not None or optional is not None or context!='none' or formality is not None
 speech={'need','want','wear','recommend','suggest','give','choose','pick','help','find','outfit','clothes','clothing','please','hey','hi','go','head','have','get','attend','visit','spend','plan','intend','watch','see','meet','take','be','do','will','can','could','would','should','for','tomorrow','today','tonight','later'}
 if context=='none':speech-= {'go','head','attend','visit','spend','plan','intend','watch','see','meet','take'}
 if not meaningful:
  meaningful=bool(words&{'outfit','clothes','clothing','wear'} and lemmas&{'recommend','suggest','give','need','want','pick','choose','wear'})
 if not meaningful:refuse('semantic_clarification_required')
 for relation in occasion_links(doc,context,anchors,spans,optional):
  coverage.append({k:relation[k] for k in ('start','end','reason')});units.append(relation)
 ledger=finish(doc,coverage,speech,meaningful,allow_request_frames=allow_request_frames)

 facets=[]
 if context=='social.date' and 'dinner' in lemmas:facets.append('meal:dinner')
 if context=='social.meal' and birthday:facets.append('celebration:birthday')
 if context=='travel.journey':
  modes=lemmas&{'train','bus','flight'}
  if len(modes)>1:refuse('semantic_clarification_required')
  facets.extend('transport:'+m for m in sorted(modes))
 return {'normalization':mapping,'context':context,'event_spans':[[t.idx,t.idx+len(t)] for t in anchors],
         'role':role,'role_span':role_span,'observations':observations,'appearance':appearance,'facets':facets,
         'hard':hard.to_dict() if hard else None,'hard_spans':spans,'optional':optional,'coverage':sorted(coverage,key=lambda v:(v['start'],v['end'],v['reason'])),
         'secondary':['reunion'] if context=='social.meal' and 'reunion' in lemmas else [],'units':units,'coarse_categories':coarse,'requested_actions':actions,'context_details':details,'coverage_ledger':ledger,'wishes':wishes,'semantic_context_resolution':resolved}
