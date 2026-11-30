"""Versioned current-outfit axis binding; same consolidated assembler/models."""
from . import review_request_consolidated as source
from copy import deepcopy
import re
VERSION='outfit-review-request-1.2.1'
digest=source.digest

def bind_current_axes(value):
    """Recover only a complete, named-axis relationship question.

    This source-only frame also permits honest replay when a historical result
    retained the refused clause but not spaCy token telemetry. It supplies no
    model scores, event, condition or target, and cannot swallow other content.
    """
    result=deepcopy(value);remaining=[]
    for row in result['unresolved']:
        raw=row['source']['text']
        match=re.fullmatch(r'\s*(?:(?:do|would|could|can)\s+)?(?:the\s+|my\s+|our\s+|these\s+)?(colou?rs|styles|patterns)\s+(match|coordinate|work\s+(?:well\s+)?together)\s*\??\s*',raw,re.I)
        if row['kind']!='appearance_scope' or not match:remaining.append(row);continue
        axis=source.AXES[match[1].lower().removesuffix('s')]
        result['intents'].append(dict(kind=axis,covered=True,source=deepcopy(row['source'])))
        result['comparison_scopes'].append(dict(source=deepcopy(row['source']),kinds=[axis],kind='whole_outfit',selectors=[]))
        result['semantic_evidence'].append(dict(source=deepcopy(row['source']),prediction=None,source_witness=True,rule='current_outfit_named_axis_question_v1',inference='deterministic_source_frame_not_model_prediction'))
    result['unresolved']=remaining;result['fully_interpreted']=not remaining
    result['identity_sha256']=digest({k:v for k,v in result.items() if k!='identity_sha256'})
    return result

def interpret(goal,occasion,requirements,**controls):
    value=source.interpret(goal,occasion,requirements,**controls,_version=VERSION,_axis_reference=True)
    return validate(bind_current_axes(value),value['sources'])

def replay_retained(value):
    """Versioned deterministic rebind, never relabelled as fresh inference."""
    if value['version'] not in (source.VERSION,VERSION):raise ValueError('Unsupported retained request version')
    source.validate(value,value['sources'],expected_version=value['version'])
    value=deepcopy(value);value['version']=VERSION
    return validate(bind_current_axes(value),value['sources'])

def validate(value,sources):return source.validate(value,sources,expected_version=VERSION)
