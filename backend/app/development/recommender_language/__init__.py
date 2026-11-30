"""Inactive candidate entry; historical readers stay explicit and unchanged."""

def current_candidate():
    from . import meaning
    return meaning

def conversation_store(**options):
    from .meaning_dialogue import Conversation
    return Conversation(**options)
