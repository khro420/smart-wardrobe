"""Resource refusals retain their cause; genuine model failures remain closed."""
import json
from types import SimpleNamespace as N
import pytest
from app.application.nlp.cpu_resource_guard import guarded_cpu, SemanticResourceUnavailable
from app.development.mixed_wardrobe import semantic_model as models
from app.development.mixed_wardrobe.store import _semantic_failure
from tests.test_attribute_cleanup import (mixed, bank, composition_boundary, category_api, language_api, palette_api, p2_api,
    attribute_api, refinement_api, expanded_api, relative_api, automatic_api, everyday_api, release, lifecycle, install, post)


@pytest.mark.parametrize('loaded,available,stage', [(False, 7.99, 'preload'), (True, 1.99, 'warm_admission')])
def test_real_guard_error_type_prevents_load_and_has_safe_diagnostics(monkeypatch, caplog, loaded, available, stage):
    import psutil
    events = []
    def load(): events.append('load'); raise AssertionError('Must refuse before loading')
    load.cache_info = lambda: N(currsize=int(loaded))
    monkeypatch.setattr(models, 'load', load)
    monkeypatch.setattr(models, 'ready', lambda: events.append('ready'))
    monkeypatch.setattr(psutil, 'virtual_memory', lambda: N(available=int(available * 2**30)))
    with pytest.raises(SemanticResourceUnavailable) as caught:
        guarded_cpu(lambda: events.append('operation'))
    assert isinstance(caught.value, models.ModelUnavailable)
    assert caught.value.stage == stage and caught.value.required_bytes == (2 if loaded else 8) * 2**30
    assert events == []
    assert _semantic_failure(caught.value).code == 'SemanticResourceUnavailable'
    logged = json.loads(caplog.records[-1].getMessage())
    assert set(logged) == {'event', 'stage', 'available_bytes', 'required_bytes'}
    assert logged['stage'] == stage


@pytest.mark.parametrize('reason', ['SemanticModelIntegrityFailure', 'SemanticSyntaxVersionMismatch', 'SemanticSyntaxIntegrityFailure', 'SemanticModelUnavailable', 'SemanticLabelConfigurationMismatch', 'SemanticNonfiniteOutput', 'unknown'])
def test_integrity_version_and_unknown_failures_are_not_relabelled_as_ram(reason):
    failure = _semantic_failure(models.ModelUnavailable(reason))
    assert failure.code == 'SemanticInterpreterUnavailable' and failure.status == 503


@pytest.mark.parametrize('phase', ['proposal', 'locked_reconstruction'])
def test_normal_authenticated_route_preserves_resource_cause_and_rolls_back(mixed, monkeypatch, phase):
    from app.infrastructure.persistence import postgresql_repository as db
    client, _, wearer, _, _, _ = mixed
    module = install(monkeypatch)
    calls = 0
    def guard(function, *args):
        nonlocal calls
        if function.__name__ == '<lambda>':
            calls += 1
            if calls == (1 if phase == 'proposal' else 2):
                raise SemanticResourceUnavailable(1 * 2**30, 2 * 2**30, 'forward')
        return function(*args)
    monkeypatch.setattr(module, '_guarded_cpu', guard)
    tables = ['recommendations', 'nlp_chats', 'recommendation_submissions', 'recommendation_selection_proofs', 'user_preferences']
    def rows():
        with db.connection() as c:
            return {t: [tuple(r) for r in c.execute('SELECT * FROM ' + t)] if c.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone() else [] for t in tables}
    before = rows()
    response = post(client, wearer, 'I need black trousers.')
    assert response.status_code == 503, response.text
    assert response.json()['outcome'] == 'SemanticResourceUnavailable'
    assert response.json()['complete'] is False
    assert rows() == before
    assert calls == (1 if phase == 'proposal' else 2)
