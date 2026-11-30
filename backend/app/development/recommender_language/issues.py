from app.domain.value_objects.attribute_conditions import AttributeRequestError

class ImplementationLimit(AttributeRequestError):
    failure_kind='implementation_limit'
    def __init__(self,reason):super().__init__('RequestCapabilityUnavailable',reason)

class GenuineAmbiguity(AttributeRequestError):
    failure_kind='genuine_ambiguity'
    def __init__(self,reason):super().__init__('RequestClarification',reason)

class RequirementConflict(AttributeRequestError):
    failure_kind='contradictory_requirements'
    def __init__(self,reason):super().__init__('RequirementConflict',reason)
