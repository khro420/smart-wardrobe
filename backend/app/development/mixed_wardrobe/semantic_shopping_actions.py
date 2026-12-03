"""Appearance goals are outfit-advice frames; explicit purchase actors remain bound."""
from .semantic_unified_actions import (TRANSACTIONS,ADVICE,GENERIC,CONTROLLERS,bounds,negative,subjects,objects,span,advice_activity,target_nodes,refuse,actor as previous_actor,departure_activity,advice_frames as previous_frames)
from .semantic_appearance_fragments import goals


def actor(token,text):
 who,actor_spans,chain=previous_actor(token,text)
 if who in ('user','outfit_activity','context_name'):return who,actor_spans,chain
 # A coordinated action can share a positive self-owned purpose controller.
 # Clause punctuation or an independent subject/imperative cannot borrow it.
 purpose=token.head;host=purpose.head
 if (token.dep_=='conj' and purpose.pos_=='VERB' and purpose.dep_ in ('xcomp','advcl')
     and host.pos_=='VERB' and host.lemma_ in CONTROLLERS and not objects(host)
     and len(subjects(host))==1 and subjects(host)[0].lower_ in ('i','we')
     and not negative(host) and not negative(purpose)
     and not any(t.is_punct and t.text in ('.',';','!','?') for t in token.doc if min(host.idx,token.idx)<t.idx<max(host.idx,token.idx))):
  return 'user',[span(subjects(host)[0])],[token,purpose,host]
 return who,actor_spans,chain

def advice_frames(doc):
 return previous_frames(doc)+[doc[r['look_index']] for r in goals(doc.text,doc)]

def outfit_question(token):
 """Only a positive, wearer-owned outfit question can license its purpose."""
 doc=token.doc;root=doc[:].root
 if root.lemma_ not in ('be','work','suit','fit','look') or token not in root.subtree:return False
 if any(t.is_quote or t.dep_=='neg' or t.lower_ in ('if','unless','maybe','might') for t in doc):return False
 people=[t for t in root.children if t.dep_ in ('nsubj','nsubjpass')]
 # The normalized question can be parsed as noun-root 'work' with an
 # outfit compound. Require its explicit determiner and auxiliary.
 if not people and root.lemma_=='work' and root.pos_=='NOUN' and any(c.dep_=='aux' and c.lemma_=='do' for c in root.children) and any(c.dep_=='det' and c.lower_ in ('this','the','my','our') for c in root.children):
  people=[t for t in root.children if t.dep_=='compound' and t.lemma_ in ('outfit','clothes','clothing')]
  if len(people)==1:return any(t.lemma_=='for' and t.dep_=='prep' and token in t.subtree for t in doc)
 if len(people)!=1 or people[0].lemma_ not in ('outfit','clothes','clothing'):return False
 if any(c.dep_=='poss' and c.lower_ not in ('my','our') for c in people[0].children):return False
 if not any(c.lower_ in ('my','our','this','these','the') for c in people[0].children):return False
 return any(t.lemma_=='for' and t.dep_=='prep' and token in t.subtree for t in doc)

def verified_review_purpose(raw,query):
 if not isinstance(query,dict) or set(query)!={'text','activity_start','activity_end'}:return False
 text=query['text'];a=query['activity_start'];b=query['activity_end']
 if type(text) is not str or type(a) is not int or type(b) is not int or not 0<=a<b<=len(text) or text[a:b]!=raw:return False
 from . import semantic_model
 from app.application.outfit_review.shared_occasion_adapter_v2 import activity_source
 try:
  doc=semantic_model.load()[0](text)
  source,x,y=activity_source(text,list(doc))
  return (source,x,y)==(raw,a,b) and outfit_question(next(t for t in doc if t.idx>=a and t.lower_=='shopping'))
 except (ValueError,StopIteration):return False

