"""Explicitly versioned source mapping for the consolidated consumers only."""
from .compositional_input_v1 import normalize as previous
import re
from app.domain.value_objects.garment_description_evidence import CANONICAL_ENUMS

VERSION = 'consolidated-source-map-1.0.0'
# Deliberately closed nonword inventory, not fuzzy matching of arbitrary prose.
# Unknown spellings continue through the ordinary clarification path.
NONWORDS = dict(shoping='shopping', interveiw='interview', casul='casual',
    sportty='sporty', blak='black', trouesrs='trousers', sleevless='sleeveless',
    cottn='cotton', dennim='denim', strpe='stripe', florral='floral',
    vntage='vintage', formmal='formal', necklne='neckline', slleeve='sleeve',
    collrless='collarless', plian='plain', whte='white', greyy='grey',
    weddng='wedding', presentaton='presentation')
VOCABULARY = frozenset(w for values in CANONICAL_ENUMS.values() for value in values
    for w in re.findall('[a-z]+',value)) | {'shopping','interview','wedding','presentation','neckline','sleeve'}


def one_edit(left,right):
    if len(left)==len(right):
        mismatch=[i for i,(a,b) in enumerate(zip(left,right)) if a!=b]
        return len(mismatch)==1 or (len(mismatch)==2 and mismatch[1]==mismatch[0]+1
            and left[mismatch[0]]==right[mismatch[1]] and left[mismatch[1]]==right[mismatch[0]])
    if len(left)>len(right):left,right=right,left
    return len(right)==len(left)+1 and any(right[:i]+right[i+1:]==left for i in range(len(right)))


def correct_nonwords(value):
    raw=value['original_text']
    text=value['normalized_text'];mapping=value['character_map']
    protected=[m.span() for m in re.finditer(r'"(?:[^"\\]|\\.)*"',text)]
    for match in reversed(list(re.finditer(r'\b[a-z]+\b',text,re.I))):
        word=match[0].casefold();replacement=NONWORDS.get(word)
        if replacement is None or any(match.start()<b and match.end()>a for a,b in protected):continue
        candidates={v for v in VOCABULARY if one_edit(word,v)}
        if word in VOCABULARY or candidates!={replacement}:continue
        a,b=match.span();points=mapping[a:b];start=min(p[0] for p in points);end=max(p[1] for p in points)
        value['transformations'].append(dict(stage='consolidated_typo_v1',rule='unique_supported_nonword',
            raw_start=start,raw_end=end,raw_text=raw[start:end],stage_start=a,stage_end=b,
            before=word,after=replacement,candidates=sorted(candidates)))
        text=text[:a]+replacement+text[b:]
        mapping=mapping[:a]+[[start,end] for _ in replacement]+mapping[b:]
    if len(value['transformations'])>128:
        from app.domain.value_objects.attribute_conditions import AttributeRequestError
        raise AttributeRequestError('EncodingLimitExceeded','consolidated_normalization_budget')
    value.update(normalized_text=text,character_map=mapping)
    value['version'] = VERSION
    return value


def normalize(raw):
    value=correct_nonwords(previous(raw))
    if len(value['normalized_text'])>500:
        from app.domain.value_objects.attribute_conditions import AttributeRequestError
        raise AttributeRequestError('EncodingLimitExceeded','consolidated_normalization_budget')
    return value


def normalize_review(raw):
    """Reviewer keeps its own syntax, case and punctuation, not Assistant edits."""
    if type(raw) is not str or len(raw)>3000:
        raise ValueError('Invalid Reviewer source')
    value=dict(version=VERSION,original_text=raw,normalized_text=raw,
        character_map=[[i,i+1] for i in range(len(raw))],transformations=[])
    return correct_nonwords(value) if len(raw)<=500 else value
