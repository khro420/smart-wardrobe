"""Authenticated disposable Profile persistence; no model execution or live writes."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app
from app.application.account import account_service as service
from app.infrastructure.persistence import postgresql_repository as db

PATH = '/api/v1/account/clothing-preferences'
KINDS = service.CLOTHING_PREFERENCE_KINDS


@pytest.fixture
def profile_api(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DATABASE_PATH', tmp_path / 'profile.db')
    monkeypatch.setenv('SMART_WARDROBE_ALLOW_DEV_IDENTITY', 'false')
    with TestClient(app) as client:
        body = dict(email='profile@example.test', display_name='Profile test', password='Disposable-password-123', password_confirmation='Disposable-password-123')
        assert client.post('/api/v1/account/register', json=body).status_code == 201
        token = client.post('/api/v1/account/login', json={k: body[k] for k in ['email', 'password']}).json()['access_token']
        client.headers['Authorization'] = 'Bearer ' + token
        wearer = client.get('/api/v1/account/wardrobe-profiles').json()[0]['id']
        client.headers['X-Wardrobe-Profile-Id'] = wearer
        yield client, wearer


def groups():
    return {kind: {'preference_value': {'values': values}, 'weight': weight} for kind, values, weight in [
        ('colours', ['black', 'grey'], .123456789), ('styles', ['casual', 'sporty'], .765432109),
        ('garment_categories', [{'kind': 'category', 'value': 'trousers'}, {'kind': 'group', 'value': 'top'}], None),
        ('formality', ['casual', 'smart_casual'], 0)]}


def put(client, draft=None, revision=None):
    return client.put(PATH, json={'expected_revision': revision or client.get(PATH).json()['revision'], 'groups': draft or groups()})


def stored_rows():
    with db.connection() as conn:
        return [tuple(r) for r in conn.execute('SELECT * FROM user_preferences ORDER BY id')]


def test_combined_save_precision_clear_and_read_only_get(profile_api):
    client, wearer = profile_api
    before = stored_rows(); initial = client.get(PATH).json()
    assert initial['profile_id'] == wearer and initial['preferences'] == [] and stored_rows() == before
    response = put(client); assert response.status_code == 200, response.text
    saved = response.json(); assert saved == client.get(PATH).json()
    by_kind = {r['preference_type']: r for r in saved['preferences']}
    for kind, value in groups().items():
        assert by_kind[kind]['weight'] == value['weight']
        assert by_kind[kind]['preference_value'] == value['preference_value']
    assert len(client.get('/api/v1/account/preference-options').json()['colours']) == 14
    assert len(client.get('/api/v1/account/preferences').json()) == 4
    cleared = {k: dict(preference_value={'values': []}, weight=v['weight']) for k, v in groups().items()}
    assert put(client, cleared).json()['preferences'] == []
    assert len(stored_rows()) == 4  # Clear deactivates; never deletes history.


@pytest.mark.parametrize('change', ['missing', 'extra', 'colour', 'category', 'negative', 'large', 'boolean'])
def test_invalid_combined_draft_is_not_partially_saved(profile_api, change):
    client, _ = profile_api; assert put(client).status_code == 200
    draft = groups()
    if change == 'missing': del draft['styles']
    if change == 'extra': draft['style_note'] = draft['styles']
    if change == 'colour': draft['colours']['preference_value'] = {'values': ['invented-colour']}
    if change == 'category': draft['garment_categories']['preference_value'] = {'values': [{'kind': 'group', 'value': 'invented'}]}
    if change == 'negative': draft['styles']['weight'] = -.1
    if change == 'large': draft['formality']['weight'] = 1.1
    if change == 'boolean': draft['styles']['weight'] = True
    before = stored_rows(); assert put(client, draft).status_code == 422
    assert stored_rows() == before


def test_transaction_failure_rolls_back_all_groups(profile_api, monkeypatch):
    client, _ = profile_api; assert put(client).status_code == 200
    before = stored_rows(); original = service._write_preference
    def fail(conn, user, wearer, kind, value, weight, now):
        if kind == 'garment_categories': raise HTTPException(503, 'Controlled write failure')
        return original(conn, user, wearer, kind, value, weight, now)
    monkeypatch.setattr(service, '_write_preference', fail)
    draft = groups(); draft['colours']['preference_value']['values'] = ['red']
    assert put(client, draft).status_code == 503
    assert stored_rows() == before


def test_stale_revision_legacy_api_and_wearer_isolation(profile_api):
    client, a = profile_api; first = client.get(PATH).json()
    assert client.put('/api/v1/account/preferences/styles', json=groups()['styles']).status_code == 200
    before = stored_rows(); assert put(client, revision=first['revision']).status_code == 409; assert stored_rows() == before
    a_view = client.get(PATH).json()
    b = client.post('/api/v1/account/wardrobe-profiles', json={'name': 'Second wearer'}).json()['id']
    client.headers['X-Wardrobe-Profile-Id'] = b
    assert client.get(PATH).json()['preferences'] == []
    assert put(client, revision=a_view['revision']).status_code == 409
    assert put(client).status_code == 200
    client.headers['X-Wardrobe-Profile-Id'] = a
    assert client.get(PATH).json() == a_view
    client.headers['X-Wardrobe-Profile-Id'] = 'not-owned'
    assert client.get(PATH).status_code == 404
    assert client.put(PATH, json={'groups': groups(), 'expected_revision': a_view['revision']}).status_code == 404
    client.headers.pop('Authorization'); assert client.get(PATH).status_code == 401


def test_saved_feedback_and_legacy_note_are_untouched(profile_api):
    client, wearer = profile_api
    with db.connection() as conn:
        owner = conn.execute('SELECT user_id FROM wardrobe_profiles WHERE id=?', (wearer,)).fetchone()[0]
        for identifier, kind, source, active in [('vote', 'outfit_feedback', 'registered_outfit_feedback_v1', 0), ('note', 'style_note', 'user_profile', 1)]:
            conn.execute('INSERT INTO user_preferences VALUES (?,?,?,?,?,?,?, ?,?,?)',
                (identifier, owner, wearer, kind, json.dumps({'value': 'classic'}), 0, source, active, 'before', 'before'))
        before = [tuple(r) for r in conn.execute("SELECT * FROM user_preferences WHERE id IN ('vote','note') ORDER BY id")]
    assert put(client).status_code == 200
    assert client.get(PATH).json()['legacy_style_note'] == 'classic'
    with db.connection() as conn:
        assert before == [tuple(r) for r in conn.execute("SELECT * FROM user_preferences WHERE id IN ('vote','note') ORDER BY id")]


def test_same_saved_inputs_have_identical_normalized_preference_evidence(profile_api):
    from app.application.recommendation.preference_normalizer import PreferenceNormalizer
    from app.domain.value_objects.preference_snapshot import PreferenceSnapshot
    client, wearer = profile_api
    for kind, value in groups().items(): assert client.put('/api/v1/account/preferences/' + kind, json=value).status_code == 200
    def normalized():
        with db.connection() as conn:
            rows = conn.execute('SELECT * FROM user_preferences WHERE profile_id=? AND is_active=1', (wearer,)).fetchall()
        owner = rows[0]['user_id']
        return PreferenceNormalizer().normalize(owner, tuple(PreferenceSnapshot(r['id'], owner, r['preference_type'], r['preference_value_json'], None if r['weight'] is None else str(r['weight']), r['source'], bool(r['is_active'])) for r in rows))
    from dataclasses import replace
    from app.application.recommendation.preference_scorer import PreferenceScorer
    from tests.test_recommendation_scoring import verified, pair
    before = normalized()
    # The verified candidate fixture has its own owner; only scope this comparison to that owner.
    item = verified(pair())[0]
    score = PreferenceScorer().score(item, replace(before, user_id="owner"))
    assert put(client).status_code == 200
    assert normalized() == before
    assert PreferenceScorer().score(item, replace(normalized(), user_id="owner")) == score


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_PROFILE_BROWSER') != 'true', reason='Explicit owned browser harness')
def test_authenticated_profile_browser(profile_api):
    from tests.test_active_minilm_registered import run_registered_browser
    client, wearer = profile_api
    assert put(client).status_code == 200
    evidence = Path(os.environ['SMART_WARDROBE_PROFILE_EVIDENCE']); evidence.mkdir(parents=True, exist_ok=True)
    run_registered_browser(client, wearer, SimpleNamespace(VERSION='profile-ui-cleanup'), evidence,
        'attribute_cleanup_v1', browser_config='playwright.profile-cleanup.config.ts')
