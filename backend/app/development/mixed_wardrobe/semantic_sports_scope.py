"""Activity taxonomy and participant scope, not sentence aliases."""
from .semantic_context_scope import context_actor,activity_actor
from .semantic_requested_actions import negative
from .semantic_frames import refuse

SPORTS={'volleyball','badminton','tennis','basketball','football','soccer'}
SPECIALIST={'scuba','diving','dive','ski','skiing','snowboard','swim','swimming','climbing','climb','boxing','box','hockey','motorcycle','martial'}

def validate_request(doc):
    # These activities need capabilities not established by saved appearance
    # labels. Refuse rather than implying equipment/protective suitability.
    if any(t.lemma_ in SPECIALIST or t.lower_ in SPECIALIST for t in doc):refuse('semantic_specialist_activity_unavailable')

def semantic_scope(doc,context):
    if context!='activity.sports_exercise':return True
    # A model cannot turn an explicitly transitive non-exercise use of run
    # into participation. Nor does attending a match establish player role.
    if any(t.lemma_=='run' and any(c.dep_ in ('dobj','obj') for c in t.children) for t in doc):return False
    if any(t.lemma_=='match' for t in doc) and not any(t.lemma_=='play' and activity_actor(t) is True for t in doc):return False
    return True


def additions(doc,event,free):
    result=[];words={t.lemma_ for t in free}
    exercise=[]
    for t in free:
        named=t.lemma_ in SPORTS
        direct=t.lemma_ in ('jog','exercise','workout','fitness') or t.lower_ in ('jogging','running') or t.lemma_=='run' and t.pos_=='VERB'
        gym=t.lemma_=='gym'
        run_noun=t.lemma_=='run' and t.pos_=='NOUN' and t.dep_=='pobj' and t.head.lemma_=='for'
        direct=direct or run_noun
        workout=t.lemma_=='work' and any(c.lower_=='out' and c.dep_=='prt' for c in t.children)
        if t.lemma_=='run' and any(c.dep_ in ('dobj','obj') for c in t.children):continue
        if not (named or direct or gym or workout):continue
        chain=[t,*t.ancestors]
        if any(n.lemma_ in ('watch','view','spectate','stream','coach','referee') for n in chain):refuse('semantic_spectator_activity_clarification')
        if context_actor(t) is False:refuse('semantic_context_ownership')
        if named and not any(n.lemma_ in ('play','need','want','suggest','recommend','wear') for n in chain):continue
        exercise.append(t)
    if exercise:result.append(('activity.sports_exercise',exercise))
    outdoor=[t for t in free if t.lemma_=='picnic' or t.lemma_=='park' and t.pos_=='NOUN']
    if outdoor:result.append(('leisure.outdoor_recreation',outdoor))
    festival=[t for t in free if t.lemma_ in ('festival','carnival')]
    if festival:
        if any(t.lemma_ in ('religious','religion','ceremony') for t in free):refuse('semantic_specialist_activity_unavailable')
        result.append(('social.festival_carnival',festival))
    party=[t for t in free if t.lemma_ in ('party','celebration')]
    existing={sid for sid,_ in event}
    if party and not existing&{'social.birthday_gathering','social.house_gathering','ceremony.wedding'}:result.append(('social.general_party',party))
    return result
