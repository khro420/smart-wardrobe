"""Portable handoff checks. CPU/file operations only; never imports AI runtimes."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import urllib.request
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[2]


def script(name):
    scripts = ROOT / 'backend/scripts'
    sys.path.insert(0, str(scripts))
    spec = importlib.util.spec_from_file_location('handoff_' + name, scripts / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def configured(tmp_path, monkeypatch):
    module = script('configure_finalized')
    import configure_portable_development as helper
    monkeypatch.setattr(module, 'ROOT', tmp_path)
    monkeypatch.setattr(helper, 'ROOT', tmp_path)
    (tmp_path / 'backend').mkdir()
    (tmp_path / 'backend/.env.portable').write_bytes((ROOT / 'backend/.env.portable').read_bytes())
    return module, tmp_path


def test_fresh_configuration_is_complete_and_secret_is_local(configured):
    module, root = configured
    module.configure(port=8108)
    values = module.parse(root / 'backend/.env')
    assert len(values['SMART_WARDROBE_TOKEN_SECRET']) == 64
    assert values['SMART_WARDROBE_TOKEN_SECRET'] != 'GENERATE_LOCALLY'
    portable = module.parse(root / 'backend/.env.portable')
    for key, value in portable.items():
        if key not in {'SMART_WARDROBE_TOKEN_SECRET', 'SMART_WARDROBE_DATABASE', 'SMART_WARDROBE_DATA_DIR', 'SMART_WARDROBE_MAIN_FIXTURE_CONFIG'}:
            assert values[key] == value
    assert Path(values['SMART_WARDROBE_DATA_DIR']) == root / 'storage/finalized-development'
    assert module.parse(root / 'frontend/.env.local')['SMART_WARDROBE_BACKEND_URL'] == 'http://127.0.0.1:8108'
    assert values['SMART_WARDROBE_OUTFIT_REVIEW_ADMISSION'] == 'monitored_desktop_v1'
    assert values['SMART_WARDROBE_RECOMMENDATION_PROFILE'] == 'registered_wardrobe_quality_v1'
    assert values['SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE'] == 'attribute_cleanup_v1'
    assert values['SMART_WARDROBE_REVIEWER_REQUEST_VERSION'] == 'outfit-review-request-1.3.0'
    assert values['SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION'] == 'account_completed_100_v1'


def test_configuration_preserves_explicit_semantic_rollback(configured):
    module,root=configured
    (root/'backend/.env').write_text('SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=stable_source_v1\n')
    module.configure()
    assert module.parse(root/'backend/.env')['SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE']=='stable_source_v1'


def test_category_preferences_rollback_is_independent_of_retention(configured):
    module,root=configured
    (root/'backend/.env').write_text('SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=manual_corrections_v1\nSMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.2.10\nSMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION=account_completed_100_v1\n')
    module.configure();values=module.parse(root/'backend/.env')
    assert values['SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE']=='manual_corrections_v1'
    assert values['SMART_WARDROBE_REVIEWER_REQUEST_VERSION']=='outfit-review-request-1.2.10'
    assert values['SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION']=='account_completed_100_v1'


def test_retention_can_be_rolled_back_independently(configured):
    module,root=configured
    (root/'backend/.env').write_text('SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION=disabled\nSMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=shared_occasion_v1\nSMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.2.9\n')
    module.configure();values=module.parse(root/'backend/.env')
    assert values['SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION']=='disabled'
    assert values['SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE']=='shared_occasion_v1'
    assert values['SMART_WARDROBE_REVIEWER_REQUEST_VERSION']=='outfit-review-request-1.2.9'


def test_configuration_preserves_pre_correction_semantic_checkpoint(configured):
    module,root=configured
    (root/'backend/.env').write_text('SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=active_minilm_v1\n')
    module.configure()
    assert module.parse(root/'backend/.env')['SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE']=='active_minilm_v1'


def test_configuration_preserves_existing_credentials_data_and_unrelated_keys(configured):
    module, root = configured
    key = 'local-test-secret-' * 4
    (root / 'backend/.env').write_text('SMART_WARDROBE_TOKEN_SECRET=' + key + '\nSMART_WARDROBE_DATA_DIR=../existing\nSMART_WARDROBE_DATABASE=../existing/original.db\nUNRELATED_OPTION=keep\n')
    module.configure()
    values = module.parse(root / 'backend/.env')
    assert values['SMART_WARDROBE_TOKEN_SECRET'] == key
    assert Path(values['SMART_WARDROBE_DATA_DIR']) == root / 'existing'
    assert values['SMART_WARDROBE_DATABASE'] == '../existing/original.db'
    assert values['UNRELATED_OPTION'] == 'keep'
    assert list((root / 'storage/config-backups').rglob('.env'))
    before = (root / 'backend/.env').read_bytes()
    module.configure()
    assert (root / 'backend/.env').read_bytes() == before


def test_explicit_new_storage_does_not_reuse_old_database(configured):
    module, root = configured
    (root / 'backend/.env').write_text('SMART_WARDROBE_DATA_DIR=../old\nSMART_WARDROBE_DATABASE=../old/original.db\n')
    module.configure(storage=str(root / 'new'))
    assert module.parse(root / 'backend/.env')['SMART_WARDROBE_DATABASE'] == str(root / 'new/smart_wardrobe.db')


def test_core_only_mode_is_explicit_and_not_full_gpu_parity(configured):
    module, root = configured
    module.configure(mode='CPU')
    values = module.parse(root / 'backend/.env')
    assert values['SMART_WARDROBE_AI_MODE'] == 'development'
    assert values['SMART_WARDROBE_VTON_ENABLED'] == 'false'
    assert values['SMART_WARDROBE_EMBEDDING_ENABLED'] == 'false'
    assert values['SMART_WARDROBE_FASHIONPEDIA_ATTRIBUTES_ENABLED'] == 'false'


@pytest.fixture
def resources(tmp_path, monkeypatch):
    module = script('finalized_resources')
    monkeypatch.setattr(module, 'BACKEND', tmp_path)
    monkeypatch.setattr(module, 'MANIFEST', tmp_path / 'manifest.json')
    blob = b'CPU-only file fixture, not a model'
    row = dict(path='models/test.bin', bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(), components=['student1'])
    module.MANIFEST.write_text(json.dumps(dict(version='finalized-resources-1.0.0', files=[row])))
    target = tmp_path / row['path']
    target.parent.mkdir()
    target.write_bytes(blob)
    return module, row, target, blob


def test_transfer_roundtrip_is_exact_and_model_only(resources, tmp_path):
    module, row, target, blob = resources
    bundle = tmp_path / 'bundle.zip'
    module.export_bundle(bundle, 'core')
    with zipfile.ZipFile(bundle) as archive:
        assert set(archive.namelist()) == {'MODEL_TRANSFER.json', row['path']}
    target.unlink()
    module.import_bundle(bundle, 'core')
    assert target.read_bytes() == blob
    module.import_bundle(bundle, 'core')
    with pytest.raises(ValueError, match='no overwrite'):
        module.export_bundle(bundle, 'core')


def test_transfer_never_overwrites_different_existing_asset(resources, tmp_path):
    module, row, target, blob = resources
    bundle = tmp_path / 'bundle.zip'
    module.export_bundle(bundle, 'core')
    target.write_bytes(b'preserve me')
    with pytest.raises(ValueError, match='no overwrite'):
        module.import_bundle(bundle, 'core')
    assert target.read_bytes() == b'preserve me'


@pytest.mark.parametrize('extra', ['../../secret.env', 'private.db', 'models/not-approved.bin'])
def test_transfer_rejects_non_allowlisted_content(resources, tmp_path, extra):
    module, row, target, blob = resources
    bundle = tmp_path / 'bad.zip'
    module.export_bundle(bundle, 'core')
    with zipfile.ZipFile(bundle, 'a') as archive:
        archive.writestr(extra, b'unapproved')
    with pytest.raises(ValueError, match='Unexpected transfer content'):
        module.import_bundle(bundle, 'core')


def test_transfer_rejects_wrong_manifest_identity(resources, tmp_path):
    module, row, target, blob = resources
    bundle = tmp_path / 'wrong.zip'
    with zipfile.ZipFile(bundle, 'w') as archive:
        archive.writestr('MODEL_TRANSFER.json', json.dumps(dict(version='finalized-model-transfer-1.0.0', manifest_sha256='0' * 64, scope='core')))
        archive.writestr(row['path'], blob)
    with pytest.raises(ValueError, match='identity differs'):
        module.import_bundle(bundle, 'core')


def test_transfer_rejects_corrupt_content_and_keeps_failure_evidence(resources, tmp_path):
    module, row, target, blob = resources
    bundle = tmp_path / 'corrupt.zip'
    with zipfile.ZipFile(bundle, 'w') as archive:
        archive.writestr('MODEL_TRANSFER.json', json.dumps(dict(version='finalized-model-transfer-1.0.0', manifest_sha256=module.digest(module.MANIFEST), scope='core')))
        archive.writestr(row['path'], b'x' * len(blob))
    target.unlink()
    with pytest.raises(ValueError, match='hash differs'):
        module.import_bundle(bundle, 'core')
    assert not target.exists()
    assert target.with_name(target.name + '.import-part').is_file()


def test_manifest_paths_cannot_escape_backend(resources):
    module, row, target, blob = resources
    row['path'] = '../escape.bin'
    module.MANIFEST.write_text(json.dumps(dict(version='finalized-resources-1.0.0', files=[row])))
    with pytest.raises(ValueError, match='Invalid resource path'):
        module.records('full')


def test_download_redirect_removes_cross_host_credentials():
    module = script('finalized_resources')
    request = urllib.request.Request('https://source.invalid/model', headers={'Authorization': 'Bearer disposable-test-only'})
    redirected = module.SafeRedirect().redirect_request(request, None, 302, '', {}, 'https://cdn.invalid/file')
    assert redirected.get_header('Authorization') is None
    same = module.SafeRedirect().redirect_request(request, None, 302, '', {}, 'https://source.invalid/other')
    assert same.get_header('Authorization') == 'Bearer disposable-test-only'


def test_missing_or_mismatched_assets_fail_without_download(resources, monkeypatch):
    module, row, target, blob = resources
    monkeypatch.setattr(module.urllib.request, 'build_opener', lambda *a: pytest.fail('No network requested'))
    target.write_bytes(b'wrong')
    with pytest.raises(ValueError, match='no overwrite'):
        module.verify('core')
    target.unlink()
    with pytest.raises(ValueError, match='Missing pinned resources'):
        module.verify('core')


def test_setup_uses_pinned_dependencies_and_metadata_only_nlp():
    source = (ROOT / 'scripts/Setup-Windows.ps1').read_text()
    assert 'requirements-finalized-windows.lock.txt' in source
    assert 'setup_semantic_nlp.py\') --metadata-only' in source
    assert 'initialise_finalized.py' in source
    assert 'restore_development' not in source
    for lock in ('windows', 'cpu'):
        content = (ROOT / f'backend/requirements-finalized-{lock}.lock.txt').read_text()
        assert 'spacy==3.8.18' in content and 'transformers==4.53.2' in content


def test_initialization_creates_only_disposable_account_then_preserves_it(tmp_path):
    database = tmp_path / 'smart_wardrobe.db'
    env = {**os.environ, 'SMART_WARDROBE_DATABASE': str(database), 'SMART_WARDROBE_DATA_DIR': str(tmp_path), 'SMART_WARDROBE_TOKEN_SECRET': 'test-only-generated-secret-' * 3}
    command = [sys.executable, str(ROOT / 'backend/scripts/initialise_finalized.py')]
    first = subprocess.run(command, cwd=ROOT / 'backend', env=env, capture_output=True, text=True, timeout=30)
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout)['disposable_demo_created'] is True
    with sqlite3.connect(database) as connection:
        user = connection.execute('select id,email,password_hash from users').fetchall()
        assert len(user) == 1 and user[0][1] == 'demo@smartwardrobe.local'
        assert connection.execute('select count(*) from garments').fetchone()[0] == 0
        connection.execute("update users set display_name='preserve local change'")
    second = subprocess.run(command, cwd=ROOT / 'backend', env=env, capture_output=True, text=True, timeout=30)
    assert second.returncode == 0, second.stderr
    assert json.loads(second.stdout)['disposable_demo_created'] is False
    with sqlite3.connect(database) as connection:
        assert connection.execute('select id,email,password_hash from users').fetchall() == user
        assert connection.execute('select display_name from users').fetchone()[0] == 'preserve local change'
    assert len(list((tmp_path / 'backups').glob('*.db'))) == 1


def test_configuration_preserves_pre_expansion_rollback(configured):
    module,root=configured
    (root/'backend/.env').write_text('SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=active_minilm_v2\n')
    module.configure()
    assert module.parse(root/'backend/.env')['SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE']=='active_minilm_v2'


def test_setup_preserves_independent_pre_shared_feature_rollbacks(configured):
    module,root=configured
    (root/'backend/.env').write_text('SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE=occasion_expansion_v1\nSMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.2.8\n')
    module.configure()
    values=module.parse(root/'backend/.env')
    assert values['SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE']=='occasion_expansion_v1'
    assert values['SMART_WARDROBE_REVIEWER_REQUEST_VERSION']=='outfit-review-request-1.2.8'


@pytest.mark.parametrize('profile',['activity_category_v1','attribute_cleanup_v1'])
def test_setup_preserves_attribute_cleanup_or_rollback_selector(configured,profile):
    module,root=configured
    (root/'backend/.env').write_text('SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE='+profile+'\nSMART_WARDROBE_REVIEWER_REQUEST_VERSION=outfit-review-request-1.3.0\nSMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION=account_completed_100_v1\n')
    module.configure();values=module.parse(root/'backend/.env')
    assert values['SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE']==profile
    assert values['SMART_WARDROBE_REVIEWER_REQUEST_VERSION']=='outfit-review-request-1.3.0'
    assert values['SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION']=='account_completed_100_v1'
