"""Existing complete request semantics with source-bound activity detail."""
from copy import deepcopy
from . import review_request_v1210 as parent
from .review_request import digest
from . import shared_occasion_adapter_v2 as occasion,review_source as source
from app.application.recommendation import occasion_garment_preferences as categories
VERSION='outfit-review-request-1.3.0'


def activity_purpose(raw,tokens):
    """A named activity in an owned review's purpose, not an implied actor.

    Bare noun/gerund complements have no participation verb for the generation
    grammar. The existing owned question supplies review purpose authority.
    More complex activity descriptions keep the full existing semantic path.
    """
    root=source.root(tokens)
    if root.lemma_ not in ('be','suit','work','fit'):return None
    if any(t.is_quote or t.dep_=='poss' and t.lower_ not in ('my','our') for t in tokens):return None
    if not any(t.lemma_ in source.WHOLE or t.lower_ in ('this','these','it') for t in tokens):return None
    if any(t.lemma_ in ('watch','spectate','coach','referee') for t in tokens):return None
    try:text,a,b=occasion.activity_source(raw,tokens)
    except ValueError:return None
    nodes=[t for t in tokens if a<=t.idx and t.idx+len(t)<=b and t.pos_!='DET']
    words={w for vs in (*categories.policy()['activities'].values(),*categories.policy()['general_activity_lemmas'].values()) for w in vs}
    if len(nodes)!=1 or nodes[0].lemma_.lower() not in words:return None
    # No subject or condition in the activity subtree is discarded.
    return dict(start=a,end=b,text=text)


def events(raw,tokens,reader=None,wearer_reader=None):
    purpose=activity_purpose(raw,tokens)
    if purpose:
        from app.application.recommendation.shared_occasion_policy import appearance
        value=dict(version='outfit-review-shared-occasion-1.0.0',original_text=purpose['text'],
            context='activity.sports_exercise',role='unspecified',dress_code=None,formality=None,requirements=[],
            inferred_dress_code=False,grammar=VERSION,activity_class='athletic_activity',
            appearance_policy=appearance('activity.sports_exercise'),role_assumption=None,role_is_explicit=False,
            shared_proposal=dict(version='source-bound-activity-purpose-1.0.0',source=purpose,policy_sha256=categories.HASH,model_inference=False,
                analysis=dict(hard_spans=[])),  # One bare activity contains no clothing condition.
            provenance='deterministic_activity_purpose',fallback_invoked=False,source_projection=purpose,feature_intent='assess_confirmed_outfit')
        value['interpretation_sha256']=digest(value);return value
    return occasion.events(raw,tokens,reader,wearer_reader=wearer_reader)


def _interpret(goal,occasion,requirements,**controls):
    controls.setdefault('event_reader',events);controls.setdefault('event_anchor_reader',activity_purpose)
    docs={};parser=controls.pop('parser',parent.parent.assembler.language.parse)
    def parsed(raw):docs[raw]=parser(raw);return docs[raw]
    value=deepcopy(parent._interpret(goal,occasion,requirements,parser=parsed,**controls))
    for row in value['occasions']:
        event=row['interpretation'];field=row['source']['field'];raw=value['sources'][field]
        projection=event.get('source_projection',row['source'])
        units=[c['source'] for c in value['clauses'] if c['source']['field']==field]
        a=categories.activity(raw,docs[raw],event['context'],excluded=[(s['start'],s['end']) for s in units],span=(projection['start'],projection['end']),reviewer=True)
        if a:
            for source in a['sources']:source['field']=field
            row['activity_context']=a
    value['version']=VERSION;value['identity_sha256']=digest({k:v for k,v in value.items() if k!='identity_sha256'})
    return validate(value,value['sources'])


def validate(value,sources):
    parent.parent.assembler.validate(value,sources,expected_version=VERSION)
    for row in value['occasions']:
        a=row.get('activity_context')
        if a and (a['version']!=categories.VERSION or a['policy_sha256']!=categories.HASH or a['context']!=row['interpretation']['context']):raise ValueError('Changed activity preference source')
    old=deepcopy(value);old['version']=parent.VERSION;old['identity_sha256']=digest({k:v for k,v in old.items() if k!='identity_sha256'});parent.validate(old,sources)
    return value


def interpret(goal,occasion,requirements,**controls):
    from . import review_request
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_interpret(goal,occasion,requirements,**controls))
