"""Own-worker lifetime: Windows closes this job on parent exit, killing children.

Only freshly server-spawned workers/helpers are attached. Never attach an
existing service or user process. Venv launchers must join before they execute.
"""
import ctypes
from ctypes import wintypes as W
import os
from contextlib import contextmanager, ExitStack
from threading import RLock

import psutil


class OwnedJob:
    def __init__(self):
        if os.name != "nt":
            raise OSError("Windows owned-worker supervision required")
        class Basic(ctypes.Structure):
            _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64), ("flags", W.DWORD),
                        ("min_working", ctypes.c_size_t), ("max_working", ctypes.c_size_t), ("active", W.DWORD),
                        ("affinity", ctypes.c_size_t), ("priority", W.DWORD), ("scheduling", W.DWORD)]
        class IO(ctypes.Structure):
            _fields_ = [(name, ctypes.c_uint64) for name in ("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes")]
        class Extended(ctypes.Structure):
            _fields_ = [("basic", Basic), ("io", IO), ("process_memory", ctypes.c_size_t),
                        ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t), ("peak_job", ctypes.c_size_t)]
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, W.LPCWSTR]
        self.kernel.CreateJobObjectW.restype = W.HANDLE
        self.kernel.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
        self.kernel.SetInformationJobObject.restype = W.BOOL
        self.kernel.AssignProcessToJobObject.argtypes = [W.HANDLE, W.HANDLE]
        self.kernel.AssignProcessToJobObject.restype = W.BOOL
        self.kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
        self.kernel.OpenProcess.restype = W.HANDLE
        self.kernel.CloseHandle.argtypes = [W.HANDLE]
        self.kernel.CloseHandle.restype = W.BOOL
        self.kernel.IsProcessInJob.argtypes = [W.HANDLE, W.HANDLE, ctypes.POINTER(W.BOOL)]
        self.kernel.IsProcessInJob.restype = W.BOOL
        self.kernel.GetProcessTimes.argtypes = [W.HANDLE] + [ctypes.POINTER(W.FILETIME)] * 4
        self.kernel.GetProcessTimes.restype = W.BOOL
        self.kernel.GetExitCodeProcess.argtypes = [W.HANDLE, ctypes.POINTER(W.DWORD)]
        self.kernel.GetExitCodeProcess.restype = W.BOOL
        self.kernel.OpenThread.argtypes = [W.DWORD, W.BOOL, W.DWORD]
        self.kernel.OpenThread.restype = W.HANDLE
        self.kernel.GetProcessIdOfThread.argtypes = [W.HANDLE]
        self.kernel.GetProcessIdOfThread.restype = W.DWORD
        self.kernel.ResumeThread.argtypes = [W.HANDLE]
        self.kernel.ResumeThread.restype = W.DWORD
        self._lock = RLock()
        self._roots = {}
        self._seen = {}
        self._resumed = set()
        limits = Extended()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        self._limits = limits
        self.handle = self._new_job()

    def _new_job(self):
        handle = self.kernel.CreateJobObjectW(None, None)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        if not self.kernel.SetInformationJobObject(handle, 9, ctypes.byref(self._limits), ctypes.sizeof(self._limits)):
            error = ctypes.WinError(ctypes.get_last_error())
            self.kernel.CloseHandle(handle)
            raise error
        return handle

    def attach(self, pid):
        # Only called by the server for its own freshly spawned Popen roots.
        with self._lock, self._process(pid, assign=True) as (handle, identity):
            self._require_open()
            if pid in self._roots:
                raise RuntimeError('Owned process root was already attached')
            self._assign(handle)
            if not self._member(handle):
                raise RuntimeError('Owned worker job attachment could not be verified')
            self._roots[pid] = identity
            self._remember(pid, identity)

    def _require_open(self):
        if not self.handle:
            raise RuntimeError('Owned worker job is closed')

    def _assign(self, process):
        if not self.kernel.AssignProcessToJobObject(self.handle, process):
            raise ctypes.WinError(ctypes.get_last_error())

    def _member(self, process):
        self._require_open()
        value = W.BOOL()
        if not self.kernel.IsProcessInJob(process, self.handle, ctypes.byref(value)):
            raise ctypes.WinError(ctypes.get_last_error())
        return bool(value.value)

    def _birth(self, process):
        fields = [W.FILETIME() for _ in range(4)]
        if not self.kernel.GetProcessTimes(process, *(ctypes.byref(x) for x in fields)):
            raise ctypes.WinError(ctypes.get_last_error())
        return (fields[0].dwHighDateTime << 32) | fields[0].dwLowDateTime

    def _alive(self, process):
        value = W.DWORD()
        if not self.kernel.GetExitCodeProcess(process, ctypes.byref(value)):
            raise ctypes.WinError(ctypes.get_last_error())
        if value.value != 259:  # STILL_ACTIVE
            raise RuntimeError('Owned process exited during identity verification')

    @contextmanager
    def _process(self, pid, assign=False):
        # Pin the kernel process object throughout verification/assignment. The
        # native birth timestamp also binds psutil's PID-based observations.
        handle = self.kernel.OpenProcess(0x1000 | (0x0101 if assign else 0), False, pid)
        if not handle:
            raise RuntimeError('Cannot establish owned process identity')
        try:
            self._alive(handle)
            birth = self._birth(handle)
            created = psutil.Process(pid).create_time()
            if abs(created - (birth / 10**7 - 11644473600)) > .00001:
                raise RuntimeError('Owned process creation identity changed')
            yield handle, (birth, created)
            self._alive(handle)
            if psutil.Process(pid).create_time() != created:
                raise RuntimeError('Owned process PID identity changed')
        finally:
            self.kernel.CloseHandle(handle)

    def _remember(self, pid, identity):
        if pid in self._seen and self._seen[pid] != identity:
            raise RuntimeError('Owned process PID was reused')
        self._seen[pid] = identity

    def resume(self, pid):
        """Resume exactly one fresh suspended root, after verified job attachment.

        Popen closes its initial thread handle. Reopen the sole suspended thread
        while pinning and verifying the process, and verify the thread's owner.
        Never resume an existing process or an arbitrary worker descendant.
        """
        with self._lock, self._process(pid) as (process, identity):
            if pid in self._resumed:
                raise RuntimeError('Owned worker was already resumed; no retry')
            if self._roots.get(pid) != identity or not self._member(process):
                raise RuntimeError('Cannot resume an unverified owned root')
            threads = psutil.Process(pid).threads()
            if len(threads) != 1:
                raise RuntimeError('Fresh suspended worker thread identity is uncertain')
            thread = self.kernel.OpenThread(0x0802, False, threads[0].id)  # QUERY_LIMITED | SUSPEND_RESUME
            if not thread:
                raise RuntimeError('Cannot establish suspended worker thread identity')
            try:
                if self.kernel.GetProcessIdOfThread(thread) != pid:
                    raise RuntimeError('Suspended worker thread ownership changed')
                # A different suspension count is not silently repaired/retried.
                if self.kernel.ResumeThread(thread) != 1:
                    raise RuntimeError('Unexpected owned worker suspension state')
                self._resumed.add(pid)
            finally:
                self.kernel.CloseHandle(thread)

    def owns(self, pid, expected_created=None):
        """Prove live job membership, birth identity AND a stable anchored chain.

        False means an unowned process; unreadable/changing proof raises and
        admission fails closed. Keep handles pinned until the entire chain has
        been rechecked. Remember observed births to reject PID reuse.
        """
        with self._lock, ExitStack() as stack:
            self._require_open()
            chain = []
            current = pid
            for _ in range(64):
                if any(row[0] == current for row in chain):
                    raise RuntimeError('Owned process ancestry is cyclic')
                handle, identity = stack.enter_context(self._process(current))
                if current == pid and expected_created is not None and identity[1] != expected_created:
                    raise RuntimeError('Owned process creation identity changed')
                if current in self._seen and self._seen[current] != identity:
                    raise RuntimeError('Owned process PID was reused')
                task = psutil.Process(current)
                parent = task.ppid()
                member = self._member(handle)
                if current in self._roots:
                    if identity != self._roots[current] or not member:
                        raise RuntimeError('Owned root identity or job membership changed')
                    chain.append((current, identity, parent, handle))
                    break
                if not member:
                    return False
                chain.append((current, identity, parent, handle))
                current = parent
            else:
                raise RuntimeError('Owned process ancestry cannot be established')
            for child, identity, parent, handle in chain:
                ancestor = next((row for row in chain if row[0] == parent), None)
                if ancestor is not None and identity[0] < ancestor[1][0]:
                    raise RuntimeError('Owned process parent PID was reused')
                self._alive(handle)
                task = psutil.Process(child)
                if task.create_time() != identity[1] or task.ppid() != parent or not self._member(handle):
                    raise RuntimeError('Owned process ancestry or identity changed')
                self._remember(child, identity)
            return True

    def close(self):
        with self._lock:
            if self.handle:
                self.kernel.CloseHandle(self.handle)
                self.handle = None

    def __enter__(self):
        return self

    def __exit__(self, *exception):
        self.close()
