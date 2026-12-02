"""Shared appearance conventions and optional roles; engines remain separate."""
from dataclasses import replace
from .occasion_catalogue import registry as previous_registry,policy as previous_policy
from app.shared_contracts.shared_occasion_resources import ID,HASH,data

def registry():
 base=previous_registry();bindings=[]
 for b in base.bindings:
  if b.situation=='professional.job_interview':
   b=replace(b,roles=('unspecified','candidate','interviewer'),required_context=('situation',),predicates=tuple(replace(p,role=None) for p in b.predicates[:1]),role_notes=(),unspecified_note='Candidate/interviewer role is optional; both use the same provisional smart-casual appearance convention.')
  elif b.situation=='academic.presentation':
   default=tuple(replace(p,role=None) for p in b.predicates if p.role=='presenter')
   b=replace(b,roles=('unspecified','presenter','attendee'),required_context=('situation',),predicates=(*b.predicates,*default),role_notes=(*b.role_notes,(None,'Role unspecified. The existing presenter smart-casual appearance convention is used provisionally; no presenter role, university venue or dress code was inferred.')))
  bindings.append(b)
 situations=tuple(replace(s,label='Presentation',venue=None) if s.identifier=='academic.presentation' else s for s in base.situations)
 return replace(base,version='context-registry-3.1.0',hash=HASH,taxonomy_hash=HASH,situations=situations,bindings=tuple(bindings),bundle_id=ID)

def policy():
 base=previous_policy()
 return replace(base,registry=registry(),bundle_id=ID,policy_sha256=HASH,catalogue_sha256=HASH,grammar_sha256=HASH,policy_version='context-relevance-policy-2.1.0',catalogue_version='context-relevance-objectives-2.1.0')

def appearance(context,role='unspecified',dress_code=None):
 binding=registry().binding_for(context)
 if not binding or role not in binding.roles:return None
 effective=dress_code.replace(' ','_') if dress_code else 'smart_casual' if context=='professional.job_interview' else None
 predicate=next((p for p in binding.predicates if p.dress_code==effective and p.role in (None,role)),None)
 if predicate is None:return None
 objective=next((e.objective for e in policy().entries if e.objective.situation==context),None)
 styles=tuple(predicate.value)
 target=objective.target if objective else data()['role_policy'].get(context,{}).get('default_target') or styles[0]
 return dict(context=context,role=role,assumed_role='guest' if context=='ceremony.wedding' and role=='unspecified' else None,assumption_is_user_fact=False,target=target,allowed_styles=list(styles),policy_sha256=HASH,binding=binding.identifier,limits=binding.limits_note)
