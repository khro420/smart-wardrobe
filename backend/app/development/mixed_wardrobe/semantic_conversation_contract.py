"""Additive grammatical relations; all earlier interpretation readers retained."""
VERSION='mixed-hybrid-semantic-selection-1.4.2'
PROFILE='local_semantic_nlp_conversation_v1'
GRAMMAR='hybrid-semantic-intent-1.4.2'
GRAMMAR_SHA256='094b815a5b8bbe03ba48819343948d077fbbe803c7af479601ee12fdc3d8906f'

def base(version):
    from .semantic_appearance_contract import base as previous
    return previous(version)

def owns(version):
    from .semantic_appearance_contract import owns as previous
    return base(version)==VERSION or previous(version)
