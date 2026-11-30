"""Explicit CPU dependency/semantic doubles. Never real model accuracy."""
from copy import deepcopy
from tests.test_outfit_review_request_understanding import parsed
from app.application.outfit_review import review_request_v127 as reader,review_intent_semantics as semantics
CONTROLS={
 'alternative':("Would my trousers look better with a plain shirt?",3,[('AUX','would','aux',3),('PRON','my','poss',2),('NOUN','trousers','nsubj',3),('VERB','look','ROOT',3),('ADJ','good','acomp',3),('ADP','with','prep',3),('DET','a','det',8),('ADJ','plain','amod',8),('NOUN','shirt','pobj',5),('PUNCT','?','punct',3)]),
 'colour_link':("Do the blue tones in my shirt and trousers help them match?",9,[('AUX','do','aux',9),('DET','the','det',3),('ADJ','blue','amod',3),('NOUN','tone','nsubj',9),('ADP','in','prep',3),('PRON','my','poss',6),('NOUN','shirt','pobj',4),('CCONJ','and','cc',6),('NOUN','trousers','conj',6),('VERB','help','ROOT',9),('PRON','they','nsubj',11),('VERB','match','ccomp',9),('PUNCT','?','punct',9)]),
 'appreciation_goal':("I like my shirt, but I want the overall outfit to look smarter.",1,[('PRON','I','nsubj',1),('VERB','like','ROOT',1),('PRON','my','poss',3),('NOUN','shirt','dobj',1),('PUNCT',',','punct',1),('CCONJ','but','cc',1),('PRON','I','nsubj',7),('VERB','want','conj',1),('DET','the','det',10),('ADJ','overall','amod',10),('NOUN','outfit','dobj',7),('PART','to','aux',12),('VERB','look','xcomp',7),('ADJ','smart','acomp',12),('PUNCT','.','punct',1)]),
 'keep_both':("Can I make this outfit look less busy while keeping both garments?",2,[('AUX','can','aux',2),('PRON','I','nsubj',2),('VERB','make','ROOT',2),('DET','this','det',4),('NOUN','outfit','dobj',2),('VERB','look','xcomp',2),('ADV','less','advmod',7),('ADJ','busy','acomp',5),('SCONJ','while','mark',9),('VERB','keep','advcl',2),('DET','both','det',11),('NOUN','garment','dobj',9),('PUNCT','?','punct',2)]),
 'keep_colours':("I want a cleaner look without changing the colours.",1,[('PRON','I','nsubj',1),('VERB','want','ROOT',1),('DET','a','det',4),('ADJ','clean','amod',4),('NOUN','look','dobj',1),('ADP','without','prep',1),('VERB','change','pcomp',5),('DET','the','det',8),('NOUN','colour','dobj',6),('PUNCT','.','punct',1)]),
 'interviewer':("Would this be too casual if I were interviewing someone?",2,[('AUX','would','aux',2),('PRON','this','nsubj',2),('AUX','be','ROOT',2),('ADV','too','advmod',4),('ADJ','casual','acomp',2),('SCONJ','if','mark',8),('PRON','I','nsubj',8),('AUX','be','aux',8),('VERB','interview','advcl',2),('PRON','someone','dobj',8),('PUNCT','?','punct',2)]),
 'existential':("I need at least one plain garment in my outfit.",1,[('PRON','I','nsubj',1),('VERB','need','ROOT',1),('ADV','at','advmod',4),('ADV','least','advmod',4),('NUM','one','nummod',6),('ADJ','plain','amod',6),('NOUN','garment','dobj',1),('ADP','in','prep',6),('PRON','my','poss',9),('NOUN','outfit','pobj',7),('PUNCT','.','punct',1)]),
 'sleeves_permission':("My shirt must have short sleeves, but the trousers can have any pattern.",3,[('PRON','my','poss',1),('NOUN','shirt','nsubj',3),('AUX','must','aux',3),('VERB','have','ROOT',3),('ADJ','short','amod',5),('NOUN','sleeve','dobj',3),('PUNCT',',','punct',3),('CCONJ','but','cc',3),('DET','the','det',9),('NOUN','trousers','nsubj',11),('AUX','can','aux',11),('VERB','have','conj',3),('DET','any','det',13),('NOUN','pattern','dobj',11),('PUNCT','.','punct',3)]),
 'preference_acceptance':("I would rather wear plain trousers, but checked trousers are fine too.",3,[('PRON','I','nsubj',3),('AUX','would','aux',3),('ADV','rather','advmod',3),('VERB','wear','ROOT',3),('ADJ','plain','amod',5),('NOUN','trousers','dobj',3),('PUNCT',',','punct',3),('CCONJ','but','cc',3),('ADJ','checked','amod',9),('NOUN','trousers','nsubj',10),('AUX','be','conj',3),('ADJ','fine','acomp',10),('ADV','too','advmod',10),('PUNCT','.','punct',3)]),
 'partial_role':("I want to keep my striped shirt and look more professional for a presentation.",1,[('PRON','I','nsubj',1),('VERB','want','ROOT',1),('PART','to','aux',3),('VERB','keep','xcomp',1),('PRON','my','poss',6),('ADJ','striped','amod',6),('NOUN','shirt','dobj',3),('CCONJ','and','cc',3),('VERB','look','conj',3),('ADV','more','advmod',10),('ADJ','professional','acomp',8),('ADP','for','prep',8),('DET','a','det',13),('NOUN','presentation','pobj',11),('PUNCT','.','punct',1)]),
 'attendee':("I am just attending a presentation, not giving one. Is this outfit okay?",3,[('PRON','I','nsubj',3),('AUX','be','aux',3),('ADV','just','advmod',3),('VERB','attend','ROOT',3),('DET','a','det',5),('NOUN','presentation','dobj',3),('PUNCT',',','punct',3),('PART','not','neg',8),('VERB','give','conj',3),('PRON','one','dobj',8),('PUNCT','.','punct',3),('AUX','be','ROOT',11),('DET','this','det',13),('NOUN','outfit','nsubj',11),('ADJ','okay','acomp',11),('PUNCT','?','punct',11)]),
}


