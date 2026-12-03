"""Versioned review request; preserves 1.3.0 reader and source evidence."""
from copy import deepcopy
from . import review_request_v131 as parent
from .review_request import digest
VERSION='outfit-review-request-1.3.2'

def validate(value,sources):
    if value.get('version')!=VERSION or value.get('identity_sha256')!=digest({k:v for k,v in value.items() if k!='identity_sha256'}):
        raise ValueError('Review request identity changed')
    old=deepcopy(value);old['version']=parent.VERSION;old['identity_sha256']=digest({k:v for k,v in old.items() if k!='identity_sha256'})
    parent.validate(old,sources)
    return value

def _interpret(goal,occasion,requirements,**controls):
    from . import shared_occasion_adapter_v3 as shopping_adapter
    controls.setdefault('event_reader',shopping_adapter.events)
    result=deepcopy(parent._interpret(goal,occasion,requirements,**controls));result['version']=VERSION
    result['identity_sha256']=digest({k:v for k,v in result.items() if k!='identity_sha256'})
    return validate(result,result['sources'])

def interpret(goal,occasion,requirements,**controls):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_interpret(goal,occasion,requirements,**controls))
