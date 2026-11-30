"""Dependency-bound nominal attributes and explicit preference discourse.

No canonical-English rewrite, new garment taxonomy or wardrobe inference.
Unresolved relations remain visible to the complete source-coverage check.
"""
import re
from . import semantic_conversation_relations as previous
from . import semantic_typed_source as legacy
from .semantic_requested_actions import bounds,subjects,objects,negative
from .semantic_conversation_relations import occasion_links

COMMANDS={'need','want','give','recommend','suggest','choose','pick','find','wear','include','avoid','prefer','love','wish','like','show'}
FIELDS={'colour':'primary_colour','color':'primary_colour','pattern':'pattern','style':'style'}

def descriptors(text,doc):
 result=legacy.descriptor_matches(text)
 for t in doc:
  if text[t.idx:t.idx+len(t)].strip() and not any(a<=t.idx<t.idx+len(t)<=b for a,b,_,_ in result):
   for field in ('primary_colour','pattern'):
    if t.lemma_.lower() in legacy.CANONICAL_ENUMS[field]:result.append((t.idx,t.idx+len(t),field,t.lemma_.lower()));break
 return sorted(result)

def controller(head):return next((t for t in head.ancestors if t.pos_ in ('VERB','AUX')),None)

def nominal_heads(text,doc):
 names=dict(legacy.NOUNS);names['pants']=('lower','trousers')
 return {t.i:(t,names[t.lower_]) for t in doc if t.lower_ in names and text[t.idx:t.idx+len(t)].strip()}

def resolve_target(token,heads,doc):
 """Follow only attribute, nominal-PP and copular-reference relations."""
 node=token;seen=set();qualifiers=[]
 while node.i not in seen:
  seen.add(node.i)
  if node.i in heads:return node,qualifiers
  if node.dep_ in ('amod','compound','conj') and node.head!=node:
   node=node.head;continue
  if node.dep_=='pobj' and node.head.lemma_ in ('in','with','without'):
   qualifiers.append(node.head);node=node.head.head;continue
  if node.lemma_ in FIELDS and node.dep_=='pobj' and node.head.lemma_ in ('with','without'):
   qualifiers.extend([node,node.head]);node=node.head.head;continue
  if node.dep_ in ('acomp','attr','oprd') and node.head.lemma_=='be':
   verb=node.head;actors=subjects(verb)
   if verb.dep_=='relcl' and verb.head.i in heads:node=verb.head;continue
   if len(actors)==1 and actors[0].i in heads:node=actors[0];continue
   if len(actors)==1 and actors[0].lower_ in ('it','they'):
    candidates=[t for t,_ in heads.values() if t.i<verb.i]
    if len(candidates)!=1:return None,qualifiers
    if any(a.lemma_ in ('could','might','may','would') for a in verb.children if a.dep_=='aux'):return None,qualifiers
    node=candidates[0];continue
  break
 return None,qualifiers

def preference(verb,head):
 if verb is None:return None
 if verb.lemma_ in ('prefer','love','wish') and not negative(verb):
  actors=subjects(verb)
  if len(actors)==1 and actors[0].lower_ in ('i','we'):return verb
 if verb.lemma_=='be' and head in subjects(verb) and not negative(verb):
  if any(t.lemma_=='would' for t in verb.children if t.dep_=='aux') and any(t.lemma_ in ('nice','good') for t in verb.children if t.dep_ in ('acomp','attr')):return verb
 return None

def special(text,doc):
 heads=nominal_heads(text,doc)
 if len(heads)==1 and any(t.lemma_=='preference' and t.dep_=='attr' and t.head.lemma_=='be' and any(c.lemma_=='only' for c in t.children) for t in doc):return True
 for a,b,field,_ in descriptors(text,doc):
  tokens=[t for t in doc if a<=t.idx<t.idx+len(t)<=b]
  if any(t.dep_=='pobj' and t.head.lemma_ in ('in','with','without') or t.head.lemma_ in FIELDS or t.dep_ in ('acomp','attr') and t.head.lemma_=='be' for t in tokens):return True
 for h,_ in heads.values():
  v=controller(h)
  if preference(v,h) is not None:return True
 if len(heads)>1 and any(t.lower_=='instead' for t in doc):return True
 return False