def analyze(doc,text,*,query_source=None):
 review_purpose=verified_review_purpose(text,query_source) if query_source is not None else False
 frames=advice_frames(doc);coverage=[];masks=[];records=[];shopping=[]
 chunks={c.root.i:c for c in doc.noun_chunks}
 def cover(a,b,reason,mask=False):
  coverage.append({'start':a,'end':b,'reason':reason})
  if mask:masks.append([a,b])
 transactions=[t for t in doc if t.lemma_ in TRANSACTIONS and t.pos_=='VERB' or t.lower_=='shopping' and t.pos_=='NOUN']
 for token in transactions:
  neg=negative(token);advice=advice_activity(token,frames)
  who,actor_spans,chain=actor(token,text)
  host=token.head
  projected=(review_purpose and token.lower_=='shopping' and host.lemma_=='go' and host==doc[:].root and token.dep_ in ('dobj','obj','xcomp') and not subjects(host) and not negative(host))
  if not neg and (projected or outfit_question(token)):
   who='outfit_activity'
   if outfit_question(token):
    root=doc[:].root
    owners=[c for c in root.children if c.dep_ in ('nsubj','nsubjpass','compound') and c.lemma_ in ('outfit','clothes','clothing')]
    for node in doc:
     if node==root or node in owners or node.lemma_ in ('suitable','appropriate') and node.head in [root,*owners] and token in node.subtree:
      cover(*span(node),'source_bound_outfit_question')
   if host.lemma_=='go' and host.pos_=='VERB':cover(*span(host),'shopping_purpose_carrier')
  if advice is not None:
   if actor_spans and who in ('assistant','other'):refuse('semantic_unsupported_requested_action')
   who='outfit_activity'
  # The registered shopping-trip event is a nominal occasion. A shopping
  # bag/assistant modifier is not evidence of an activity.
  if token.pos_=='NOUN' and not departure_activity(token,text) and token.dep_ not in ('ROOT','pobj','dobj','pcomp','xcomp','advcl') and not (token.dep_=='compound' and token.head.lemma_=='trip'):
   refuse('semantic_requested_action_unresolved')
  if neg:
   if len(neg)!=1 or who!='assistant' or not frames:refuse('semantic_requested_action_unresolved')
   kind='excluded_assistant_action'
  elif who in ('user','outfit_activity','context_name'):
   kind='user_shopping_activity'
  elif who=='assistant':refuse('semantic_unsupported_requested_action')
  else:refuse('semantic_requested_action_unresolved')
  targets=[]
  for obj in target_nodes(token):
   chunk=chunks.get(obj.i);a,b=(chunk.start_char,chunk.end_char) if chunk else tuple(span(obj))
   # Retain only a nominal argument. Relative/conditional predicates remain
   # outside this span and must independently pass complete source coverage.
   if any(t.pos_=='VERB' and t.dep_ not in ('amod','compound') for t in doc if a<=t.idx<b):refuse('semantic_requested_action_unresolved')
   targets.append({'span':[a,b],'text':text[a:b],'role':'purchase_target_not_wardrobe_requirement'})
   cover(a,b,'purchase_activity_target',True)
  if token.lemma_ in ('buy','purchase','order') and not targets:refuse('semantic_requested_action_unresolved')
  oblique=[]
  if token.lemma_!='shop':
   # A purpose PP may modify the transaction or its nominal product object.
   for head in [token,*target_nodes(token)]:
    for prep in head.children:
     if prep.dep_!='prep' or prep.lemma_!='for':continue
     for obj in prep.children:
      if obj.dep_!='pobj':continue
      chunk=chunks.get(obj.i);a,b=(chunk.start_char,chunk.end_char) if chunk else tuple(span(obj))
      oblique.append({'span':[a,b],'text':text[a:b],'head_span':span(head),'role':'purpose_or_beneficiary_not_purchase_object'})
      # An excluded action's purpose is not a positive outfit occasion.
      # A positive purchase's purpose remains visible to context validation.
      if kind=='excluded_assistant_action':cover(a,b,'excluded_action_argument',True)
  record={'predicate':token.lemma_,'verb_span':span(token),'actor':who,'actor_spans':actor_spans,'kind':kind,'targets':targets,
          'oblique_arguments':oblique,
          'negation_spans':[span(t) for t in neg],'clause_span':list(bounds(text,token)),
          'binding':'source_dependency_action_occasion_v1','interpretation':'explicit_outfit_activity' if advice else 'outfit_assistant_context_declaration' if kind=='user_shopping_activity' else 'excluded_transaction_not_clothing'}
  if kind=='excluded_assistant_action':
   cover(*span(token),'excluded_assistant_transaction',True)
   for t in neg:cover(*span(t),'excluded_action_negation',True)
  else:
   shopping.append(token.i)
   # A departure predicate with an explicit self subject is an event carrier,
   # not a new outfit requirement (the existing language resource admits off).
   for node in chain:
    if node.lemma_=='off' and subjects(node):cover(*span(node),'shopping_departure_carrier')
    # In a copular departure, spaCy makes `off` a sibling of the purpose
    # infinitive, not its ancestor. License that modifier only on the same
    # positive self-subject governor and with an explicit destination PP.
    # Other modifiers and destination meanings still need source coverage.
    if who=='user' and node.lemma_=='be' and not negative(node) and token.head==node and token.dep_ in ('advcl','xcomp') and any(c.dep_=='aux' and c.lower_=='to' for c in token.children):
     for child in node.children:
      if child.lemma_=='off' and child.dep_=='advmod' and any(p.dep_=='prep' and p.lemma_ in ('to','for') and any(o.dep_=='pobj' for o in p.children) for p in child.children):
       cover(*span(child),'shopping_departure_carrier')
  if departure_activity(token,text):
   for particle in token.head.children:
    if particle.dep_=='prt':cover(*span(particle),'self_departure_particle')
  records.append(record)
 if records:
  # Never resolve a purchased-item pronoun into a real wardrobe garment.
  if any(t.lemma_=='wear' and any(o.lower_ in ('it','them','those') for o in objects(t)) for t in doc):refuse('semantic_requested_action_unresolved')
  for frame in frames:
   for child in frame.children:
    if child.dep_=='advmod' and child.lower_=='just':cover(*span(child),'outfit_advice_focus')
    if child.dep_=='advmod' and child.lower_=='instead' and any(r['kind']=='excluded_assistant_action' for r in records):cover(*span(child),'action_contrast')
 return {'version':'source-requested-actions-1.2.0','actions':records,'shopping_tokens':shopping,'coverage':coverage,'mask_spans':masks,
         'outfit_advice_spans':[span(t) for t in frames]}
