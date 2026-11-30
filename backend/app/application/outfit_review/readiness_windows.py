"""In-process metadata only: NVML + Windows PDH. No CUDA/model or subprocess.

PDH uses the same GPU Engine wildcard/format as gpu_activity.ps1. Rate counters
are primed, then collected at least one second apart by the caller.
"""
import ctypes as c
from datetime import datetime,timedelta
import math
import os
import re


def pdh_timestamp(ticks):
    # PDH raw collection timestamps are LOCAL wall-clock FILETIME, unlike the
    # usual UTC FILETIME convention. Match Get-Counter's DateTimeOffset handling.
    # Convert using the OS timezone, never an inferred/adjusted freshness offset.
    return (datetime(1601,1,1)+timedelta(microseconds=ticks//10)).timestamp()


class WindowsProbe:
    def __enter__(self):
        if os.name!='nt':raise RuntimeError('Windows monitoring unavailable')
        self.query=c.c_void_p();self.counter=c.c_void_p();self.nvml=None
        try:
            import pynvml
            pynvml.nvmlInit();self.nvml=pynvml
            if pynvml.nvmlDeviceGetCount()!=1:raise RuntimeError('Single NVIDIA adapter identity required')
            self.device=pynvml.nvmlDeviceGetHandleByIndex(0)
            self.pdh=c.WinDLL('pdh.dll')
            ulong=c.c_uint32;pointer=c.c_void_p
            signatures={
                'PdhOpenQueryW':([c.c_wchar_p,c.c_size_t,c.POINTER(pointer)],ulong),
                'PdhAddEnglishCounterW':([pointer,c.c_wchar_p,c.c_size_t,c.POINTER(pointer)],ulong),
                'PdhCollectQueryDataWithTime':([pointer,c.POINTER(c.c_int64)],ulong),
                'PdhGetFormattedCounterArrayW':([pointer,ulong,c.POINTER(ulong),c.POINTER(ulong),pointer],ulong),
                'PdhCloseQuery':([pointer],ulong)}
            for name,(args,result) in signatures.items():
                function=getattr(self.pdh,name);function.argtypes=args;function.restype=result
            self._ok(self.pdh.PdhOpenQueryW(None,0,c.byref(self.query)))
            self._ok(self.pdh.PdhAddEnglishCounterW(self.query,r'\GPU Engine(*)\Utilization Percentage',0,c.byref(self.counter)))
            self.collect()  # First raw sample only; never counts as a quiet interval.
            return self
        except BaseException:
            self.__exit__(None,None,None);raise

    @staticmethod
    def _ok(status):
        if status:raise RuntimeError('Windows GPU telemetry unavailable')

    def collect(self):
        stamp=c.c_int64();self._ok(self.pdh.PdhCollectQueryDataWithTime(self.query,c.byref(stamp)))
        return pdh_timestamp(stamp.value)

    def inventory(self):
        # Same compute-context inventory as nvidia-smi --query-compute-apps.
        # Membership is NOT treated as model execution or as activity.
        return {int(row.pid) for row in self.nvml.nvmlDeviceGetComputeRunningProcesses(self.device)}

    def free_vram(self):return int(self.nvml.nvmlDeviceGetMemoryInfo(self.device).free//2**20)

    def sample(self,expected):
        stamp=self.collect();size=c.c_uint32();count=c.c_uint32()
        status=self.pdh.PdhGetFormattedCounterArrayW(self.counter,0x200,c.byref(size),c.byref(count),None)
        if status!=0x800007D2 or not 0<size.value<=4*1024**2:raise RuntimeError('GPU engine counter buffer unavailable')
        buffer=c.create_string_buffer(size.value)
        self._ok(self.pdh.PdhGetFormattedCounterArrayW(self.counter,0x200,c.byref(size),c.byref(count),c.cast(buffer,c.c_void_p)))
        class Number(c.Union):_fields_=[('double',c.c_double),('large',c.c_int64),('pointer',c.c_void_p)]
        class Value(c.Structure):_fields_=[('status',c.c_uint32),('value',Number)]
        class Item(c.Structure):_fields_=[('name',c.c_wchar_p),('formatted',Value)]
        if not 0<count.value<=10000 or count.value*c.sizeof(Item)>size.value:raise RuntimeError('Invalid GPU counter inventory')
        rows=c.cast(buffer,c.POINTER(Item));samples=[];observed=set();valid=True;self.last_invalid=[]
        for index in range(count.value):
            row=rows[index];percent=row.formatted.value.double;state=row.formatted.status
            if state not in (0,1) or not math.isfinite(percent) or percent<0:
                valid=False;self.last_invalid.append(dict(instance=row.name,status=state,percent=repr(percent)))
            name=row.name or '';match=re.match(r'^pid_(\d+)_',name)
            if match:
                pid=int(match[1]);observed.add(pid)
                if pid in expected:samples.append(dict(instance=name,status=state,percent=percent))
        return dict(version='gpu-engine-activity-1.1.0',time=stamp,global_counter_count=count.value,global_valid=valid,
            requested_ids=sorted(expected),observed_gpu_pids=sorted(observed),counter_count=len(samples),samples=samples)

    def __exit__(self,*args):
        try:
            if self.query.value:self.pdh.PdhCloseQuery(self.query)
        finally:
            if self.nvml is not None:self.nvml.nvmlShutdown()
