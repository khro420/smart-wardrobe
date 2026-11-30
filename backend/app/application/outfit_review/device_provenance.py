"""Read existing predictor state after execution; never select or move a device."""
VERSION = 'student1-device-provenance-1.0.0'


def _read(obj, name):
    try:
        return getattr(obj, name, None)
    except (AttributeError, RuntimeError, TypeError):
        return None


def _device(value, reason):
    if value is None or str(value).strip() in ('', 'None'):
        return dict(state='unavailable', value=None, reason=reason)
    return dict(state='reported', value=str(value), reason=None)


def describe(model):
    predictor = _read(model, 'predictor')
    backend = _read(predictor, 'model')
    args = _read(predictor, 'args')
    # This is the effective request delivered to the predictor, not the
    # checkpoint's device or an independently observed hardware measurement.
    request = _read(args, 'device')
    return dict(version=VERSION,
        requested=_device(request, 'No explicit/effective device request recorded; Student 1 automatic selection is unchanged'),
        checkpoint=_device(_read(model, 'device'), 'Checkpoint device unavailable'),
        predictor=_device(_read(predictor, 'device'), 'Predictor has not reported its execution device'),
        backend=_device(_read(backend, 'device'), 'Predictor backend has not reported its execution device'),
        source='Post-execution Ultralytics object state; not a hardware utilization measurement',
        device_selection_changed=False)
