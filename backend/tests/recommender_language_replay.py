"""Reconstruct retained annotations. No tokenizer, parser or NLI execution."""
import json
from pathlib import Path
from functools import lru_cache
from spacy.tokens import Doc
from spacy.lang.en import English
from app.development.mixed_wardrobe import semantic_model,semantic_structured
from app.application.nlp.compositional_input_v1 import normalize

BANK=json.loads((Path(__file__).with_name('fixtures')/'recommender_language_retained.json').read_text())

@lru_cache(maxsize=1)
def annotations():
    vocab=English().vocab
    result={}
    for case in BANK['cases']:
        for row in case['syntax']:
            tokens=row['tokens']
            doc=Doc(vocab,words=[t['text'] for t in tokens],spaces=[t['space'] for t in tokens],
                heads=[t['head'] for t in tokens],deps=[t['dep'] for t in tokens],
                pos=[t['pos'] for t in tokens],tags=[t['tag'] for t in tokens],
                lemmas=[t['lemma'] for t in tokens],sent_starts=[t['sent_start'] for t in tokens])
            assert doc.text==row['source']
            result[row['source']]=doc
    return result


def install(monkeypatch):
    def parsed(text):
        if text not in annotations():raise AssertionError('No retained syntax; new model execution forbidden: '+text)
        return annotations()[text]
    classifications={normalize(c['raw'])['normalized_text']:c['nli_unrestricted_prediction'] for c in BANK['cases']}
    def select(analysis):
        text=analysis['normalization']['normalized_text'];context=analysis['context']
        assert text in classifications,'No new classifier execution'
        return {'grounded_candidates':[context] if context!='none' else [],'prediction':context,
            'unrestricted_prediction':classifications[text] if context!='none' else None}
    monkeypatch.setattr(semantic_model,'ready',lambda:True)
    monkeypatch.setattr(semantic_model,'load',lambda:(parsed,None,None))
    monkeypatch.setattr(semantic_structured,'select',select)


def discrepancies(document,expected):
    from tests.test_semantic_structured import projection
    if expected['decision']=='clarify':return [] if document is None else ['Unsupported meaning accepted']
    if document is None:return ['Unexpected refusal']
    p=projection(document);errors=[]
    if p['context']!=expected['context']:errors.append('Context mismatch')
    if expected.get('role') and p['role']!=expected['role']:errors.append('Role mismatch')
    if expected.get('optional') and (not p['optional'] or set(p['optional']['predicates'][0]['values'])!=set(expected['optional_values'])):errors.append('Optional mismatch')
    for predicate in expected.get('predicates',[]):
        if not any(g['role']==predicate['role'] and any(c['attribute']==predicate['attribute'] and set(c['values'])==set(predicate['values']) for c in g['predicates']) for g in p['hard']):errors.append('Missing scoped predicate')
    if expected.get('negative_category') and not any(g['quantifier']=='none' and any(c['attribute']=='category' and expected['negative_category'] in c['values'] for c in g['predicates']) for g in p['hard']):errors.append('Exclusion mismatch')
    return errors
