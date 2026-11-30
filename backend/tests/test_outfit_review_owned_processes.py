"""E18.4 CPU-only ownership proof; no extraction/model execution or GPU queries."""
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from types import SimpleNamespace
import json
import os
import subprocess
import sys
import time

import psutil
import pytest

from app.application.outfit_review import windows_job as w
from app.application.outfit_review import guard as g
from app.development.outfit_review_pilot import student1_runtime as runtime


@pytest.fixture
def graph(monkeypatch):
    rows={10:dict(birth=100,created=1.,parent=1,member=True,exe=sys.executable,command=['python','-m','cpu_only','nonce']),
          11:dict(birth=110,created=2.,parent=10,member=True,exe=sys.executable,command=['python','-m','cpu_only','nonce']),
          90:dict(birth=900,created=9.,parent=1,member=False,exe=sys.executable,command=['python','run_yolo.py'])}
    class Task:
        def __init__(self,pid):
            if pid not in rows:raise psutil.NoSuchProcess(pid)
            self.pid=pid
        def create_time(self):return rows[self.pid]['created']
        def ppid(self):return rows[self.pid]['parent']
        def exe(self):return rows[self.pid]['exe']
        def cmdline(self):return rows[self.pid]['command']
        def children(self):return [Task(pid) for pid,row in rows.items() if row['parent']==self.pid]
        @property
        def info(self):return dict(name='python.exe',cmdline=self.cmdline())
    job=w.OwnedJob.__new__(w.OwnedJob)
    job.handle=1;job._lock=RLock();job._roots={10:(100,1.)};job._seen={10:(100,1.)};job._resumed=set()
    @contextmanager
    def process(pid,assign=False):
        task=Task(pid)
        if rows[pid].get('unreadable'):raise RuntimeError('Unreadable identity')
        yield pid,(rows[pid]['birth'],task.create_time())
        if pid not in rows:raise RuntimeError('Disappeared identity')
    monkeypatch.setattr(job,'_process',process)
    monkeypatch.setattr(job,'_member',lambda pid: rows[pid]['member'])
    monkeypatch.setattr(job,'_alive',lambda pid: Task(pid))
    monkeypatch.setattr(job,'_assign',lambda pid,handle=None: rows[pid].update(member=True))
    monkeypatch.setattr(job,'_new_job',lambda: 2)
    monkeypatch.setattr(w.psutil,'Process',Task)
    return job,rows,Task


def test_job_member_descendant_and_foreign_process(graph):
    job,rows,_=graph
    assert job.owns(10,1.) and job.owns(11,2.)
    assert not job.owns(90,9.)
    rows[90].update(member=True)
    # Even job membership cannot authorize an unrelated unanchored process.
    with pytest.raises(psutil.NoSuchProcess):job.owns(90,9.)


def test_resume_is_single_use_and_requires_a_registered_root(graph,monkeypatch):
    job,rows,Task=graph
    monkeypatch.setattr(Task,'threads',lambda self:[SimpleNamespace(id=100)],raising=False)
    calls=[]
    job.kernel=SimpleNamespace(OpenThread=lambda *a:100,GetProcessIdOfThread=lambda _:10,
        ResumeThread=lambda _:(calls.append('resume'),1)[1],CloseHandle=lambda _:calls.append('close'))
    with pytest.raises(RuntimeError,match='unverified owned root'):job.resume(11)
    job.resume(10)
    with pytest.raises(RuntimeError,match='already resumed'):job.resume(10)
    assert calls==['resume','close']


def test_owned_helper_roots_and_their_members_are_verified_independently(graph):
    job,rows,_=graph
    rows[90].update(member=True)
    job._roots[90]=(900,9.)
    assert job.owns(90,9.)
    # A registered helper's loss of membership cannot become an exemption.
    rows[90]['member']=False
    with pytest.raises(RuntimeError,match='job membership changed'):job.owns(90,9.)


