"""Deployment patch: retain the established single-parse occasion interpreter."""
from copy import deepcopy
from . import review_request_v127 as parent,review_request_consolidated as assembler

VERSION='outfit-review-request-1.2.8'
digest=parent.digest


def upgrade(value):
    parent.validate(value,value['sources'])
    result=deepcopy(value)
    result.update(version=VERSION,parent_occasion_request_sha256=value['identity_sha256'])
    result['identity_sha256']=digest({k:v for k,v in result.items() if k!='identity_sha256'})
    return validate(result,result['sources'])


def interpret(goal,occasion,requirements,**controls):
    return upgrade(parent.interpret(goal,occasion,requirements,**controls))


def validate(value,sources):
    assembler.validate(value,sources,expected_version=VERSION)
    previous=deepcopy(value);previous['version']=parent.VERSION
    previous['identity_sha256']=digest({k:v for k,v in previous.items() if k!='identity_sha256'})
    parent.validate(previous,sources)
    return value
