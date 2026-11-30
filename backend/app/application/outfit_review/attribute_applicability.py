"""Review-only applicability; raw model outputs are never edited."""
VERSION='review-attribute-applicability-1.0.0'
UPPER_FIELDS=frozenset({'neckline','sleeve_length','sleeve_state'})


def applicable(field,role):
    if role=='unknown':return None
    if field in UPPER_FIELDS:return role in ('upper','outerwear','one_piece')
    return True if field in ('pattern','style','colours','silhouette') else None


def presentation(role,raw):
    """A separate view, never a qualified fact or garment mutation."""
    return [dict(attribute=field,prediction=value,applicable=applicable(field,role),
        confirmed=False,reason='Not applicable to this garment role' if applicable(field,role) is False else
        'Garment role needs confirmation' if applicable(field,role) is None else 'Model suggestion; check before confirming')
        for field,value in raw.items()]