def test_guard_helper_attach_resume_order_and_partial_start_cleanup(tmp_path,monkeypatch):
    events=[]
    process=SimpleNamespace(pid=501,poll=lambda:None,terminate=lambda:events.append('terminate'),
        wait=lambda timeout:events.append('wait'))
    def spawn(command,**kw):
        assert kw['creationflags']==(0x08000004 if command[0]=='powershell.exe' else 0x0000000C)
        events.append('spawn')
        if events.count('spawn')==2:raise OSError('CPU mock missing activity helper')
        return process
    job=SimpleNamespace(attach=lambda pid:events.append('attach'),resume=lambda pid:events.append('resume'))
    monkeypatch.setattr(g.subprocess,'Popen',spawn)
    monitor=g.Guard(tmp_path,dict(pid=42,children={}),monitor_job=job)
    with pytest.raises(OSError,match='CPU mock'):monitor.__enter__()
    assert events==['spawn','attach','resume','spawn','terminate','wait']
    assert monitor.stop.is_set()


@pytest.mark.parametrize('command',[['python','-m','cpu_only','nonce'],['python','run_yolo.py']])
def test_unverified_child_is_never_adopted_even_with_matching_invocation(graph,command):
    job,rows,_=graph;rows[11].update(member=False,command=command)
    assert not job.owns(11)
    assert not rows[11]['member']


@pytest.mark.parametrize('member,thread_owner,count,nthreads',[(False,10,1,1),(True,90,1,1),(True,10,0,1),(True,10,2,1),(True,10,1,2)])
def test_resume_fails_closed_for_unverified_thread_or_suspension(graph,monkeypatch,member,thread_owner,count,nthreads):
    job,rows,Task=graph;rows[10]['member']=member
    monkeypatch.setattr(Task,'threads',lambda self:[SimpleNamespace(id=100)]*nthreads,raising=False)
    events=[]
    job.kernel=SimpleNamespace(OpenThread=lambda *a:100,GetProcessIdOfThread=lambda _:thread_owner,
        ResumeThread=lambda _:(events.append('resume'),count)[1],CloseHandle=lambda _:events.append('close'))
    with pytest.raises(RuntimeError):job.resume(10)
    assert events.count('resume')<=1
    if member and nthreads==1:assert events[-1]=='close'


@pytest.mark.parametrize('change',[dict(birth=111,created=2.1),dict(unreadable=True),dict(parent=90),dict(parent=88),dict(member=False)])
def test_reused_unreadable_unanchored_or_missing_identity_never_exempted(graph,change):
    job,rows,_=graph;assert job.owns(11)
    rows[11].update(change)
    try:value=job.owns(11,2.)
    except (RuntimeError,psutil.Error):return
    assert value is False


def test_parent_birth_reuse_and_explicit_birth_mismatch_fail_closed(graph):
    job,rows,_=graph
    with pytest.raises(RuntimeError,match='creation identity'):job.owns(11,5.)
    rows[11]['birth']=99
    with pytest.raises(RuntimeError,match='parent PID was reused'):job.owns(11)


def test_ancestry_change_during_proof_fails_closed(graph,monkeypatch):
    job,rows,Task=graph;original=Task.ppid;seen=[]
    def parent(task):
        if task.pid==11:
            seen.append(1)
            return 10 if len(seen)==1 else 90
        return original(task)
    monkeypatch.setattr(Task,'ppid',parent)
    with pytest.raises(RuntimeError,match='ancestry or identity changed'):job.owns(11)


def test_disappearing_parent_and_closed_job_fail_closed(graph,monkeypatch):
    job,rows,Task=graph
    def disappear(pid):
        if pid==11:rows.pop(10,None)
    monkeypatch.setattr(job,'_member',lambda pid:(disappear(pid),rows[pid]['member'])[1])
    with pytest.raises(psutil.NoSuchProcess):job.owns(11)
    job.handle=None
    with pytest.raises(RuntimeError,match='closed'):job.owns(11)


def test_both_scanners_use_same_job_proof_and_still_reject_foreign_workers(graph,monkeypatch):
    job,rows,Task=graph
    rows[11]['command']=['python','-m','app.development.outfit_review_pilot.student1_worker','private-nonce']
    monkeypatch.setattr(psutil,'process_iter',lambda *a:[Task(10),Task(11)])
    runtime.check_model_workers(10,owned_job=job)
    assert runtime.gpu_context_identities({10,11,90},(),10,owned_job=job)=={90:9.}
    monkeypatch.setattr(psutil,'process_iter',lambda *a:[Task(11),Task(90)])
    with pytest.raises(runtime.ModelWorkerConflict):runtime.check_model_workers(10,owned_job=job)
    with pytest.raises(RuntimeError,match='no verified job'):runtime.check_model_workers(10)
    with pytest.raises(RuntimeError,match='no verified job'):runtime.gpu_context_identities({10,11},(),10)