def dependency_garments(text,doc):
 heads=nominal_heads(text,doc);matches=descriptors(text,doc)
 assigned={i:[] for i in heads};extras=[];groups=[];spans=[];units=[];coverage=[];optional=None;coarse=[]
 def cover(t,reason):coverage.append({'start':t.idx,'end':t.idx+len(t),'reason':reason})
 # A colour-only follow-up can name its optional status explicitly, but only
 # one previous garment identity is available as the anchor.
 for a,b,field,value in matches:
  tokens=[t for t in doc if a<=t.idx<t.idx+len(t)<=b]
  if not tokens:continue
  target,links=resolve_target(tokens[-1],heads,doc);soft=None
  if target is None and len(heads)==1:
   token=tokens[-1];verb=token.head
   marker=next((c for c in verb.children if c.dep_=='attr' and c.lemma_=='preference'),None)
   if token.dep_=='nsubj' and verb.lemma_=='be' and marker is not None and any(c.lemma_=='only' for c in marker.children):
    nodes=list(verb.subtree)
    licensed=all(t in (verb,token,marker) or t.is_punct or t.head==marker and t.dep_=='det' or t.head==marker and t.lemma_=='only' for t in nodes)
    if licensed:
     target=next(iter(heads.values()))[0]
     if target.i<token.i:soft=marker;extras.extend(nodes)
  if target is not None:
   assigned[target.i].append((a,b,field,value,any(t.lemma_=='without' for t in links),soft))
   for t in links:cover(t,'bound_nominal_attribute_relation')
   # A named attribute head is structural language, not a second garment.
   for t in tokens:
    if t.head.lemma_ in FIELDS:cover(t.head,'bound_attribute_axis')
 if any(t.lower_=='or' for t in doc) and len([v for v in assigned.values() if v])>1:legacy.refuse('ambiguous_compositional_or_scope')
 if any(t.lower_=='or' for t in doc) and len({x[2] for rows in assigned.values() for x in rows})>1:legacy.refuse('ambiguous_compositional_or_scope')
 positive_heads=[]
 for index,(head,(role,category)) in sorted(heads.items()):
  v=controller(head);soft=preference(v,head)
  if v is None or v.lemma_ not in COMMANDS and soft is None:legacy.refuse('semantic_source_grounding')
  if soft is None and any(t.lower_ not in ('i','we','you') for t in subjects(v)):legacy.refuse('semantic_source_grounding')
  if v.lemma_ in ('need','want','wear','prefer','love','wish','like') and any(t.lower_ not in ('i','we') for t in subjects(v)):legacy.refuse('semantic_source_grounding')
  if v.lemma_=='like':
   if negative(v) or not any(t.lemma_=='would' for t in v.children if t.dep_=='aux'):legacy.refuse('semantic_source_grounding')
   cover(v,'validated_polite_desire_command')
  start=max((t.idx+len(t) for t in doc if t.is_punct and t.idx<head.idx),default=0)
  end=min((t.idx for t in doc if t.is_punct and t.idx>head.idx),default=len(text))
  command=legacy.negative_selection_command(doc,start,end)
  exclude=command is not None and command['target_span'][0]==head.idx or v.lemma_=='avoid' and head.head==v
  entries=assigned[index]
  positive=[x for x in entries if not x[4] and x[5] is None];postnegative=[x for x in entries if x[4]];follow=[x for x in entries if x[5] is not None]
  cats=legacy.SHIRTS if head.lower_=='shirt' else [category] if category else [c for c in legacy.CANONICAL_ENUMS['category'] if (role=='upper' and c in ('long_sleeve_top','short_sleeve_top','vest','sling'))]
  if not cats:legacy.refuse('unrepresentable_compositional_target')
  def conditions(entries,category_values=True):
   result=[('category','in',cats,[(head.idx,head.idx+len(head))])] if category_values else []
   if category_values and head.lower_=='jeans':result.append(('material','contains_any',['denim'],[(head.idx,head.idx+len(head))]))
   for field in dict.fromkeys(x[2] for x in entries):
    rows=[x for x in entries if x[2]==field];values=sorted({x[3] for x in rows})
    if len(values)>1 and not any(t.lower_=='or' and min(x[0] for x in rows)<t.idx<max(x[1] for x in rows) for t in doc):legacy.refuse('semantic_modifier_scope')
    existing=[c for c in result if c[0]==field]
    if existing:
     if len(existing)==1 and existing[0][2]==values and existing[0][3]==[(x[0],x[1]) for x in rows]:continue
     legacy.refuse('semantic_modifier_scope')
    result.append((field,'contains_any' if field in ('style','material') else 'is' if field.startswith('construction_') else 'in',values,[(x[0],x[1]) for x in rows]))
   return result
  def hard(cs,negative_group=False):
   gid=f'g{len(groups)+1:02d}';items=[]
   for field,op,values,locations in cs:
    cid=f'c{sum(len(g["conditions"]) for g in groups)+len(items)+1:02d}';items.append(dict(id=cid,attribute=field,operator=op,values=values))
    spans.extend(dict(condition_id=cid,source='nlp',start=a,end=b,text=text[a:b]) for a,b in locations)
   groups.append(dict(id=gid,role=role,quantifier='none' if negative_group else 'exists',conditions=items));return gid
  def wish(cs,marker):
   nonlocal optional
   if optional is not None:legacy.refuse('multiple_compositional_preferences')
   if role not in ('upper','lower') or any(f not in ('category','primary_colour') or f=='primary_colour' and len(vals)!=1 for f,_,vals,_ in cs):legacy.refuse('unsupported_compositional_preference')
   predicates=[];locations=[dict(target='marker',start=marker.idx,end=marker.idx+len(marker),text=text[marker.idx:marker.idx+len(marker)]),dict(target='binding',start=head.idx,end=head.idx+len(head),text=head.text)]
   for f,op,vals,ss in cs:
    sid=f's{len(predicates)+1:02d}';predicates.append(dict(id=sid,attribute=f,operator=op,values=vals));locations.extend(dict(target=sid,start=a,end=b,text=text[a:b]) for a,b in ss)
   optional=dict(role=role,quantifier='exists',predicates=predicates,binding=dict(kind='explicit_role',group_id=None),spans=locations)
  if soft is not None:
   wish(conditions(positive),soft);cover(soft,'explicit_optional_request')
  else:
   if head.lower_=='top' and not positive and not exclude:
    coarse.append(dict(kind='group',value='top'));gid=None
   else:gid=hard(conditions(positive),exclude)
   unit=dict(start=start,end=end,kind='exclude' if exclude else 'hard',group_id=gid)
   if command:unit['negative_command']={**command,'group_id':gid}
   units.append(unit)
   if not exclude:positive_heads.append(head)
  if postnegative:hard(conditions(postnegative),True)
  if follow:wish(conditions(follow,False),follow[0][5])
  cover(head,'garment_role')
  for a,b,_,_,_,_ in entries:coverage.append(dict(start=a,end=b,reason='dependency_bound_attribute'))
  for field in {x[2] for x in entries}:
   values=[x for x in entries if x[2]==field]
   if len({x[3] for x in values})>1:
    left=min(x[0] for x in values);right=max(x[1] for x in values)
    for t in doc:
     if t.lower_=='or' and left<t.idx<right or t.lower_=='either' and left<=t.head.idx<right:cover(t,'validated_same_attribute_or')
  if soft is not None:
   for child in v.children:
    if child.dep_ in ('acomp','attr') and child.lemma_ in ('nice','good'):cover(child,'modal_preference_judgment')
   for clause in v.children:
    if clause.dep_ not in ('conj','advcl') or clause.lemma_!='be':continue
    complements=[c for c in clause.children if c.dep_ in ('acomp','attr')]
    actors=subjects(clause)
    relaxation=any(c.lemma_=='essential' for c in complements) and negative(clause) and len(actors)==1 and actors[0].lower_ in ('it','they')
    colour_relaxation=any(c.lemma_=='fine' for c in complements) and not negative(clause) and len(actors)==1 and actors[0].lemma_ in ('colour','color') and any(c.lemma_=='different' for c in actors[0].children)
    if relaxation or colour_relaxation:
     nodes=list(clause.subtree)
     licensed=all(t==clause or t in actors or t in complements or t in negative(clause) or t.is_punct
         or t.dep_ in ('mark','cc') and t.lower_ in ('but','although')
         or any(t.head==a for a in actors) and (t.dep_=='det' or t.dep_=='amod' and t.lemma_=='different') for t in nodes)
     if licensed:
      for t in nodes:cover(t,'explicit_optional_relaxation')
  if command:
   for t in doc:
    if t.idx in (command['verb_span'][0],command['negation_span'][0]):cover(t,'direct_negative_selection')
  if exclude and v.lemma_=='avoid':cover(v,'direct_negative_selection')
 for t in extras:cover(t,'explicit_preference_followup')
 # Replacement discourse does not change exclusion scope or imply dislike.
 for t in doc:
  if t.lower_=='instead' and t.dep_=='advmod' and t.head.lemma_ in COMMANDS and t.head.dep_ in ('ROOT','conj') and any(h.head==t.head for h in positive_heads) and any(g['quantifier']=='none' for g in groups):cover(t,'explicit_exclusion_replacement_discourse')
 return legacy.AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=groups)) if groups else None,spans,optional,coverage,units,coarse

