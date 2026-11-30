"""Immutable, explicitly selected preload budgets; no environment configuration.

The experimental budget is an offline trial, not a validated resource minimum.
This module performs no monitoring, model loading, or authorization itself.
"""
from dataclasses import dataclass, asdict
import ctypes
import math
import time
import re


@dataclass(frozen=True)
class PreloadPolicy:
    name: str
    ram_gib: float
    commit_gib: float = 0
    free_vram_mib: int = 0
    stability_seconds: int = 0
    max_ram_drop_gib: float = 0


PRODUCTION = PreloadPolicy('production-qwen3vl-8gib', 8)
OFFLINE_INITIAL = PreloadPolicy('qwen35-2b-initial-conservative', 8, 0, 3584)
OFFLINE_EXPERIMENTAL = PreloadPolicy('qwen35-2b-experimental-7gib-v1', 7, 6, 3584, 10, 0.5)
QWEN35_SHA = 'aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223'
C1_PROFILE = 'source_separated_commentary_c1'
C1_CASES = ('A01','R01','U01')


def validate_c1_record(policy, approval, case):
    """C1-only expiry and scope checks; A4's existing contract is unchanged.

    The offline adapter independently matches the entire binding to its freshly
    prepared source/prompt/settings. The shared guard checks this scope again.
    """
    if (policy != OFFLINE_EXPERIMENTAL or approval.get('resource_profile') != policy.name or case not in C1_CASES
        or approval.get('cases') != [case] or type(approval.get('maximum_calls')) is not int
        or approval['maximum_calls'] != 1 or approval.get('mode') != 'feedback'):
        raise PermissionError('C1 requires the experimental policy and exactly one explicitly approved frozen case')
    issued=approval.get('issued_at');expires=approval.get('expires_at');now=time.time()
    if (not number(issued) or not number(expires) or not issued <= now < expires
        or not 0 < expires-issued <= 900):
        raise PermissionError('Missing, invalid or expired C1 authorization (maximum15minutes)')
    experiment=approval.get('experiment_id')
    if not isinstance(experiment,str) or not experiment.isalnum() or not 1<=len(experiment)<=64:
        raise PermissionError('Distinct bounded C1 experiment identity required')
    binding=approval.get('binding')
    if (not isinstance(binding,dict) or binding.get('feedback_profile') != C1_PROFILE
        or binding.get('case') != case or binding.get('experiment_id') != experiment
        or binding.get('model_sha256') != QWEN35_SHA or binding.get('preload_policy') != asdict(policy)):
        raise PermissionError('C1 authorization binding does not match model/profile/resource/experiment scope')
    refs=binding.get('source_identities')
    hashes=[binding.get(k) for k in ('runtime_sha256','input_sha256','resource_profile_sha256','request_settings_sha256','runtime_settings_sha256')]
    if not isinstance(refs,dict) or set(refs)!={'PROOF.json','OCCASION.json'}:
        raise PermissionError('C1 source identity binding required')
    if any(not isinstance(v,str) or re.fullmatch('[0-9a-f]{64}',v) is None for v in [*hashes,*refs.values()]):
        raise PermissionError('Invalid C1 content identity')


def number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def validate_offline(policy):
    if type(policy) is not PreloadPolicy or policy not in (OFFLINE_INITIAL, OFFLINE_EXPERIMENTAL):
        raise ValueError('Unsupported offline preload policy')
    # Dataclass equality alone would equate bools with numeric fields.
    if (not number(policy.ram_gib) or not number(policy.commit_gib)
        or type(policy.free_vram_mib) is not int or type(policy.stability_seconds) is not int
        or not number(policy.max_ram_drop_gib)):
        raise ValueError('Invalid offline preload policy values')


def validate_offline_approval(policy, approval, case, candidate_sha):
    validate_offline(policy)
    cases=C1_CASES if isinstance(approval,dict) and approval.get('feedback_profile')==C1_PROFILE else ('R01','A01')
    if (candidate_sha != QWEN35_SHA or not isinstance(approval, dict)
        or approval.get('stage') != 'A' or approval.get('model') != 'qwen35_2b'
        or approval.get('games_closed') is not True or case not in cases
        or not isinstance(approval.get('cases'), (list, tuple)) or case not in approval['cases']):
        raise PermissionError('Explicit pinned offline Qwen3.5-2B authorization required')
    selected = approval.get('resource_profile')
    if selected is not None and selected != policy.name:
        raise PermissionError('Conflicting resource-policy approval')
    if approval.get('feedback_profile') == C1_PROFILE:
        validate_c1_record(policy,approval,case)
        return # C1's exact single-case scope is separate from the unchanged A4 A01-only experiment.
    if policy == OFFLINE_EXPERIMENTAL and (
        selected != policy.name or approval.get('cases') != ['A01']
        or type(approval.get('maximum_calls')) is not int or approval['maximum_calls'] != 1
        or approval.get('mode') != 'feedback'
        or approval.get('feedback_profile') != 'source_separated_commentary_a4'):
        raise PermissionError('Experimental policy requires separate single-A01 profile-specific approval')


def memory_budget():
    """One fresh Windows physical/commit snapshot, without loading AI libraries."""
    class Memory(ctypes.Structure):
        _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong),
                    *[(n, ctypes.c_ulonglong) for n in ('total_phys', 'avail_phys',
                      'total_commit', 'avail_commit', 'total_virtual', 'avail_virtual', 'extended')]]
    m = Memory(); m.length = ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        raise OSError('Physical/commit memory telemetry unavailable')
    if m.avail_phys > m.total_phys or m.avail_commit > m.total_commit:
        raise ValueError('Contradictory physical/commit memory telemetry')
    return dict(sampled_at=time.monotonic(), available_ram_gib=m.avail_phys / 2**30,
                commit_headroom_gib=m.avail_commit / 2**30)
