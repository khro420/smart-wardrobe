"""Retained observations only; no pretrained parser, tokenizer or model call."""
from pathlib import Path
from functools import lru_cache
import json
from spacy.lang.en import English
from spacy.tokens import Doc
from app.development.recommender_language import evaluation

FIXTURES=Path(__file__).parent/'fixtures'
BANK=json.loads((FIXTURES/'recommender_meaning_retained.json').read_text(encoding='utf-8'))
CORRECTIONS=json.loads((FIXTURES/'recommender_measurement_repairs.json').read_text())
CASES,LEDGER=evaluation.annotation_overlay(BANK['cases'],CORRECTIONS)
BY_ID={r['id']:r for r in CASES}
for r in CASES:
    chain=[];parent=r['parent']
    while parent:chain.append(BY_ID[parent]['raw']);parent=BY_ID[parent]['parent']
    r['ancestor_sources']=chain

@lru_cache(None)
def documents():
    vocab=English().vocab;out={}
    for r in CASES:
        ts=r['tokens'];out[r['id']]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    return out

def row(ident):return BY_ID[ident]