def garments(text,doc):
 goals=appearance_goals(text,doc);new_goals=[g for g in goals if doc[g['look_index']].lemma_=='appear']
 masked=list(text)
 for g in new_goals:
  a,b=g['style_span'];masked[a:b]=' '*(b-a)
 work=''.join(masked)
 if special(work,doc):
  # The existing appearance rules still own actor/polarity checks.
  for g in goals:
   a,b=g['style_span'];masked[a:b]=' '*(b-a)
  result=dependency_garments(''.join(masked),doc);append=goals
 else:result=previous.garments(work,doc);append=new_goals
 hard,spans,optional,coverage,units,coarse=result;groups=hard.to_dict()['groups'] if hard else []
 for g in append:
  cid=f'c{sum(len(x["conditions"]) for x in groups)+1:02d}';gid=f'g{len(groups)+1:02d}';a,b=g['style_span']
  groups.append(dict(id=gid,role='all_selected',quantifier='all_present',conditions=[dict(id=cid,attribute='style',operator='contains_any',values=[g['style']])]))
  spans.append(dict(condition_id=cid,source='nlp',start=a,end=b,text=text[a:b]))
  for key in ('style_span','predicate_span','controller_span'):
   x,y=g[key];coverage.append(dict(start=x,end=y,reason='source_bound_appearance_goal'))
  units.append(dict(start=a,end=b,kind='appearance_goal',group_id=gid,**g))
 return legacy.AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=groups)) if groups else None,spans,optional,coverage,units,coarse

