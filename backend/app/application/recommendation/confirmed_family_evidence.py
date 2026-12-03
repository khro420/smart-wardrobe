"""Additive named-colour authority; RGB/palette and compatibility rules unchanged."""
from types import MappingProxyType
from .practical_evidence import PracticalEvidence
from .attribute_evidence_policy import AttributeFact
from app.application.wardrobe import owner_colour_family as owner


class ConfirmedFamilyEvidence(PracticalEvidence):
    def __init__(self,payload,sources):
        super().__init__(payload)
        facts={}
        for source in sources:
            snapshot=source['snapshot'];raw=source['category_source']
            row={**raw,'processing_item_id':source['links']['processing_item_id'],
                 'primary_colour':snapshot['primary_colour'],'category':snapshot['category'],'preferred_media_id':snapshot['preferred_media_id']}
            facts[snapshot['garment_id']]=MappingProxyType(owner.read(row,snapshot['user_id']))
        object.__setattr__(self,'families',MappingProxyType(facts))

    def fact(self,snapshot,description,field,operator,legacy_primary):
        if field=='primary_colour' and operator=='in':
            value=self.families.get(snapshot.garment_id,{'state':'Absent'})
            if value['state']!='Absent':
                return AttributeFact(value['state'],(value['family'],) if value['state']=='Known' else (),value['state']=='Known',
                                     source='owner_confirmed_colour_family',revision=value.get('revision'))
        return super().fact(snapshot,description,field,operator,legacy_primary)
