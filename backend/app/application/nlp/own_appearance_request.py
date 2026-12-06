"""Bounded own-appearance speech acts; never an occasion or garment fact."""
import re

STYLES = r'(smart[ -]casual|casual|sporty|formal|classic|vintage|streetwear|minimal)'
FRAME = re.compile(
    r"\s*(?:(?:i (?:want|would like) to (?:wear|dress|look))|"
    r"(?:i(?:'d| would) like to (?:wear|dress|look))|"
    r"(?:i feel like wearing)|(?:(?:please )?(?:recommend|suggest|choose|pick) (?:something|an outfit)))"
    r'\s+(?:in\s+)?'+STYLES+r'(?:\s+(?:clothes|clothing|outfit|style|look))?\s*[.!?]?\s*', re.I)


def own_style(text):
    match = FRAME.fullmatch(text)
    if match is None:
        return None
    a,b = match.span(1)
    return dict(value=match[1].casefold().replace('-', ' '),start=a,end=b)
