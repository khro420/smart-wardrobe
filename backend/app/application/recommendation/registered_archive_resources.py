"""Exact prior live identity, separate from the unchanged shared attribute ABI."""
from pathlib import Path
import hashlib,json
from .attribute_support import accepts_resources as current_or_legacy


def checkpoint_reader_version(value):
 """Exact immutable archive dispatch, never a version guessed from one field.

 The selected reader still verifies the catalogue and every restored source.
 Unknown/tampered resource objects take the original fail-closed dispatch path.
 Re-read and hash each archive on every pass; no process-wide identity cache.
 """
 for filename,expected in (
  ('registered_pre_formal_corrections_resources.v1.json','a8899b2f70f7d563ed1cd288173fcbd4371686a5041b32d3820507ffee38d936'),
  ('registered_pre_consolidated_resources.v1.json','732bf7187c6fa06caf292f1151e034badfce843d5e7b4844593684c0b9aefc23'),
  ('registered_pre_context_performance_resources.v1.json','ba6b1c54cdd33bdca5c194eff66bcdc4a49593e91abb272c31f8cc7e37a191ae')):
  raw=Path(__file__).with_name('config').joinpath(filename).read_bytes()
  if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Changed checkpoint dispatch authority')
  versions=[version for version,resources in json.loads(raw)['resources'].items() if value==resources]
  if len(versions)>1:raise ValueError('Ambiguous checkpoint dispatch authority')
  if versions:return versions[0]
 return None

def accepts_resources(value,current,version):
 if current_or_legacy(value,current,version):return True
 formal=Path(__file__).with_name('config').joinpath('registered_pre_formal_corrections_resources.v1.json').read_bytes()
 if hashlib.sha256(formal).hexdigest()!='a8899b2f70f7d563ed1cd288173fcbd4371686a5041b32d3820507ffee38d936':raise ValueError('Changed pre-formal-correction checkpoint authority')
 pinned=json.loads(formal)['resources']
 if version in pinned and value==pinned[version]:return True
 consolidated=Path(__file__).with_name('config').joinpath('registered_pre_consolidated_resources.v1.json').read_bytes()
 if hashlib.sha256(consolidated).hexdigest()!='732bf7187c6fa06caf292f1151e034badfce843d5e7b4844593684c0b9aefc23':raise ValueError('Changed pre-consolidated checkpoint authority')
 saved_consolidated=json.loads(consolidated)['resources']
 if version in saved_consolidated and value==saved_consolidated[version]:return True
 performance=Path(__file__).with_name('config').joinpath('registered_pre_context_performance_resources.v1.json').read_bytes()
 if hashlib.sha256(performance).hexdigest()!='ba6b1c54cdd33bdca5c194eff66bcdc4a49593e91abb272c31f8cc7e37a191ae':raise ValueError('Changed pre-performance checkpoint authority')
 saved_performance=json.loads(performance)['resources']
 if version in saved_performance and value==saved_performance[version]:return True
 attribute=Path(__file__).with_name('config').joinpath('registered_pre_attribute_resources.v1.json').read_bytes()
 if hashlib.sha256(attribute).hexdigest()!='d183e4cbe0ed5f14eb82159d9f0967caca5efe6a4630ff77c3274d4420931e25':raise ValueError('Changed pre-attribute checkpoint authority')
 pinned_attribute=json.loads(attribute)['resources']
 if version in pinned_attribute and value==pinned_attribute[version]:return True
 category=Path(__file__).with_name('config').joinpath('registered_pre_category_resources.v1.json').read_bytes()
 if hashlib.sha256(category).hexdigest()!='7a2aaa98005706bc4c996a2dc57404c55197f04a02f5a5b39b6748bbc18004a7':raise ValueError('Changed pre-category checkpoint authority')
 pinned_category=json.loads(category)['resources']
 if version in pinned_category and value==pinned_category[version]:return True
 manual=Path(__file__).with_name('config').joinpath('registered_pre_manual_resources.v1.json').read_bytes()
 if hashlib.sha256(manual).hexdigest()!='13633fdacd10a319348454858b0487a827239ea387ae546979a4f9f531e50f67':raise ValueError('Changed pre-manual checkpoint authority')
 pinned_manual=json.loads(manual)['resources']
 if version in pinned_manual and value==pinned_manual[version]:return True
 shared=Path(__file__).with_name('config').joinpath('registered_pre_shared_resources.v1.json').read_bytes()
 if hashlib.sha256(shared).hexdigest()!='9ad17307854bb39f1e18bbe759bd56c82b413ca124720f984724c146e868a7a0':raise ValueError('Changed pre-shared checkpoint authority')
 saved=json.loads(shared)['resources']
 if version in saved and value==saved[version]:return True
 expansion=Path(__file__).with_name('config').joinpath('registered_pre_expansion_resources.v1.json').read_bytes()
 if hashlib.sha256(expansion).hexdigest()!='621462dc966967417fa791474fead5ed67cc94003b314dbdfac223e12e72c792':raise ValueError('Changed pre-expansion checkpoint authority')
 saved_expansion=json.loads(expansion)['resources']
 if version in saved_expansion and value==saved_expansion[version]:return True
 correction=Path(__file__).with_name('config').joinpath('registered_pre_correction_resources.v1.json').read_bytes()
 if hashlib.sha256(correction).hexdigest()!='c636074977661e60149ed61bac50bca815cfc2ab4ff6065b5b06761c207b6435':raise ValueError('Changed pre-correction checkpoint authority')
 pinned_correction=json.loads(correction)['resources']
 if version in pinned_correction and value==pinned_correction[version]:return True
 raw_checkpoint=Path(__file__).with_name('config').joinpath('registered_pre_minilm_resources.v1.json').read_bytes()
 if hashlib.sha256(raw_checkpoint).hexdigest()!='4cadbbb5fc21fa8d06857685b43b8aa5793dcf94290e833b52e5218a4165a9f0':raise ValueError('Changed pre-MiniLM checkpoint authority')
 checkpoint=json.loads(raw_checkpoint)['resources']
 if version in checkpoint and checkpoint[version]==value:return True
 new=Path(__file__).with_name('config').joinpath('registered_general_historical_resources.v1.json').read_bytes()
 if hashlib.sha256(new).hexdigest()!='d066b6d628803765b15946e49f849e2f515b21124e114ac527320185c10c1dd5':raise ValueError('Changed general-request archive identity')
 prior=json.loads(new)['resources']
 if version in prior and prior[version]==value:return True
 raw=Path(__file__).with_name('config').joinpath('registered_practical_historical_resources.v1.json').read_bytes()
 if hashlib.sha256(raw).hexdigest()!='ea9ebdbd89f805fb256a99fbe703201da8803f1b5cd3ef959bcdd8cb19280855':raise ValueError('Changed registered archive identity')
 pinned=json.loads(raw)['resources']
 return version in pinned and value==pinned[version]
