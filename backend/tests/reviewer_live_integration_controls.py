"""Seven exposed manual interpretations and explicitly labelled CPU controls.

No final assessment is substituted; the real route and evaluator consume these
interpretations plus the independently submitted disposable test inventory.
"""
from copy import deepcopy
import json
from pathlib import Path
from app.application.outfit_review import review_request_consolidated as reader
from tests.test_reviewer_consolidated import ROWS,retained
from tests.reviewer_hybrid_controls import reconstruct
from tests.test_outfit_review_request_understanding import parsed


def controls():
    rows=json.loads((Path(__file__).parent/'fixtures/reviewer_live_integration_exposed.json').read_text(encoding='utf8'))['cases']
    rows=[{k:deepcopy(v) for k,v in row.items() if k!='saved_feedback'} for row in rows]
    text='Do the colours match, and how can I make this outfit look more formal?'
    # Explicit dependency TEST DOUBLE, not a fresh or retained model prediction.
    syntax=[('AUX','do','aux',3),('DET','the','det',2),('NOUN','colour','nsubj',3),('VERB','match','ROOT',3),('PUNCT',',','punct',3),('CCONJ','and','cc',3),('ADV','how','advmod',9),('AUX','can','aux',9),('PRON','I','nsubj',9),('VERB','make','conj',3),('DET','this','det',11),('NOUN','outfit','dobj',9),('VERB','look','xcomp',9),('ADV','more','advmod',14),('ADJ','formal','acomp',12),('PUNCT','?','punct',3)]
    def missing(*a):raise ValueError('No model execution; this is an explicit deterministic dependency control')
    combined=reader.interpret(text,'','',parser=lambda _:parsed(text,syntax,3),classifier=missing,compiler=missing,occasion_reader=missing)
    rows.append(dict(id='DEV08',kind='Synthetic dependency control for the requested combined sentence; not genuine manual or fresh NLP evidence',sources=combined['sources'],request=combined))
    unsupported,_=retained('A080')
    rows.append(dict(id='DEV09',kind='Retained exposed physical-fit refusal control',sources=unsupported['sources'],request=unsupported))
    row=ROWS['A057'];raw=row['sources']['requirements'];trace=next(t for t in row['trace'] if t['kind']=='syntax' and t['source']==raw)
    prohibition=reader.interpret(raw,'','',parser=lambda _:reconstruct(trace),compiler=missing,classifier=missing,occasion_reader=missing)
    rows.append(dict(id='DEV10',kind='Retained exact syntax supplied in goal field for mandatory-prohibition development control',sources=prohibition['sources'],request=prohibition))
    for row in rows:reader.validate(row['request'],row['sources'])
    return rows
