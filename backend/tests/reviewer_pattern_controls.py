"""Two genuine request replays; separately labelled reported/planned CPU controls."""
from pathlib import Path
from copy import deepcopy
import json
from app.application.outfit_review import review_request_v124 as reader,review_requirement_source
from tests.test_outfit_review_request_understanding import parsed


def controls():
    rows=json.loads((Path(__file__).parent/'fixtures/reviewer_pattern_manual.json').read_text(encoding='utf8'))['cases']
    for r in rows:r['request']=reader.replay_retained(r['request'])
    return rows


def source_control(raw,id):
    row=deepcopy(controls()[0]);q=row['request'];s=dict(field='goal',start=0,end=len(raw),text=raw)
    q.update(version=reader.parent.VERSION,sources=dict(goal=raw,occasion='',requirements=''),intents=[],clauses=[],occasions=[],comparison_scopes=[],appearance_targets=[],restrictions=[],semantic_evidence=[],components=[dict(source=s,speech_act='SYNTHETIC_SOURCE_CONTROL')],unresolved=[dict(source=s,kind='appearance_scope',reason='Explicit source control, no retained syntax or model prediction')],fully_interpreted=False)
    q['identity_sha256']=reader.digest({k:v for k,v in q.items() if k!='identity_sha256'});row.update(id=id,sources=q['sources'],request=reader.replay_retained(q),evidence='Deterministic development control; not a retained genuine submission or fresh NLP result')
    return row


def development_controls():
    rows=[source_control(raw,id) for id,raw in [
        ('REPORTED03','Does this outfit look too busy?'),('REPORTED04','How can I make this outfit look less busy?'),
        ('REPORTED05','How can I improve the pattern combination without changing my shirt?'),
        ('DEV_COMBINED','Do the colours and patterns of my outfit work well together?')]]
    for optional,raw,id in [(True,'I would prefer plain trousers.','DEV_OPTIONAL'),(False,'I must wear a plain shirt. Does my outfit meet that requirement?','DEV_REQUIRED')]:
        row=source_control(raw,id);q=row['request'];clause=raw if optional else raw[:raw.index('.')+1]
        annotations=[('PRON','I','nsubj',2),('AUX','would' if optional else 'must','aux',2),('VERB','prefer' if optional else 'wear','ROOT',2)]
        if optional:annotations += [('ADJ','plain','amod',4),('NOUN','trousers','dobj',2),('PUNCT','.','punct',2)]
        else:annotations += [('DET','a','det',5),('ADJ','plain','amod',5),('NOUN','shirt','dobj',2),('PUNCT','.','punct',2)]
        doc=parsed(clause,annotations,2);document,reason=review_requirement_source.compile(clause,doc,optional=optional);assert document,reason
        s=dict(field='goal',start=0,end=len(clause),text=clause);q.update(clauses=[dict(source=s,document=document,original_compilation=None,optional=optional)],intents=[dict(kind='desired_appearance' if optional else 'clothing_requirement',covered=True,source=s)],unresolved=[],fully_interpreted=True)
        q['identity_sha256']=reader.digest({k:v for k,v in q.items() if k!='identity_sha256'});reader.validate(q,q['sources']);rows.append(row)
    raw='Would this outfit be suitable for a presentation I am giving?'
    annotations=[('AUX','would','aux',3),('DET','this','det',2),('NOUN','outfit','nsubj',3),('AUX','be','ROOT',3),('ADJ','suitable','acomp',3),('ADP','for','prep',4),('DET','a','det',7),('NOUN','presentation','pobj',5),('PRON','I','nsubj',10),('AUX','be','aux',10),('VERB','give','relcl',7),('PUNCT','?','punct',3)]
    def unavailable(*a):raise ValueError('No model evidence in independently labelled dependency control')
    q=reader.interpret(raw,'','',parser=lambda _:parsed(raw,annotations,3),compiler=unavailable,classifier=unavailable,occasion_reader=unavailable)
    row=deepcopy(controls()[0]);row.update(id='DEV_PRESENTER',sources=q['sources'],request=q,evidence='Synthetic dependency control, not real NLP validation');rows.append(row)
    return rows
