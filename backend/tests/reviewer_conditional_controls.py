"""Manually annotated dependency controls, not new model predictions."""
from copy import deepcopy
from pathlib import Path
import json,re
from tests.test_outfit_review_request_understanding import parsed
from app.application.outfit_review import review_request_v126 as reader

# event tokens: surface, POS, lemma, dependency, head within event.
EVENTS={
 'presenter': [('I','PRON','I','nsubj',2),('am','AUX','be','aux',2),('giving','VERB','give','advcl',-1),('a','DET','a','det',4),('presentation','NOUN','presentation','dobj',2)],
 'informal': [('im','NOUN','im','nsubj',1),('giving','VERB','give','advcl',-1),('a','DET','a','det',3),('presentation','NOUN','presentation','dobj',1)],
 'attendee': [('we','PRON','we','nsubj',2),('are','AUX','be','aux',2),('attending','VERB','attend','advcl',-1),('a','DET','a','det',4),('presentation','NOUN','presentation','dobj',2)],
 'candidate': [('I','PRON','I','nsubj',1),('am','AUX','be','advcl',-1),('an','DET','an','det',4),('interview','NOUN','interview','compound',4),('candidate','NOUN','candidate','attr',1)],
 'interviewer': [('I','PRON','I','nsubj',2),('am','AUX','be','aux',2),('conducting','VERB','conduct','advcl',-1),('an','DET','an','det',4),('interview','NOUN','interview','dobj',2)],
 'athletic': [('I','PRON','I','nsubj',2),('am','AUX','be','aux',2),('playing','VERB','play','advcl',-1),('badminton','NOUN','badminton','dobj',2)],
 'wedding': [('I','PRON','I','nsubj',2),('am','AUX','be','aux',2),('going','VERB','go','advcl',-1),('to','ADP','to','prep',2),('a','DET','a','det',5),('wedding','NOUN','wedding','pobj',3)],
 'library': [('I','PRON','I','nsubj',2),('am','AUX','be','aux',2),('studying','VERB','study','advcl',-1),('in','ADP','in','prep',2),('the','DET','the','det',5),('library','NOUN','library','pobj',3)],
 'cafe': [('I','PRON','I','nsubj',2),('am','AUX','be','aux',2),('meeting','VERB','meet','advcl',-1),('friends','NOUN','friend','dobj',2),('at','ADP','at','prep',2),('a','DET','a','det',6),('cafe','NOUN','cafe','pobj',4)],
 'office': [('I','PRON','I','nsubj',2),('am','AUX','be','aux',2),('working','VERB','work','advcl',-1),('at','ADP','at','prep',2),('the','DET','the','det',5),('office','NOUN','office','pobj',3)],
}
EXPECTED={'presenter':('academic.presentation','presenter'),'informal':('academic.presentation','presenter'),'attendee':('academic.presentation','attendee'),'candidate':('professional.job_interview','candidate'),'interviewer':('professional.job_interview','interviewer'),'athletic':('review.athletic_activity','participant'),'wedding':('ceremony.wedding','unspecified'),'library':('academic.library_study','unspecified'),'cafe':('social.cafe_meetup','unspecified'),'office':('professional.office_day','unspecified')}


def scenario(kind='presenter',*,prefix=False,capital=False,negated=False,subject=None):
    event=deepcopy(EVENTS[kind]);event_root=next(i for i,r in enumerate(event) if r[4]==-1)
    if subject:event[0]=(subject,'PRON',subject,'nsubj',event_root)
    if negated:event.append(('not','PART','not','neg',event_root))
    query=[('is','AUX','be','ROOT',0),('this','DET','this','det',2),('outfit','NOUN','outfit','nsubj',0),('suitable','ADJ','suitable','acomp',0)]
    if prefix:
        e0=1;q0=len(event)+2;rows=[('if','SCONJ','if','mark',e0+event_root)]+[(t,p,l,d,q0 if h==-1 else e0+h) for t,p,l,d,h in event]+[(',','PUNCT',',','punct',q0)]+[(t,p,l,d,q0+h) for t,p,l,d,h in query];root=q0
    else:
        e0=len(query)+1;rows=query+[('if','SCONJ','if','mark',e0+event_root)]+[(t,p,l,d,0 if h==-1 else e0+h) for t,p,l,d,h in event];root=0
    if capital:rows=[(t.upper(),p,l,d,h) for t,p,l,d,h in rows]
    raw=' '.join(r[0] for r in rows).replace(' ,',',')
    doc=parsed(raw,[(p,l,d,h) for _,p,l,d,h in rows],root)
    doc[e0+event_root].tag_='VBG' if event[event_root][0].endswith('ing') else 'VBZ'
    return raw,doc


def unavailable(*a,**kw):raise ValueError('No new model execution; manual dependency control')


def interpreted(kind='presenter',**options):
    raw,doc=scenario(kind,**options)
    context,role=EXPECTED[kind]
    def activity(text):
        v=dict(version='outfit-review-occasion-1.0.0',original_text=text,context=context,role=role,dress_code=None,formality=None,grammar='MANUAL_DEPENDENCY_CONTROL',requirements=[],inferred_dress_code=False,activity_class='athletic_activity')
        v['interpretation_sha256']=reader.digest(v);return v
    return reader.interpret(raw,'','',parser=lambda _:doc,compiler=unavailable,classifier=unavailable,occasion_reader=activity)


def controls():
    rows=json.loads(Path(__file__).with_name('fixtures').joinpath('reviewer_conditional_manual.json').read_text(encoding='utf8'))['cases']
    out=[]
    for row in rows:
        row=deepcopy(row)
        if row['request']['unresolved']:
            row['request']=interpreted('informal');assert row['request']['sources']==row['sources']
            row['verification']='Real user source; manually annotated dependency control. Not new spaCy/MiniLM verification.'
        else:
            row['request']=reader.replay_retained(row['request']);row['verification']='Retained actual interpretation; new deterministic presentation only.'
        out.append(row)
    return out