def context_details(doc,context,anchors,coverage):
 result=[]
 # A partner is not falsely relabelled as a friend in the older context enum.
 # Keep the explicit relational noun as a source detail, not a dress code.
 for t in doc:
  if context=='social.date' and t.lemma_=='partner' and t.dep_=='pobj' and t.head.lemma_=='with' and t.head.head in anchors:
   coverage.append(dict(start=t.idx,end=t.idx+len(t),reason='stated_companion_detail'))
   result.append(dict(kind='stated_companion',value=t.lemma_,start=t.idx,end=t.idx+len(t),used_for_ranking=False))
 return result

def appearance_goals(text,doc):
 result=[]
 for a,b,field,value in legacy.descriptor_matches(text):
  if field!='style':continue
  tokens=[t for t in doc if a<=t.idx and t.idx+len(t)<=b]
  if not tokens:continue
  # Canonical multi-token styles can be tagged as a nominal complement.
  # Follow only links within that exact matched style, or adjectival OR;
  # a garment object outside the style span cannot become an appearance fact.
  complements=[];indices={t.i for t in tokens}
  for token in tokens:
   node=token
   while node.head!=node and (node.dep_ in ('amod','compound') and node.head.i in indices or node.dep_=='conj' and node.head.pos_=='ADJ'):node=node.head
   if node.dep_ in ('acomp','oprd','attr','dobj','obj') and node.head.lemma_ in ('look','appear') and node.head.pos_=='VERB':complements.append(node)
  if not complements:continue
  look=complements[0].head
  if any(n.head!=look for n in complements):legacy.refuse('semantic_modifier_scope')
  controller=look.head;start,end=bounds(text,look)
  if look.dep_!='xcomp' or not start<=controller.idx<end:continue
  if controller.lemma_=='prefer':legacy.refuse('semantic_optional_style_unavailable')
  if controller.lemma_ not in ('want','need','like'):continue
  actors=subjects(controller);aux=[t for t in controller.children if t.dep_ in ('aux','auxpass')]
  if len(actors)!=1 or actors[0].lower_ not in ('i','we') or subjects(look) or objects(controller):legacy.refuse('semantic_source_grounding')
  if controller.lemma_=='like' and (len(aux)!=1 or aux[0].lemma_!='would' or aux[0].dep_!='aux'):continue
  if controller.tag_=='VBD' or any(start<=v.idx<end and v.pos_=='VERB' for v in controller.ancestors):legacy.refuse('semantic_unsupported_requirement')
  if negative(look) or negative(controller):legacy.refuse('semantic_style_scope_unavailable')
  if not any(t.dep_=='aux' and t.lower_=='to' for t in look.children):continue
  if any(g['look_index']==look.i for g in result):legacy.refuse('semantic_style_scope_unavailable')
  result.append({'style':value,'style_span':[a,b],'look_index':look.i,'predicate_span':[look.idx,look.idx+len(look)],
   'controller_span':[controller.idx,controller.idx+len(controller)],'actor_span':[actors[0].idx,actors[0].idx+len(actors[0])],
   'binding':'own_positive_appearance_goal-1.0.0'})
 return result

