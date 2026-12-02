"""Current recommendation-only derivations; saved values/audits stay immutable.

Reuse an actual authenticated style edit, never garment acceptance or model
labels. Very dark RGB avoids unstable HLS saturation; derived family evidence
still needs the existing complete/current extractor-palette admission.
"""
from dataclasses import asdict
import hashlib,re
from pathlib import Path
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy,AttributeFact
from app.application.recommendation.garment_evidence_mapper import GarmentEvidenceMapper
from app.domain.value_objects.garment_description_evidence import digest

VERSION='registered-practical-evidence-1.0.0'
RULES=dict(version=VERSION,very_dark_max_rgb=25,
           colour_source='current_palette_derived_family_not_owner_confirmation',
           style_source='existing_current_owner_supplied_authenticated_edit_or_correction',
           validation='prototype_colour_naming_not_human_fashion_validation')
def identity():return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

def practical_mapper():
 """The same finite saved-label aliases used by the current evidence path."""
 mapper=GarmentEvidenceMapper()
 mapper.style_aliases.update({label.replace(' ','_'):label for label in mapper.vocabulary.values['style']})
 return mapper

def interview_objective(request,resolution):
 """Rank the existing disclosed default; do not create a dress-code rule."""
 from app.application.recommendation.general_context_evaluator import EvaluatorSpecification
 from app.domain.value_objects.context_relevance import RelativeObjective
 spec=EvaluatorSpecification.current(request.context.bundle_id,interview_default=True)
 evaluator=spec.construct()
 if resolution.objective is not None or not evaluator.inferred_interview_default(request) or not evaluator.supports(request):return resolution
 objective=RelativeObjective('prototype.'+request.context.situation.value,request.context.situation.value,'smart casual',
   'prototype_convention','Ranking against the existing disclosed smart-casual interview default.',
   'This is an appearance convention, not an employer dress code or verified interview suitability.')
 return replace_resolution(resolution,objective)

def replace_resolution(resolution,objective):
 from dataclasses import replace
 return replace(resolution,state='Resolved',reason='automatic_default',objective=objective)

class PracticalEvidence(AttributeEvidencePolicy):
 def automatic_primary_colour(self,snapshot,description):
  if description['fields']['primary_colour']['state'] in ('Malformed','Conflicting','Unsure','Unspecified'):return AttributeFact(description['fields']['primary_colour']['state'])
  original=super().automatic_primary_colour(snapshot,description)
  if original.state=='Known' or original.state=='Stale':return original
  rules=self.snapshot().get('automatic_primary_colour_families');value=snapshot.primary_colour
  if not rules or not isinstance(value,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',value):return original
  record=description['fields']['primary_colour']
  if record['state'] in ('Malformed','Conflicting','Unsure','Unspecified'):return original
  # Preserve every original automatic-palette admission condition. Only the
  # pure RGB naming decision changes; saved swatches are never rewritten.
  rgb=[int(value[i:i+2],16) for i in (1,3,5)]
  dark=max(rgb)<=RULES['very_dark_max_rgb']
  if not dark:return original
  palette=snapshot.colour_palette
  if (snapshot.invalid_attributes or not palette or len(palette)>rules['maximum_palette_entries']
      or record['binding']['category']!=snapshot.category or record['binding']['media_id']!=snapshot.preferred_media_id):return original
  if (palette[0].hex_value.lower()!=value.lower() or palette[0].coverage is None
      or not rules['minimum_primary_coverage']<=float(palette[0].coverage)<=1):return original
  if any(not isinstance(p.hex_value,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',p.hex_value) or p.coverage is None or not 0<=float(p.coverage)<=1 for p in palette):return original
  if not rules['minimum_total_coverage']<=sum(float(p.coverage) for p in palette)<=1.000001:return original
  return AttributeFact('Known',('black',),True,source='registered_dark_palette_family_v1',revision=digest(dict(policy=identity(),rgb=value,palette=[asdict(p) for p in palette],category=snapshot.category,media=snapshot.preferred_media_id)))

 def fact(self,snapshot,description,field,operator,legacy_primary):
  original=super().fact(snapshot,description,field,operator,legacy_primary)
  if field!='style' or original.state=='Known':return original
  record=description['fields']['style'];selected=record['selected']
  if record['state'] not in ('Known','Unrecognized') or selected is None or selected['origin']!='legacy_selected_unverified':return original
  if record['binding']['category']!=snapshot.category or record['binding']['media_id']!=snapshot.preferred_media_id:return original
  audit=snapshot.saved_attribute_evidence
  if not audit.current(snapshot) or audit.origin!='owner_supplied' or audit.contributor not in ('authenticated_garment_edit','authenticated_candidate_correction'):return original
  if snapshot.invalid_attributes or snapshot.contextual_suitability.review_state=='Malformed':return original
  # Canonical aliases already supported by the recommender vocabulary. Unknown
  # members invalidate the set; one recognized member does not hide the rest.
  aliases=GarmentEvidenceMapper().style_aliases
  values=[]
  for value in snapshot.style_tags or ():
   canonical=aliases.get(re.sub(r'\s+',' ',value.strip().casefold())) or aliases.get(value.replace('_',' ').strip().casefold())
   if not canonical:return original
   values.append(canonical)
  if not values:return original
  return AttributeFact('Known',tuple(sorted(set(values))),True,source='existing_owner_supplied_style_record',revision=digest(asdict(audit)))
