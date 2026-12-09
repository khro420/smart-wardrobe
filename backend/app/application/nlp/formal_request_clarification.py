"""Typed correction metadata; old specialist refusal behaviour is preserved."""
from copy import deepcopy
from .specialist_clarification import refusal as previous


def refusal(error, raw):
    value = previous(error, raw)
    detail = getattr(error, 'clarification', None)
    if isinstance(detail, dict) and detail.get('version') == 'formal-request-clarification-1.0.0':
        value['clarification'] = deepcopy(detail)
    return value
