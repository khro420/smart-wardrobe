"""Launcher identity controls with fake processes; harmless native test separately."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import pytest
import sqlite3

spec=importlib.util.spec_from_file_location('owned_services',Path(__file__).resolve().parents[2]/'scripts/owned_services.py')
owned=importlib.util.module_from_spec(spec);spec.loader.exec_module(owned)


def fake(pid=1,created=10,args=None,exe='python.exe',cwd='backend',children=(),parent=None):
    return SimpleNamespace(pid=pid,create_time=lambda:created,cmdline=lambda:args or ['python.exe'],exe=lambda:exe,cwd=lambda:cwd,
                           children=lambda **kw:list(children),parent=lambda:parent)


def test_pid_reuse_or_changed_command_never_stops_anything(monkeypatch):
    process=fake();entry=owned.identity(process,'backend');calls=[]
    process.terminate=lambda:calls.append(1)
    other=fake(created=11);monkeypatch.setattr(owned.psutil,'Process',lambda pid:other)
    with pytest.raises(RuntimeError,match='nothing was stopped'):owned.stop_verified([entry])
    assert not calls


def test_foreign_port_owner_fails_before_stop(tmp_path,monkeypatch):
    connection=SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(port=8000),pid=1)
    monkeypatch.setattr(owned.psutil,'net_connections',lambda **kw:[connection])
    monkeypatch.setattr(owned.psutil,'Process',lambda pid:fake())
    monkeypatch.setattr(owned,'service_kind',lambda p,r:None)
    with pytest.raises(RuntimeError,match='unverified owner'):owned.discover(tmp_path,(8000,3000))


def test_independent_listener_is_discovered_without_old_parent(tmp_path,monkeypatch):
    process=fake();connection=SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(port=8000),pid=1)
    monkeypatch.setattr(owned.psutil,'net_connections',lambda **kw:[connection])
    monkeypatch.setattr(owned.psutil,'Process',lambda pid:process)
    monkeypatch.setattr(owned,'service_kind',lambda p,r:'backend')
    entries,listeners=owned.discover(tmp_path,(8000,3000),True)
    assert entries[0]['pid']==1 and listeners[0]['kind']=='backend'


def test_unknown_child_blocks_cleanup(tmp_path,monkeypatch):
    child=fake(pid=2);process=fake(children=[child]);connection=SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(port=8000),pid=1)
    monkeypatch.setattr(owned.psutil,'net_connections',lambda **kw:[connection])
    monkeypatch.setattr(owned.psutil,'Process',lambda pid:process)
    monkeypatch.setattr(owned,'service_kind',lambda p,r:'backend' if p.pid==1 else None)
    with pytest.raises(RuntimeError,match='unverified child'):owned.discover(tmp_path,(8000,3000))


def test_active_jobs_block_shutdown_and_read_only_check_preserves_records(tmp_path,monkeypatch):
    monkeypatch.delenv('SMART_WARDROBE_DATA_DIR',raising=False);monkeypatch.delenv('SMART_WARDROBE_DATABASE',raising=False)
    root=tmp_path/'checkout';(root/'storage').mkdir(parents=True)
    database=root/'storage/smart_wardrobe.db'
    with sqlite3.connect(database) as conn:
        conn.execute('CREATE TABLE processing_jobs(id,status)');conn.execute("INSERT INTO processing_jobs VALUES ('cpu','processing')")
    with pytest.raises(RuntimeError,match='Active processing'):owned.ensure_idle(root)
    with sqlite3.connect(database) as conn:
        assert conn.execute('SELECT * FROM processing_jobs').fetchall()==[('cpu','processing')]
