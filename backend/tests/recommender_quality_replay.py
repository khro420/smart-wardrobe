"""Actual retained dependency annotations and NLI outputs, never fresh inference."""
import json
from pathlib import Path
from functools import lru_cache
from spacy.tokens import Doc
from spacy.lang.en import English
from tests.recommender_language_replay import annotations as previous_annotations
from app.development.mixed_wardrobe import semantic_model,semantic_structured
from app.application.nlp.compositional_input_v1 import normalize

BANK=json.loads((Path(__file__).with_name('fixtures')/'recommender_quality_language_retained.json').read_text())

@lru_cache(maxsize=1)
def annotations():
 result=dict(previous_annotations());vocab=English().vocab
 for case in BANK['cases']:
  for row in case['syntax']:
   ts=row['tokens'];doc=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
   assert doc.text==row['source'];result[row['source']]=doc
 return result

def install(monkeypatch):
 from tests.recommender_language_replay import BANK as old
 classifications={normalize(c['raw'])['normalized_text']:c['nli_unrestricted_prediction'] for c in old['cases']+BANK['cases']}
 def parsed(text):
  assert text in annotations(),'No retained syntax; new model execution forbidden: '+text
  return annotations()[text]
 def select(analysis):
  text=analysis['normalization']['normalized_text'];context=analysis['context'];assert text in classifications
  return dict(grounded_candidates=[context] if context!='none' else [],prediction=context,unrestricted_prediction=classifications[text] if context!='none' else None)
 monkeypatch.setattr(semantic_model,'ready',lambda:True);monkeypatch.setattr(semantic_model,'load',lambda:(parsed,None,None));monkeypatch.setattr(semantic_structured,'select',select)

def discrepancies(value,expected):
 from tests.test_semantic_structured import projection
 if expected['decision']=='clarify':return [] if value is None else ['Unsupported meaning accepted']
 if value is None:return ['Unexpected refusal']
 p=projection(value);errors=[]
 if p['context']!=expected['context']:errors.append('Context mismatch')
 if expected.get('role') and p['role']!=expected['role']:errors.append('Role mismatch')
 if expected.get('optional'):
  o=p['optional']
  # Frozen expectations name a colour wish; the prepared checker incorrectly
  # assumed the first sorted predicate was colour. Category precedes colour.
  # All four fresh optional cases refused, so this correction changes no fresh result.
  if not o or not any(c['attribute']=='primary_colour' and set(c['values'])==set(expected['optional_values']) for c in o['predicates']):errors.append('Optional colour mismatch')
  if o and expected.get('optional_role') and o['role']!=expected['optional_role']:errors.append('Optional role mismatch')
 if expected.get('no_mandatory_colour') and any(g['quantifier']!='none' and any(c['attribute']=='primary_colour' and c['operator'] in ('in','eq') for c in g['predicates']) for g in p['hard']):errors.append('Optional colour promoted')
 for want in expected.get('predicates',[]):
  if not any(g['role']==want['role'] and g['quantifier']!='none' and any(c['attribute']==want['attribute'] and c['operator'] in ('in','eq','contains_any') and set(c['values'])==set(want['values']) for c in g['predicates']) for g in p['hard']):errors.append('Missing scoped '+want['attribute'])
 for name,field in (('negative_category','category'),('negative_colour','primary_colour'),('negative_pattern','pattern')):
  if name not in expected:continue
  w=expected[name];values=[w] if isinstance(w,str) else w['values'];role=None if isinstance(w,str) else w['role']
  if not any((role is None or g['role']==role) and any(c['attribute']==field and set(c['values'])==set(values) and (g['quantifier']=='none' or c['operator'] in ('not_in','not_contains_any')) for c in g['predicates']) for g in p['hard']):errors.append('Missing '+name)
 return errors
