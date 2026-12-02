"""Shared occasion semantics; exact Reviewer categories/conditions remain separate."""
from copy import deepcopy
from . import review_request_v127 as previous,review_request_consolidated as assembler
from . import shared_occasion_adapter as occasion
from .review_request import digest
VERSION='outfit-review-request-1.2.9'

def _interpret(goal,occasion_text,requirements,**controls):
    controls.setdefault('event_reader',occasion.events)
    documents={};parser=controls.pop('parser',assembler.language.parse)
    def captured(text):
        doc=parser(text);documents[text]=doc;return doc
    controls['parser']=captured
    from . import review_request_v125 as base,review_request_v126 as scenario,review_conversation as conversation
    controls.setdefault('occasion_scope',previous.scenario)
    controls.setdefault('wearer_reader',scenario.wearer)
    controls.setdefault('conversation',conversation.plan)
    controls.setdefault('condition_compiler',conversation.compile_conditions)
    value=base.interpret(goal,occasion_text,requirements,**controls)
    value=previous.correct(scenario.upgrade(value))
    value=deepcopy(value)
    capture_inventory_questions(value,documents)
    check_shared_condition_coverage(value)
    value['version']=VERSION
    value['identity_sha256']=digest({k:v for k,v in value.items() if k!='identity_sha256'})
    return validate(value,value['sources'])

def validate(value,sources):
    assembler.validate(value,sources,expected_version=VERSION)
    # Validate source/typed condition semantics through the frozen parent.
    old=deepcopy(value);old['version']=previous.VERSION;old['identity_sha256']=digest({k:v for k,v in old.items() if k!='identity_sha256'});previous.validate(old,sources)
    for row in value['occasions']:
        event=row['interpretation']
        if event.get('version')=='outfit-review-shared-occasion-1.0.0':
            if event['interpretation_sha256']!=digest({k:v for k,v in event.items() if k!='interpretation_sha256'}):raise ValueError('Shared occasion changed')
            projection=event['source_projection'];raw=sources[row['source']['field']]
            # Projection offsets bind the original component source, not a
            # fabricated canonical request or inferred garment description.
            if raw[projection['start']:projection['end']]!=projection['text']:raise ValueError('Shared event source changed')
    return value


def interpret(goal,occasion,requirements,**controls):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_interpret(goal,occasion,requirements,**controls))


def capture_inventory_questions(value,documents):
    """Keep exact inventory questions separate from invented wearer obligations."""
    from . import review_conditions,review_source
    for field,raw in value['sources'].items():
        if raw not in documents:continue
        doc=documents[raw]
        for sentence in doc.sents:
            root=sentence.root
            if root.lemma_ not in ('contain','have') or not any(c.dep_=='nsubj' and c.lemma_ in review_source.WHOLE for c in root.children):continue
            objects=[c for c in root.children if c.dep_ in ('dobj','obj') and c.lemma_ in review_source.CATEGORIES]
            if not objects:continue
            nodes=[]
            for noun in objects:
                remove={t.i for c in noun.children if c.lemma_ in ('suitable','appropriate') and any(p.lemma_=='for' for p in c.children) for t in c.subtree}
                nodes.extend(t for t in noun.subtree if t.i not in remove and not t.is_punct)
            a,b=review_source.bounds(nodes);source=dict(field=field,start=a,end=b,text=raw[a:b])
            if any(c['source']['field']==field and c['source']['start']<=a and b<=c['source']['end'] for c in value['clauses']):continue
            document,reason=review_conditions.compile(raw,nodes,named_attributes=True,strict_existentials=True,grammar_version='review-confirmed-conditions-1.1.1')
            if document and not any(c.dep_=='neg' for c in root.children):
                value['clauses'].append(dict(source=source,document=document,optional=False,question_kind='confirmed_inventory_presence_not_wearer_obligation'))
                value['intents'].append(dict(kind='confirmed_inventory_check',covered=True,source=source))
            else:value['unresolved'].append(dict(source=source,kind='inventory_condition',reason=reason or 'Clarify the exact presence or absence question. No clothing obligation was inferred.'))
    value['fully_interpreted']=not value['unresolved']


def check_shared_condition_coverage(value):
    for entry in value['occasions']:
        event=entry['interpretation']
        if event.get('version')!='outfit-review-shared-occasion-1.0.0':continue
        analysis=event['shared_proposal']['analysis'];offset=event['source_projection']['start'];field=entry['source']['field']
        for span in analysis.get('hard_spans',[]):
            a,b=offset+span['start'],offset+span['end']
            if any(c['source']['field']==field and c['source']['start']<=a and b<=c['source']['end'] for c in value['clauses']):continue
            raw=value['sources'][field]
            value['unresolved'].append(dict(kind='condition_projection',source=dict(field=field,start=a,end=b,text=raw[a:b]),reason='This clothing condition is retained, but it could not be independently assessed against exact confirmed garment facts. No coarse recommendation category has replaced it.'))
    value['fully_interpreted']=not value['unresolved']
