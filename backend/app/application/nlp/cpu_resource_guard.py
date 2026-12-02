"""Serialized existing CPU NLP floors; no worker, GPU or retry."""
def guarded_cpu(function,*args):
    """Existing CPU models, serialized admission; no process or GPU worker."""
    import psutil
    from app.development.mixed_wardrobe import semantic_model as models
    def memory(required):
        if psutil.virtual_memory().available<required*2**30:
            from app.development.mixed_wardrobe.semantic_model import ModelUnavailable
            raise ModelUnavailable('SemanticResourceUnavailable: free 8 GiB before loading, or retain 2 GiB while running')
    with models.LOCK:
        loaded=getattr(models.load,'cache_info',lambda:None)()
        memory(2 if loaded and loaded.currsize else 8)
        models.ready();_,_,model=models.load()
        if next(model.parameters()).device.type!='cpu':raise models.ModelUnavailable('SemanticInterpreterUnavailable')
        memory(2)
        # Refuse at the next forward boundary rather than terminating the app.
        hook=model.register_forward_pre_hook(lambda *_:memory(2))
        try:
            value=function(*args);memory(2);return value
        finally:hook.remove()
