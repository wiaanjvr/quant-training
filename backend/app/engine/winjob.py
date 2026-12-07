"""Windows Job Objects: the kernel-level limits that stand in for rlimits on Windows.

Windows has no ``resource`` module and no ``sandbox-exec``. A job object is the closest native tool: every
process placed in it (and every process those start) is subject to limits the kernel enforces whatever the
Python code does.

* the whole tree dies when the job handle closes, so a crashed server never leaves a runaway simulation;
* a cap on the number of live processes (the sandbox interpreter's launcher counts for one);
* a cap on user-mode CPU seconds for each process, the counterpart of ``RLIMIT_CPU``;
* no "program has stopped working" dialog if player code crashes the interpreter.

Memory is *not* limited here: the job limit counts committed address space, which a legitimate import of
PyTorch exceeds long before it holds much real data. The resident-memory watchdog in ``executor.py`` does that.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

if sys.platform != "win32":  # pragma: no cover - imported only on Windows
    raise ImportError("winjob is Windows-only")

# The kernel ends a process that used up its CPU time with ERROR_NOT_ENOUGH_QUOTA, which Python reports
# either as the Win32 code or as its NTSTATUS twin STATUS_QUOTA_EXCEEDED.
EXIT_CPU_LIMITS = frozenset({1816, 0xC0000044})

_JOB_OBJECT_LIMIT_PROCESS_TIME = 0x00000002
_JOB_OBJECT_LIMIT_ACTIVE_PROCESS = 0x00000008
_JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION = 0x00000400
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
_JobObjectExtendedLimitInformation = 9


class _BasicLimits(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class _IoCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
    )]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _BasicLimits),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateJobObjectW.restype = wintypes.HANDLE
_kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
_kernel32.SetInformationJobObject.restype = wintypes.BOOL
_kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
_kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
_kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
_kernel32.CloseHandle.restype = wintypes.BOOL
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


class Job:
    """One job object per run. ``close()`` (or garbage collection) ends anything still inside it."""

    def __init__(self, *, max_processes: int, cpu_seconds: float | None) -> None:
        self._handle = _kernel32.CreateJobObjectW(None, None)
        if not self._handle:
            raise ctypes.WinError(ctypes.get_last_error())
        limits = _ExtendedLimits()
        flags = (
            _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            | _JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION
            | _JOB_OBJECT_LIMIT_ACTIVE_PROCESS
        )
        limits.BasicLimitInformation.ActiveProcessLimit = max_processes
        if cpu_seconds:
            # Per process, like RLIMIT_CPU: each worker of a multiprocessing lesson gets the whole allowance.
            flags |= _JOB_OBJECT_LIMIT_PROCESS_TIME
            limits.BasicLimitInformation.PerProcessUserTimeLimit = int(cpu_seconds * 10_000_000)  # 100 ns ticks
        limits.BasicLimitInformation.LimitFlags = flags
        ok = _kernel32.SetInformationJobObject(
            self._handle, _JobObjectExtendedLimitInformation, ctypes.byref(limits), ctypes.sizeof(limits)
        )
        if not ok:
            error = ctypes.WinError(ctypes.get_last_error())
            self.close()
            raise error

    def assign(self, process_handle: int) -> None:
        """Put a process (given its Win32 handle) in the job. Its future children join it automatically."""
        if not _kernel32.AssignProcessToJobObject(self._handle, wintypes.HANDLE(int(process_handle))):
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self) -> None:
        handle, self._handle = self._handle, None
        if handle:
            _kernel32.CloseHandle(handle)

    def __del__(self) -> None:  # pragma: no cover - belt and braces
        try:
            self.close()
        except Exception:
            pass
