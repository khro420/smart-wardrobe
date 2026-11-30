"""Harmless CPU argument-boundary tests; no pretrained models/tokenizers."""
import pytest
import torch
from scripts.recommender_language_batch_safety import ram_forward_hook,case_record

class Boundary(torch.nn.Module):
    def forward(self,input_ids,attention_mask=None):return input_ids,attention_mask

def test_memory_telemetry_does_not_replace_forward_args():
    calls=[];module=Boundary()
    h=module.register_forward_pre_hook(ram_forward_hook(lambda:calls.append('checked') or {'available':8*2**30}))
    try:
        ids=torch.tensor([1,2]);mask=torch.tensor([1,1]);a,b=module(input_ids=ids,attention_mask=mask)
        assert a is ids and b is mask and calls==['checked']
    finally:h.remove()

def test_original_dict_return_reproduces_failure_without_nlp_inference():
    module=Boundary();h=module.register_forward_pre_hook(lambda *_:{'available':8*2**30})
    try:
        with pytest.raises(TypeError,match='multiple values'):module(input_ids=torch.tensor([1]))
    finally:h.remove()

def test_resource_refusal_prevents_forward_and_hook_removal_is_explicit():
    module=Boundary();calls=[]
    def refuse():raise RuntimeError('RAM floor breached')
    h=module.register_forward_pre_hook(ram_forward_hook(refuse))
    try:
        with pytest.raises(RuntimeError,match='RAM floor'):module(input_ids=torch.tensor([1]))
    finally:h.remove()
    assert not module._forward_pre_hooks


@pytest.mark.parametrize('protocol',[None,{'kind':'explicit_context_choice'}])
def test_planned_and_observed_assistance_have_distinct_names(protocol):
    frozen=dict(id='case',raw='an outfit for work',assistance=protocol,expected={'status':'ready'})
    result=case_record(frozen,assisted_result={'kind':'simulated','offered':False})
    assert result['assistance']==protocol
    assert result['assisted_result']['offered'] is False
    result['expected']['status']='pending'
    assert frozen['expected']['status']=='ready'


@pytest.mark.parametrize('field',['id','raw','expected','assistance'])
def test_observations_cannot_overwrite_frozen_inputs(field):
    with pytest.raises(ValueError,match='overwrite frozen'):
        case_record({field:'original'},**{field:'changed'})