def test_bound_protected_foreign_context_stays_foreign_without_owned_exemption(graph,monkeypatch):
    job,rows,_=graph;rows[90]['unreadable']=True
    with pytest.raises(RuntimeError):runtime.gpu_context_identities({90},(),owned_job=job)
    assert runtime.gpu_context_identities({90},(),owned_job=job,expected_external={90:9.})=={90:9.}
    assert not rows[90]['member']
    rows[90]['created']=9.1
    with pytest.raises(RuntimeError,match='birth changed'):
        runtime.gpu_context_identities({90},(),owned_job=job,expected_external={90:9.})


def test_expected_foreign_binding_cannot_exempt_unverified_model_root(graph):
    job,_,_=graph
    with pytest.raises(RuntimeError,match='no verified job'):
        runtime.gpu_context_identities({90},(),90,owned_job=job,expected_external={90:9.})


def test_unreadable_owned_identity_is_not_swallowed_as_vanished_scan_entry(graph,monkeypatch):
    job,rows,Task=graph
    rows[11]['command']=['python','run_yolo.py'];rows[11]['unreadable']=True
    monkeypatch.setattr(psutil,'process_iter',lambda *a:[Task(11)])
    with pytest.raises(RuntimeError,match='Cannot verify owned'):runtime.check_model_workers(10,owned_job=job)
    with pytest.raises(RuntimeError,match='Cannot verify owned'):runtime.gpu_context_identities({11},(),owned_job=job)


