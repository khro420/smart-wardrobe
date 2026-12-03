"""Serialized existing CPU NLP floors; no worker, GPU or retry."""
from app.development.mixed_wardrobe.semantic_model import ModelUnavailable


class SemanticResourceUnavailable(ModelUnavailable):
    """Resource refusal, distinct from missing/corrupt model assets."""

    def __init__(self, available, required, stage):
        self.available_bytes = available
        self.required_bytes = required
        self.stage = stage
        super().__init__('SemanticResourceUnavailable: free 8 GiB before loading, or retain 2 GiB while running')


def guarded_cpu(function,*args):
    """Existing CPU models, serialized admission; no process or GPU worker."""
    import psutil
    from app.development.mixed_wardrobe import semantic_model as models
    def memory(required, stage):
        available = psutil.virtual_memory().available
        if available<required*2**30:
            import json, logging
            logging.getLogger('app.nlp.resources').warning(json.dumps({
                'event': 'cpu_nlp_resource_refusal', 'stage': stage,
                'available_bytes': available, 'required_bytes': required*2**30,
            }, sort_keys=True))
            raise SemanticResourceUnavailable(available, required*2**30, stage)
    with models.LOCK:
        loaded=getattr(models.load,'cache_info',lambda:None)()
        memory(2 if loaded and loaded.currsize else 8, 'warm_admission' if loaded and loaded.currsize else 'preload')
        models.ready();_,_,model=models.load()
        if next(model.parameters()).device.type!='cpu':raise models.ModelUnavailable('SemanticInterpreterUnavailable')
        memory(2, 'after_load')
        # Refuse at the next forward boundary rather than terminating the app.
        hook=model.register_forward_pre_hook(lambda *_:memory(2, 'forward'))
        try:
            value=function(*args);memory(2, 'after_operation');return value
        finally:hook.remove()
