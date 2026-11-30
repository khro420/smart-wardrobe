"""Explicit local candidate preview over authenticated registered wardrobe facts.

Stable dispatch/history are untouched. Sessions are short-lived, owner-bound
and read-only with respect to application data. No caller supplies an inventory,
interpretation, model observation or selected outfit.
"""
from copy import deepcopy
from types import SimpleNamespace
import os,time,threading
from uuid import uuid4
from fastapi import HTTPException
from app.development.recommender_language import meaning,meaning_dialogue,soft_selection
from app.development.mixed_wardrobe import core,context_selection,semantic_model
from . import registered_recommendations_v2 as stable
from .selection_assessment import AssessmentRanking,assess
from .quality_policy import QualityFashion

ENV='SMART_WARDROBE_RECOMMENDER_CANDIDATE_ENABLED'
VERSION='registered-candidate-preview-1.0.0'
TTL=1200
LOCK=threading.Lock()
SESSIONS={}

def enabled():return os.getenv(ENV,'false').casefold()=='true'

def capabilities():
 return dict(enabled=enabled(),version=VERSION,interpreter=meaning.VERSION,identity=meaning.identity(),
             stable_default_unchanged=True,history_writes=False,ttl_seconds=TTL,max_turns=10,
             cpu_only=True,preload_ram_gib=8,runtime_ram_gib=2)

def observe(raw):
 """Existing cached CPU models, once per explicit natural-language message."""
 from app.application.nlp.compositional_input_v1 import normalize
 from app.domain.value_objects.attribute_conditions import digest
 import torch
 syntax,tokenizer,model=semantic_model.load()
 doc=syntax(normalize(raw)['normalized_text'])
 inputs=tokenizer([doc.text]*len(semantic_model.CONTEXTS),list(semantic_model.CONTEXTS.values()),padding=True,truncation=False,return_tensors='pt')
 if inputs['input_ids'].shape[1]>256:raise HTTPException(422,'Please shorten the request; no text was truncated.')
 with torch.inference_mode():probs=model(**inputs).logits.cpu().softmax(-1).tolist()
 evidence=dict(source_sha256=digest(raw),normalized_sha256=digest(doc.text),premise=doc.text,
               model_identity=semantic_model.identity(),context_probabilities=dict(zip(semantic_model.CONTEXTS,probs)))
 evidence['identity_sha256']=digest(evidence)
 return doc,evidence

def _capture(owner,wearer):
 store=stable.RegisteredStore()
 with store.connection() as c:
  c.execute('BEGIN')
  catalog=store.capture(c,owner,wearer)
  personal=store.capture_personal(c,owner,wearer,stable.VERSION)
 return catalog,personal

def _present(catalog,document,wearer,result,personal,independent):
 """Render only the independently checked soft winner using existing scoring.

 The selector and all weights remain unchanged. This presentation pass asks
 the same kernel to describe that verified winner, not to invent a new rank.
 """
 winner=result['selection']['selected']
 if not winner:
  decision=dict(status=result['hard_status'],intent=document,mandatory=result['mandatory'])
  return dict(status=result['hard_status'],items=[],assessment=assess(decision,SimpleNamespace(scores={})))
 key=tuple(map(tuple,winner))
 class SelectedRanking(AssessmentRanking):
  def choose(self,scores,selected,optional,seen):
   self.scores=dict(scores)
   if key not in scores:raise ValueError('Candidate winner is outside the eligible pool')
   return key,dict(profile='wardrobe_quality_scoring_v1',applied=key!=selected,reason='independently_verified_candidate_wishes',eligible_ties=1)
 ranking=SelectedRanking(personal)
 hard=deepcopy(document);hard['optional']=None
 select=context_selection.select if document['request'].get('context') else core.select
 decision=select(catalog,document['normalization']['original_text'],wearer,_interpret=lambda _:hard,
                 _fashion=QualityFashion,_quality=ranking,independent=independent,seen=tuple(tuple(map(tuple,k)) for k in result['seen']))
 if tuple(map(tuple,decision['selected']['key']))!=key:raise ValueError('Candidate display mismatch')
 wish_states=[w['state'] for w in result['selection']['wishes']]
 decision['optional']=dict(state='Unverifiable' if 'Unverifiable' in wish_states else 'Unsatisfied' if 'Unsatisfied' in wish_states else 'Satisfied') if wish_states else None
 # The existing assessment keeps appearance compromise separate from proven
 # occasion suitability. It does not manufacture a fashion confidence score.
 return dict(status='Selected',items=decision['items'],assessment=assess(decision,ranking),
             fashion=decision.get('fashion'),context=decision.get('context'),
             wishes=[dict(state=w['state']) for w in result['selection']['wishes']])