@pytest.mark.skipif(os.name!='nt',reason='Actual Windows venv/job behavior')
def test_actual_stdlib_venv_launcher_interpreter_scanners_and_job_cleanup(tmp_path,monkeypatch):
    """Launch ONLY stdlib code. Attach while suspended, before venv execution.

    Model-like arguments exist only in the mocked scan inventory, never in the
    real command line, so running services cannot mistake this test for inference.
    """
    probe=tmp_path/'cpu-identity.json'
    code='import os,json,sys,ctypes;from pathlib import Path;Path(sys.argv[1]).write_text(json.dumps([os.getpid(),os.getppid(),int(ctypes.WinDLL("kernel32").GetConsoleWindow()),sys.stdin is not None]));sys.stdin.readline()'
    tail=['-c',code,str(probe)]
    before={str(p.pid):p.create_time() for p in psutil.Process().children(recursive=True)}
    job=w.OwnedJob()
    proc=None;child=None
    try:
        proc=subprocess.Popen([sys.executable,*tail],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,creationflags=0x08000004,text=True)
        job.attach(proc.pid)
        assert job.owns(proc.pid) and not probe.exists()
        job.resume(proc.pid)
        deadline=time.monotonic()+5
        while not probe.exists() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.02)
        assert probe.exists(),'Harmless interpreter did not publish identity'
        child,parent,console,stdin_available=json.loads(probe.read_text())
        assert child!=proc.pid and parent==proc.pid,'Run using the existing Windows venv interpreter'
        assert console==0 and stdin_available,'No separate terminal; parent permit pipe remains usable'
        assert job.owns(child,psutil.Process(child).create_time())
        evidence=dict(launcher=dict(pid=proc.pid,identity=job._roots[proc.pid]),
            interpreter=dict(pid=child,created=psutil.Process(child).create_time(),parent=parent),
            creationflags='CREATE_SUSPENDED | CREATE_NO_WINDOW',before_execution_attached=True,
            separate_interpreter_pid=True)
        entries=[SimpleNamespace(pid=pid,create_time=psutil.Process(pid).create_time,
            info=dict(name='python.exe',cmdline=['python','-m','app.development.outfit_review_pilot.student1_worker','mock-only']))
            for pid in (proc.pid,child)]
        with monkeypatch.context() as scan:
            scan.setattr(psutil,'process_iter',lambda *a:entries)
            runtime.check_model_workers(proc.pid,owned_job=job)
        assert runtime.gpu_context_identities({proc.pid,child},(),proc.pid,owned_job=job)=={}
        monitor=g.Guard(tmp_path,dict(pid=os.getpid(),created=psutil.Process().create_time(),children=before),monitor_job=job)
        monitor.verify_processes()
        evidence.update(model_scan='mock inventory; both owned',gpu_scan='mock context inventory; both owned',
            backend_tree='actual tree; verified job/birth/ancestry',model_execution=False)
        with pytest.raises(subprocess.TimeoutExpired):proc.wait(timeout=.03)
    finally:
        job.close()
        if proc is not None:
            if proc.stdin is not None:proc.stdin.close()
            proc.wait(timeout=5)
    # Windows can retain a terminated PID while an observer still holds a
    # process handle. Verify exit, rather than mistake that for running work.
    try:psutil.Process(child).wait(timeout=5)
    except psutil.NoSuchProcess:pass
    assert proc.returncode is not None
    evidence.update(owned_job_closed=True,launcher_exit=proc.returncode,interpreter_exit_verified=True)
    (tmp_path/'CPU_PROOF.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    with pytest.raises(RuntimeError,match='closed'):job.owns(child)


@pytest.mark.skipif(os.name!='nt',reason='Actual Windows result/exit handoff')
def test_native_result_waits_for_parent_ack_while_ownership_remains_live(tmp_path):
    from threading import Event,Thread
    marker=tmp_path/'cpu-result.json';identity=tmp_path/'child.json'
    code=('import os,json,sys;from pathlib import Path;'
        'Path(sys.argv[1]).write_text(json.dumps([os.getpid(),os.getppid()]));'
        'permit=sys.stdin.readline().strip();'
        'Path(sys.argv[2]).write_text(json.dumps({"cpu_only":True}));'
        'assert sys.stdin.readline().strip()==permit+"-result-accepted"')
    job=w.OwnedJob();proc=None;stop=Event();errors=[];thread=None
    try:
        proc=subprocess.Popen([sys.executable,'-B','-c',code,str(identity),str(marker)],
            stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True,creationflags=0x08000004)
        job.attach(proc.pid);job.resume(proc.pid);proc.stdin.write('CPU_ONLY_PERMIT\n');proc.stdin.flush()
        deadline=time.monotonic()+5
        while not marker.exists() and time.monotonic()<deadline:time.sleep(.02)
        assert json.loads(marker.read_text())=={'cpu_only':True}
        child,parent=json.loads(identity.read_text());born=psutil.Process(child).create_time()
        assert parent==proc.pid and proc.poll() is None
        def observe():
            while not stop.is_set():
                try:assert job.owns(child,born)
                except Exception as error:errors.append(error);return
                stop.wait(.01)
        thread=Thread(target=observe);thread.start();time.sleep(.1)
        assert not errors and proc.poll() is None
        # Stop/join observations while the verified worker is still held.
        stop.set();thread.join(timeout=2);assert not thread.is_alive()
        proc.stdin.write('CPU_ONLY_PERMIT-result-accepted\n');proc.stdin.flush();proc.stdin.close()
        assert proc.wait(timeout=5)==0 and not errors
        # Native liveness remains strict; no stale-PID ownership exemption.
        with pytest.raises(RuntimeError):job.owns(child,born)
    finally:
        stop.set()
        if thread is not None:thread.join(timeout=2)
        job.close()
        if proc is not None:
            if not proc.stdin.closed:proc.stdin.close()
            proc.wait(timeout=5)


def test_guard_shutdown_waits_for_inflight_ownership_observation(tmp_path):
    from threading import Event,Thread
    entered=Event();release=Event();terminated=Event()
    guard=g.Guard(tmp_path,dict(pid=os.getpid(),created=psutil.Process().create_time(),children={}))
    class Helper:
        running=True
        def poll(self):return None if self.running else 0
        def terminate(self):self.running=False;terminated.set()
        def wait(self,timeout):return 0
    guard.gpu=Helper()
    def observe():
        with guard.lock:entered.set();release.wait(2)
    observer=Thread(target=observe);observer.start();assert entered.wait(2)
    cleanup=Thread(target=lambda:guard.__exit__(None,None,None));cleanup.start()
    try:
        assert not terminated.wait(.05) and not guard.stop.is_set()
    finally:release.set();observer.join(2);cleanup.join(2)
    assert terminated.is_set() and guard.stop.is_set() and not cleanup.is_alive()
