"""Evaluation-only PyTorch pre-hook. Never replace the forward arguments."""
from copy import deepcopy


def case_record(case, **observed):
    """Keep prospective annotations distinct from observations, without overrides.

    Annotation keys belong to the frozen plan. Observed assisted results use a
    separate name so a planned assistance protocol cannot collide with them.
    """
    overlap=set(case)&set(observed)
    if overlap:raise ValueError('Observation would overwrite frozen case fields: '+', '.join(sorted(overlap)))
    return {**deepcopy(case),**observed}


def ram_forward_hook(check):
    def guard(*unused):
        check()
        return None
    return guard
