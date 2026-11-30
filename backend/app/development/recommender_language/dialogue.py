"""Offline immutable turn algebra, not an authenticated API or trusted receipt.

A future server must verify its signed parent/owner/catalog before using a plan.
Operations are explicit controls, never guessed from unparsed follow-up prose.
Each condition retains its own source document instead of fabricated merged spans.
"""
from copy import deepcopy
from app.domain.value_objects.attribute_conditions import AttributeConditions,digest

class TurnClarification(ValueError):pass

def alternative_from_source(bound,raw,doc,**scope):
    """Bind an ordinary 'another outfit' turn only to an explicit parent.

    It creates a research plan, not authority to skip selection/resource checks.
    """
    from app.application.nlp.compositional_input_v1 import normalize
    if doc.text!=normalize(raw)['normalized_text']:raise ValueError('Follow-up source changed')
    targets=[t for t in doc if t.lemma_ in ('outfit','clothes','clothing') and any(c.lower_=='another' and c.dep_ in ('det','amod') for c in t.children)]
    if len(targets)!=1:raise TurnClarification('Specify which change you want')
    target=targets[0];verb=target.head
    if target.dep_ not in ('dobj','obj') or verb.lemma_ not in ('have','give','recommend','suggest','choose','pick'):
        raise TurnClarification('Unresolved alternative request')
    actors=[t for t in verb.children if t.dep_=='nsubj']
    if any(t.lower_ not in ('i','we','you') for t in actors):raise TurnClarification('Unresolved wearer')
    for t in doc:
        if t in (target,verb) or t.lower_=='another' and t.head==target or t.is_punct:continue
        if t.pos_ in ('PRON','DET') and t.head==verb:continue
        if t.dep_=='aux' and t.lower_ in ('can','could','would'):continue
        if t.lemma_=='please':continue
        raise TurnClarification('An alternative cannot discard a new condition')
    plan=compose(bound,operation='alternative',**scope)
    plan['followup_source']=dict(text=raw,normalized_text=doc.text,source_sha256=digest(raw))
    return plan

def bind(document,*,owner,wearer,parent_id,catalog_sha256):
    if not all(isinstance(v,str) and v for v in (owner,wearer,parent_id)):raise ValueError('Missing turn scope')
    if len(catalog_sha256)!=64 or any(c not in '0123456789abcdef' for c in catalog_sha256):raise ValueError('Invalid catalog identity')
    return dict(document=deepcopy(document),owner=owner,wearer=wearer,parent_id=parent_id,catalog_sha256=catalog_sha256,document_sha256=digest(document))

def compose(bound,edit=None,*,operation,owner,wearer,parent_id,catalog_sha256):
    if (owner,wearer,parent_id,catalog_sha256)!=(bound['owner'],bound['wearer'],bound['parent_id'],bound['catalog_sha256']) or digest(bound['document'])!=bound['document_sha256']:
        raise ValueError('Changed or foreign parent turn')
    if operation not in ('alternative','add_conditions','replace_optional'):raise TurnClarification('Unresolved follow-up operation')
    parent=bound['document'];documents=[parent]+([edit] if edit else [])
    if operation=='alternative' and edit is not None:raise TurnClarification('An alternative cannot silently change the request')
    if operation!='alternative' and edit is None:raise TurnClarification('Missing interpreted edit')
    if edit and edit['request'].get('context')!=parent['request'].get('context') and edit['request'].get('context') is not None:
        raise TurnClarification('Changing occasion requires an explicit complete request')
    optional=deepcopy(parent.get('optional'));selected=documents if operation=='add_conditions' else [parent]
    if edit and edit.get('optional'):
        if optional and operation!='replace_optional':raise TurnClarification('Multiple wishes need an explicit preference choice')
        optional=deepcopy(edit['optional'])
    if operation=='replace_optional' and (not edit.get('optional') or edit.get('hard_intent')):
        raise TurnClarification('This operation changes only the optional wish; required facts remain')
    groups=[];sources=[];counter=0
    for document in selected:
        hard=document.get('hard_intent')
        for group in hard['conditions']['groups'] if hard else []:
            current=deepcopy(group);current['id']=f'g{len(groups)+1:02d}'
            for condition in current['conditions']:
                previous=condition['id'];counter+=1;condition['id']=f'c{counter:02d}'
                sources.append(dict(condition_id=condition['id'],source_document_sha256=digest(document),source_condition_id=previous))
            groups.append(current)
    conditions=AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=groups)).to_dict() if groups else None
    # Old optional anchors cannot be carried across renumbered source groups.
    # Resolve against the combined conditions before any future scoring.
    if optional:optional['binding']=dict(kind='explicit_role',group_id=None);optional.pop('resolution',None)
    return dict(version='offline-dialogue-plan-0.1.0',research_only=True,publication='withheld',requires_authenticated_parent_verification=True,
        operation=operation,parent_id=parent_id,catalog_sha256=catalog_sha256,hard_conditions=conditions,optional=optional,
        mandatory_request=deepcopy(parent['request']),condition_sources=sources,source_documents=[digest(d) for d in documents],
        requires_optional_resolution=bool(optional),requires_fresh_selection=True)
