"""Account for semantic content separately from harmless grammatical scaffolding.

This is not a stopword bypass: operators and unknown content remain unresolved.
The ledger is inspectable even when one unit needs clarification.
"""
from app.domain.value_objects.attribute_conditions import AttributeRequestError

class Clarification(AttributeRequestError):
    def __init__(self,ledger):
        self.ledger=ledger
        self.unresolved=[r for r in ledger if r['kind']=='unresolved']
        super().__init__('SemanticClarification','semantic_unresolved_units')

def finish(doc,coverage,speech,meaningful,*,allow_request_frames=False):
    ledger=[]
    for token in doc:
        sources=[s for s in coverage if s['start']<=token.idx<token.idx+len(token)<=s['end']]
        kind='meaning';reason=','.join(sorted({s['reason'] for s in sources}))
        if not sources:
            reason='unaccounted_content';kind='unresolved'
            if token.is_punct or token.is_space:kind,reason='grammar','punctuation'
            elif token.dep_=='aux' and token.lower_ in ('must','shall') and token.head.lemma_=='be' and any(
                s['reason']=='dependency_bound_attribute' and s['start']<=t.idx<t.idx+len(t)<=s['end']
                for t in token.head.subtree for s in coverage):
                kind,reason='meaning','mandatory_strength_on_bound_clothing_predicate'
            elif token.lower_ in ('or','not','no','never','except','without','if','unless','whether','than','might','maybe','perhaps','possibly','must','shall','either','both','all','every','another','other','different') or token.dep_=='neg':pass
            elif token.pos_ in ('DET','PRON','AUX','ADP','CCONJ','SCONJ','PART'):kind,reason='grammar','grammatical_link'
            elif token.lemma_.lower() in speech or token.lower_ in speech:kind,reason='speech_act','recognized_request_frame'
            elif allow_request_frames and meaningful and token.lemma_=='select' and token.pos_=='VERB' and any(c.dep_ in ('dobj','obj') and c.lemma_ in ('outfit','clothes','clothing') for c in token.children):
                kind,reason='speech_act','select_outfit_request'
            elif allow_request_frames and meaningful and token.lower_=='so' and token.dep_=='advmod' and token.head.lemma_ in speech and token.i>0 and doc[token.i-1].text in (',',';'):
                kind,reason='discourse','request_link_after_stated_context'
            elif meaningful and token.dep_=='advmod' and token.lemma_ in ('really','just','actually') and token.head.lemma_ in speech:
                kind,reason='discourse','request_emphasis_no_clothing_predicate'
            elif meaningful and token.lower_=='now' and token.dep_=='advmod' and token.head.lemma_ in speech|{'prefer','love','wish'}:
                kind,reason='context_detail','stated_turn_time_no_clothing_predicate'
            elif meaningful and token.lemma_=='thanks' and token.dep_ in ('intj','ROOT') and not list(token.children):
                kind,reason='discourse','courtesy_only'
        row=dict(start=token.idx,end=token.idx+len(token),text=token.text,kind=kind,reason=reason)
        ledger.append(row)
        if not sources and kind!='unresolved':coverage.append(dict(start=row['start'],end=row['end'],reason=reason))
    if any(r['kind']=='unresolved' for r in ledger):raise Clarification(ledger)
    return ledger