def submit(owner,wearer,body):
 if not enabled():raise HTTPException(404,'Candidate testing is disabled.')
 if not LOCK.acquire(blocking=False):raise HTTPException(409,'Another candidate request is being checked. Wait for it to finish.')
 try:
  now=time.monotonic()
  for ident in list(SESSIONS):
   if SESSIONS[ident]['expires']<=now:del SESSIONS[ident]
  # Authentication has already run. Check owner/profile on every call, even a
  # replay or expired session; random IDs never constitute authorization.
  store=stable.RegisteredStore()
  with store.connection() as c:store.require_owner(c,owner,wearer)
  sid=body.get('session_id');action=body['action'];raw=body.get('request_text') or ''
  state=SESSIONS.get(sid) if sid else None
  if sid and (state is None or state['owner']!=owner or state['wearer']!=wearer):raise HTTPException(410,'Candidate conversation is unavailable or expired. Start a new candidate conversation.')
  fingerprint=core.digest(dict(owner=owner,wearer=wearer,action=action,raw=raw,revision=body.get('revision'),context=body.get('context')))
  catalog,personal=_capture(owner,wearer)
  if state and (catalog!=state['catalog'] or personal!=state['personal']):raise HTTPException(409,'The wardrobe or preferences changed. Start a new candidate conversation so all facts are checked again.')
  if state and body['submission_key'] in state['receipts']:
   prior=state['receipts'][body['submission_key']]
   if prior['fingerprint']!=fingerprint:raise HTTPException(409,'This submission key belongs to a different request.')
   return deepcopy(prior['response'])
  if not sid:
   if action!='start':raise HTTPException(422,'Start a candidate conversation first.')
   matches=[s for s in SESSIONS.values() if s['owner']==owner and s['wearer']==wearer and body['submission_key'] in s['receipts']]
   if matches:
    if matches[0]['catalog']!=catalog or matches[0]['personal']!=personal:raise HTTPException(409,'The wardrobe or preferences changed. Start a new candidate conversation.')
    prior=matches[0]['receipts'][body['submission_key']]
    if prior['fingerprint']!=fingerprint:raise HTTPException(409,'This submission key belongs to a different request.')
    return deepcopy(prior['response'])
   if len(SESSIONS)>=16 or sum(s['owner']==owner for s in SESSIONS.values())>=4:raise HTTPException(429,'Close or let an earlier candidate conversation expire before starting another.')
  elif action=='start':raise HTTPException(422,'A new conversation cannot reuse an existing session.')
  elif body.get('revision')!=state['view']['revision']:raise HTTPException(409,'The candidate conversation changed. Reload its current result.')
  conversation=state['conversation'] if state else meaning_dialogue.Conversation(ttl=TTL)
  old=state['view'] if state else None
  # Roll back the ephemeral session too if monitoring, independent verification
  # or final source revalidation fails. No automatic model retry is performed.
  before=deepcopy(conversation.states);seen=deepcopy(before[old['id']]['seen']) if old else []
  try:
   def execute():
    if action=='confirm_context':
     return conversation.confirm_context(old['id'],body['context'],owner=owner,wearer=wearer,revision=old['revision'],catalog=catalog)
    doc,evidence=observe(raw)
    if old:return conversation.submit(old['id'],raw,doc,evidence=evidence,owner=owner,wearer=wearer,revision=old['revision'],catalog=catalog)
    return conversation.open(raw,doc,evidence=evidence,owner=owner,wearer=wearer,catalog=catalog)
   view=stable._guarded_cpu(execute) if action!='confirm_context' else execute()
   value=view['understanding'];recommendation=None
   if value['selection_permitted']:
    document=value['document'];excluded=seen if view.get('alternative_requested') else ()
    def verify():
     first=soft_selection.select(catalog,document,wearer,document['soft_wishes'],seen=excluded,personal=personal)
     second=soft_selection.select(catalog,document,wearer,document['soft_wishes'],seen=excluded,personal=personal,independent=True)
     if first!=second:raise ValueError('Independent candidate verification failed')
     a=_present(catalog,document,wearer,first,personal,False)
     b=_present(catalog,document,wearer,second,personal,True)
     if a!=b:raise ValueError('Independent candidate presentation failed')
     return first,a
    selected,recommendation=stable._guarded_cpu(verify)
    current=conversation.states[view['id']]
    current['result']=selected
    current['seen']=seen+([selected['selection']['selected']] if selected['selection']['selected'] else [])
   fresh,fresh_personal=_capture(owner,wearer)
   if fresh!=catalog or fresh_personal!=personal:raise HTTPException(409,'Wardrobe or preferences changed during the request. No result was accepted; start a new candidate conversation.')
  except BaseException:
   conversation.states=before
   raise
  sid=sid or str(uuid4())
  response=dict(version=VERSION,interpreter=meaning.VERSION,session_id=sid,revision=view['revision'],
                ttl_seconds=TTL,source='owned_confirmed_registered_only',stable_default_unchanged=True,history_saved=False,
                source_requests=[s['raw'] for s in conversation.states[view['id']]['sources']],
                interpretation_notice='Candidate language understanding is under test. Check the captured requirements and optional preferences against your request; a match below applies only to that captured interpretation.',
                understanding={k:deepcopy(value[k]) for k in ('status','known','issues')},recommendation=recommendation)
  receipts=state['receipts'] if state else {}
  if len(receipts)>=12:raise HTTPException(422,'Candidate conversation limit reached. Start a new conversation.')
  receipts[body['submission_key']]=dict(fingerprint=fingerprint,response=deepcopy(response))
  SESSIONS[sid]=dict(owner=owner,wearer=wearer,conversation=conversation,view=view,catalog=catalog,personal=personal,receipts=receipts,expires=now+TTL)
  return response
 finally:LOCK.release()