CONTROLS.update({
 'opinion':("Something feels a bit off about my outfit. What do you think?",1,[('PRON','something','nsubj',1),('VERB','feel','ROOT',1),('DET','a','det',3),('NOUN','bit','npadvmod',4),('ADJ','off','acomp',1),('ADP','about','prep',4),('PRON','my','poss',7),('NOUN','outfit','pobj',5),('PUNCT','.','punct',1),('PRON','what','dobj',12),('AUX','do','aux',12),('PRON','you','nsubj',12),('VERB','think','ROOT',12),('PUNCT','?','punct',12)]),
 'complement':("Would you say these pieces complement each other?",2,[('AUX','would','aux',2),('PRON','you','nsubj',2),('VERB','say','ROOT',2),('DET','these','det',4),('NOUN','piece','nsubj',5),('VERB','complement','ccomp',2),('DET','each','det',7),('PRON','other','dobj',5),('PUNCT','?','punct',2)]),
 'decision':("Is there anything worth changing, or should I keep it as it is?",0,[('AUX','be','ROOT',0),('PRON','there','expl',0),('PRON','anything','nsubj',0),('ADJ','worth','acomp',0),('VERB','change','xcomp',3),('PUNCT',',','punct',0),('CCONJ','or','cc',0),('AUX','should','aux',9),('PRON','I','nsubj',9),('VERB','keep','conj',0),('PRON','it','dobj',9),('ADP','as','prep',9),('PRON','it','nsubj',13),('AUX','be','pcomp',11),('PUNCT','?','punct',0)])})


def unavailable(*a,**kw):raise ValueError('No retained generation evidence; no model execution')


def interpret(name):
    raw,root,rows=CONTROLS[name];doc=parsed(raw,rows,root)
    for t in doc:
        if t.lower_ in ('smarter','cleaner'):t.tag_='JJR'
        if t.lower_.endswith('ing'):t.tag_='VBG'
        elif t.dep_=='conj' and t.pos_=='VERB':t.tag_='VB'
    if name=='attendee':doc.sents=[doc[:11],doc[11:]]
    if name=='opinion':doc.sents=[doc[:9],doc[9:]]
    def classify(text):return dict(version=semantics.VERSION,source=text,source_sha256=reader.digest(text),hypotheses_sha256=reader.digest(semantics.HYPOTHESES),entailed=['general_appearance'],model={'CPU_SEMANTIC_DOUBLE':True})
    return reader.interpret(raw,'','',parser=lambda _:doc,compiler=unavailable,classifier=classify,occasion_reader=unavailable)



def exposed_controls():
    import json
    from pathlib import Path
    from tests.reviewer_conversation_validation import replay
    from tests.reviewer_conditional_controls import controls as prior
    garments=deepcopy(prior()[0]['garments'])
    rows=json.loads(Path(__file__).with_name('fixtures').joinpath('reviewer_conversation_exposed.json').read_text(encoding='utf8'))['cases']
    return [dict(id=r['id'],sources={k:r[k] for k in ('goal','occasion','requirements')},request=replay(r),garments=deepcopy(garments),layers=[],verification='One real CPU batch retained-output replay after correction; not fresh post-fix model accuracy') for r in rows]


def controls():
    from tests.reviewer_conditional_controls import controls as earlier
    g=deepcopy(earlier()[0]['garments'])
    return [dict(id='CPU_'+name,sources=q['sources'],request=q,garments=deepcopy(g),layers=[],verification='Manually annotated dependency/semantic software control, no model accuracy claim') for name in CONTROLS for q in [interpret(name)]]
