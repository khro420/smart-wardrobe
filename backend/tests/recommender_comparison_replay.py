"""Native annotations from the completed real batch; no model re-execution."""
import json
from pathlib import Path
from functools import lru_cache
from spacy.tokens import Doc
from spacy.lang.en import English

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_language_comparison_retained.json').read_text())

@lru_cache(None)
def documents():
    vocab=English().vocab;out={}
    for case in BANK['cases']:
        ts=case['tokens'];out[case['id']]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    return out

def run(case,reader):return reader.interpret(case['raw'],documents()[case['id']],nli_prediction=case['nli'])
