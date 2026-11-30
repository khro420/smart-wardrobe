"""Informational resource snapshot. No photo, attempt, worker or resource lease."""
from pathlib import Path
import math
import re
from tempfile import gettempdir
from threading import Lock
import time

import psutil

from . import guard
from .runtime import LOCAL_LOCK
from app.infrastructure.ai.gpu_runtime import _GPU_LOCK
from app.development.outfit_review_pilot import student1_runtime as source
from .readiness_windows import WindowsProbe

VERSION='student1-readiness-e18-3-0.1.0'
CHECK_LOCK=Lock()  # Serializes metadata queries only; extraction never uses it.


def coordination():
    # Observe only. Never acquire inference locks, open/create/remove a lease,
    # mark a photo or invoke an extractor.
    return LOCAL_LOCK.locked() or _GPU_LOCK.locked() or (Path(gettempdir())/'SmartWardrobe/qwen35-evaluation.lock').exists()


def identities(expected):
    for pid,created in expected.items():
        if psutil.Process(pid).create_time()!=created:raise RuntimeError('GPU PID identity changed')


def contributor(sample,expected,backend):
    pid=int(sample['instance'].split('_')[1]);name=None
    try:
        p=psutil.Process(pid)
        if p.create_time()==expected[pid]:
            candidate=p.name()
            if re.fullmatch(r'[A-Za-z0-9_. -]{1,80}',candidate):name=candidate
    except psutil.Error:pass
    return dict(pid=pid,name=name,scope='backend' if pid==backend else 'monitored_child_or_external',
        engine=sample['instance'].split('_engtype_',1)[-1],percent=sample['percent'])


def check(*,probe_factory=None,sleep=None):
    probe_factory=probe_factory or WindowsProbe;sleep=sleep or time.sleep
    result=dict(version=VERSION,status='unable_to_verify',ready=False,checked_at=time.time(),informational_only=True,
        resources_reserved=False,attempt_consumed=False,extraction_rechecks=True,
        checks=dict(ram=dict(met=None,available_gib=None,required_gib=8),gpu_memory=dict(met=None,free_mib=None,required_mib=guard.VRAM_FLOOR),
            jobs=dict(met=None,active_count=None),coordination=dict(met=None),quiet_gpu=dict(met=None,consecutive=0,required=guard.QUIET)),
        diagnostics=dict(code='monitor_unavailable',contributors=[]))
    if not CHECK_LOCK.acquire(blocking=False):result['diagnostics']['code']='check_in_progress';return result
    policy=guard.Policy();start=time.monotonic();seen={}
    try:
        if not source.available():result['diagnostics']['code']='extractor_unavailable';return result
        identity=guard.discover_backend();backend=identity['pid']
        base={backend:identity['created'],**{int(p):v for p,v in identity['children'].items()}}
        source.check_model_workers()
        with probe_factory() as probe:
            external=source.gpu_context_identities(probe.inventory(),set(base));expected={**base,**external}
            for _ in range(20):
                sleep(1)  # Same one-second rate-counter interval, not an automatic retry.
                if time.monotonic()-start>23:result['diagnostics']['code']='check_timed_out';break
                if guard.discover_backend()!=identity:raise RuntimeError('Backend identity/child coverage changed')
                source.check_model_workers();identities(expected)
                if source.gpu_context_identities(probe.inventory(),set(base))!=external:raise RuntimeError('GPU context inventory changed')
                counts=guard.job_counts();ram=psutil.virtual_memory().available/2**30;free=probe.free_vram()
                if not math.isfinite(ram) or ram<0 or type(free) is not int or free<0:raise RuntimeError('Invalid resource telemetry')
                checks=result['checks'];checks['ram'].update(met=ram>=8,available_gib=round(ram,2))
                checks['gpu_memory'].update(met=free>=guard.VRAM_FLOOR,free_mib=free)
                checks['jobs'].update(met=not any(counts.values()),active_count=sum(counts.values()))
                checks['coordination']['met']=not coordination()
                frame=probe.sample(set(expected));valid,peak=guard.measured_activity(frame,set(expected),time.time())
                reason=policy.activity(valid,peak)
                checks['quiet_gpu'].update(met=valid and policy.quiet>=guard.QUIET,consecutive=policy.quiet)
                if not valid:result['diagnostics']['code']='invalid_gpu_telemetry';break
                samples=frame['samples'] if isinstance(frame['samples'],list) else [frame['samples']]
                for sample in samples:
                    if sample['percent']>guard.ACTIVITY_EPSILON:
                        row=contributor(sample,expected,backend);key=(row['pid'],row['engine'])
                        if key not in seen or row['percent']>seen[key]['percent']:seen[key]=row
                result['diagnostics']['contributors']=list(seen.values())[:32]
                if not checks['jobs']['met'] or not checks['coordination']['met']:result['status']='conflicting_processing';break
                if not checks['ram']['met']:result['status']='insufficient_ram';break
                if not checks['gpu_memory']['met']:result['status']='insufficient_vram';break
                if reason:result['status']='gpu_activity';break
                if policy.quiet>=guard.QUIET:
                    # Snapshot validation only; no token/approval/reservation is issued.
                    identities(expected)
                    source.check_model_workers()
                    fresh_counts=guard.job_counts();checks['jobs'].update(met=not any(fresh_counts.values()),active_count=sum(fresh_counts.values()))
                    checks['coordination']['met']=not coordination()
                    if not checks['coordination']['met'] or not checks['jobs']['met']:result['status']='conflicting_processing';break
                    if guard.discover_backend()!=identity or source.gpu_context_identities(probe.inventory(),set(base))!=external:raise RuntimeError('Source coverage changed')
                    fresh_ram=psutil.virtual_memory().available/2**30;fresh_free=probe.free_vram()
                    if not math.isfinite(fresh_ram) or type(fresh_free) is not int or fresh_free<0:raise RuntimeError('Invalid final resources')
                    checks['ram'].update(met=fresh_ram>=8,available_gib=round(fresh_ram,2));checks['gpu_memory'].update(met=fresh_free>=guard.VRAM_FLOOR,free_mib=fresh_free)
                    if not checks['ram']['met']:result['status']='insufficient_ram';break
                    if not checks['gpu_memory']['met']:result['status']='insufficient_vram';break
                    if not guard.measured_activity(frame,set(expected),time.time())[0]:raise RuntimeError('GPU telemetry became stale')
                    result.update(status='ready',ready=True);break
            else:result['status']='gpu_activity' if seen else 'unable_to_verify'
        if result['status']!='unable_to_verify':result['diagnostics']['code']=result['status']
    except source.ModelWorkerConflict:
        result['status']='conflicting_processing';result['checks']['jobs'].update(met=False)
        result['diagnostics']['code']='model_worker_detected'
    except Exception:
        # Unreadable identities, native API/dependency failures and missing job
        # data are unknown, never silently treated as quiet or returned as paths.
        result.update(status='unable_to_verify',ready=False);result['diagnostics']['code']='monitor_unavailable'
    finally:
        result['checked_at']=time.time();CHECK_LOCK.release()
    return result
