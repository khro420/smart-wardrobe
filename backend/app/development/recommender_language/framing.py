"""Event participants, role aliases and speech scaffolding; no clothing facts."""
from app.development.mixed_wardrobe.semantic_model import _actor

PEOPLE={'friend','mate','buddy','pal','partner','classmate','colleague','family'}
ROLE={'candidate':'candidate','applicant':'candidate','interviewee':'candidate','interviewer':'interviewer','presenter':'presenter','attendee':'attendee','guest':'guest','bride':'bride','groom':'groom','graduate':'graduate','bridesmaid':'bridesmaid','groomsman':'groomsman'}

def wearer_actor(token):
    for node in [token,*token.ancestors]:
        actors=[t for t in node.children if t.dep_ in ('nsubj','nsubjpass')]
        if not actors:continue
        if all(t.lower_ in ('i','we') for t in actors):return True
        if all(t.lemma_ in ('clothes','clothe','clothing','outfit') for t in actors) and node.dep_ in ('xcomp','ccomp') and node.head.lemma_ in ('need','want','give','choose','suggest','recommend'):continue
        return False
    return None

def role_bindings(doc,context):
    result=[]
    for t in doc:
        if t.lemma_ in ROLE:
            direct=t.dep_ in ('attr','appos') or t.dep_=='pobj' and t.head.lemma_=='as'
            # Frozen explicit role names remain supported; aliases need an
            # actual wearer-role relation, not another participant's title.
            alias=t.lemma_ in ('applicant','interviewee')
            if (not alias or direct) and wearer_actor(t) is not False:result.append((ROLE[t.lemma_],t))
        if t.lemma_=='audience' and context=='academic.presentation':
            node=t.head if t.dep_=='compound' and t.head.lemma_=='member' else t
            if node.dep_=='pobj' and node.head.lemma_ in ('as','in') and _actor(node) is not False:
                result.extend([('attendee',t),*([('attendee',node)] if node!=t else [])])
    return result

def social(verb):
    peers=[t for t in verb.subtree if t.lemma_ in PEOPLE and (t.dep_ in ('dobj','obj') and t.head==verb or t.dep_=='pobj' and t.head.lemma_=='with' and t.head.head==verb)]
    valid=verb.lemma_ in ('join','meet','see','hang','chill') or verb.lemma_=='catch' and any(c.dep_=='prt' and c.lower_=='up' for c in verb.children)
    return peers if valid and _actor(verb) is not False else []

def fallback_events(doc):
    result=[]
    for t in doc:
        if t.lemma_=='shop' and t.pos_=='NOUN' and t.dep_=='pobj' and t.head.lemma_ in ('to','at','in') and t.head.head.lemma_ in ('go','head','be','visit') and _actor(t) is True:
            result.append(('everyday.shopping',[t]))
        if t.lemma_ in ('interviewer','interviewee') and t.dep_=='attr' and _actor(t) is True and any(x.lemma_ in ('job','employment','applicant') for x in t.subtree):
            result.append(('professional.job_interview',[t]))
        if t.pos_=='VERB' and social(t):result.append(('everyday.casual_outing',social(t)))
    return result

def supplement(doc,context,anchors):
    rows=[]
    def mark(t,reason):rows.append(dict(start=t.idx,end=t.idx+len(t),reason=reason))
    if context!='none':
        for t in doc:
            peers=social(t) if t.pos_=='VERB' else []
            if peers:
                for x in [t,*peers,*[c for c in t.children if c.dep_=='prt']]:mark(x,'source_bound_social_participant')
            if t.lemma_ in ('start','begin','end') and any(a in list(t.subtree) for a in anchors):mark(t,'event_schedule_predicate')
            if t.lemma_=='ahead' and t.dep_=='advmod' and t.head.lemma_=='be' and any(a in list(t.head.subtree) for a in anchors):mark(t,'stated_future_event')
            if context=='everyday.shopping' and t.lemma_=='head' and any(a in list(t.subtree) for a in anchors):mark(t,'source_bound_travel_to_activity')
            if context=='everyday.shopping' and t.lemma_=='shop' and t in anchors:mark(t,'nominal_shopping_location')
    for t in doc:
        if t.lemma_=='decide' and any(x.lemma_=='wear' for x in t.subtree):mark(t,'request_decision_complement')
    # Preserve explicit nonessential preference discourse. Its whole subtree
    # must be licensed; a nested conditional requirement cannot disappear.
    soft=any(t.lemma_ in ('prefer','love','wish') for t in doc) or any(t.lemma_=='would' and t.head.lemma_=='be' for t in doc)
    if soft:
        for v in doc:
            if v.lemma_!='be':continue
            actors=[t for t in v.children if t.dep_=='nsubj'];complements=[t for t in v.children if t.dep_ in ('acomp','attr')];ns=[t for t in v.children if t.dep_=='neg']
            nonessential=len(actors)==1 and actors[0].lower_ in ('it','they') and ns and any(t.lemma_=='essential' for t in complements)
            alternatives=len(actors)==1 and actors[0].lemma_ in ('colour','color') and not ns and any(t.lemma_=='fine' for t in complements) and any(t.lemma_=='different' for t in actors[0].children)
            if not (nonessential or alternatives):continue
            nodes=list(v.subtree)
            if all(t==v or t in actors+complements+ns or t.is_punct or t.dep_ in ('mark','cc') and t.lower_ in ('but','although') or t.head in actors and (t.dep_=='det' or t.dep_=='amod' and t.lemma_=='different') for t in nodes):
                for t in nodes:mark(t,'explicit_optional_relaxation')
    return rows
