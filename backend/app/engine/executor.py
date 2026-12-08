"""Python execution: real code, real interpreter, isolated process.

``Executor`` is the seam. ``SubprocessExecutor`` is what ships today: every run
gets a fresh workspace directory and a fresh interpreter from the sandbox
environment (a controlled library set), wrapped in

* an OS sandbox where available (macOS Seatbelt via ``sandbox-exec``): no
  network, writes confined to the workspace, no launching other programs;
* on Windows, a job object (``winjob.py``): the whole process tree dies with the run, with a cap on
  processes and on CPU seconds;
* a wall-clock watchdog and a resident-memory watchdog in this process;
* rlimits (POSIX) and an audit hook inside the child (see ``sandbox/runner.py``).

A ``DockerExecutor`` implementing the same protocol is the planned production
path (see docs/07-python-execution.md); nothing above this module would change.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Protocol

import psutil

from app import config

if config.IS_WINDOWS:
    from app.engine import winjob

_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_CREATE_NEW_PROCESS_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
_CREATE_SUSPENDED = 0x00000004  # not exported by subprocess; the job is attached before the child runs


@dataclass(frozen=True)
class Limits:
    wall_s: float = 12.0  # hard kill by the parent
    run_s: float = 6.0  # in-process stop of the player's top-level code (gives a useful traceback)
    cpu_s: int = 10
    check_s: float = 2.0  # per assessment check
    memory_mb: int = 768
    output_chars: int = 40_000
    file_mb: int = 32

    def scaled(self, factor: float) -> "Limits":
        """The same limits with every time allowance multiplied by ``factor`` (memory and sizes are unchanged)."""
        if factor == 1:
            return self
        return replace(
            self,
            wall_s=self.wall_s * factor,
            run_s=self.run_s * factor,
            cpu_s=round(self.cpu_s * factor),
            check_s=self.check_s * factor,
        )

    def to_job(self) -> dict:
        return {
            "run_s": self.run_s,
            "cpu_s": self.cpu_s,
            "check_s": self.check_s,
            "memory_mb": self.memory_mb,
            "output_chars": self.output_chars,
            "file_mb": self.file_mb,
        }


@dataclass
class Job:
    code: str
    checks: str | None = None  # source of a checks.py; None means "just run it"
    only: list[str] | None = None  # restrict to these check ids
    files: dict[str, Path] = field(default_factory=dict)  # workspace-relative name -> source file
    limits: Limits = field(default_factory=Limits)
    inspect: bool = True
    check_after_error: bool = False
    language: str = "python"  # python | sql
    database: str | None = None  # workspace-relative SQLite file the SQL runs against
    setup_sql: str | None = None  # SQL run against the database before the player's script
    allow_processes: bool = False  # multiprocessing lessons: permit fork inside the sandbox
    market_environment: str | None = None  # ungraded run with alternative market files
    cancel_event: Any | None = None  # external cancellation event used by long-job runs


@dataclass
class ExecutionResult:
    status: str  # ok | error | timeout | memory | crashed
    stdout: str = ""
    stderr: str = ""
    stdout_truncated: bool = False
    error: dict | None = None
    variables: list[dict] = field(default_factory=list)
    figures: list[str] = field(default_factory=list)
    plotly: list[dict] = field(default_factory=list)
    documents: list[dict] = field(default_factory=list)  # Markdown the player's code wrote (a research report)
    checks: list[dict] | None = None
    checks_error: str | None = None
    duration_ms: float = 0.0
    sandbox: str = "none"

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


class Executor(Protocol):
    def run(self, job: Job) -> ExecutionResult: ...


def _seatbelt_profile(workspace: Path, write_roots: list[Path], python: Path) -> str:
    def quoted(path: Path) -> str:
        return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '"'

    writable = " ".join(f"(subpath {quoted(p)})" for p in [workspace, *write_roots])
    return "\n".join(
        [
            "(version 1)",
            "(allow default)",
            "(deny network*)",
            "(deny file-write*)",
            f"(allow file-write* {writable}",
            '  (literal "/dev/null") (literal "/dev/stdout") (literal "/dev/stderr") (literal "/dev/tty")',
            '  (regex #"^/dev/fd/"))',
            "(deny process-exec*)",
            f"(allow process-exec* (literal {quoted(python)}))",
        ]
    )


# Windows loads the scientific libraries several times slower than a Mac, so the hard wall-clock kill, which
# also covers interpreter start-up and imports, gets extra room. In-process limits ignore time spent importing.
_STARTUP_ALLOWANCE_S = 20.0 if config.IS_WINDOWS else 0.0

# Windows has no fork: every worker of a multiprocessing lesson is a fresh interpreter that loads its imports,
# several times slower than a forked copy, and a check that starts a pool twice must still fit its time limit.
_SPAWN_SCALE = 3.0

# Windows job object process caps. When the run goes through the virtual environment's launcher (see
# `_direct_interpreter`) the launcher counts as a process, so the plain cap is not 1 then.
_WINDOWS_PROCESS_CAP = 1
_WINDOWS_PROCESS_CAP_VIA_LAUNCHER = 2
_WINDOWS_PROCESS_CAP_MULTI = 24


def _direct_interpreter(venv_python: Path) -> Path | None:
    """The real interpreter behind a Windows virtual environment's ``python.exe``, or None.

    On Windows a venv's ``python.exe`` is a small launcher that starts the real interpreter as a child process.
    Process creation is the expensive part of a run on a managed machine (an endpoint agent inspects every one:
    about 0.4 s each), so going through the launcher doubles the cost of every Run and Submit. Starting the real
    interpreter directly, with ``__PYVENV_LAUNCHER__`` set to the venv's python (the variable the launcher itself
    sets), gives it the same ``sys.prefix`` and ``site-packages``.
    """
    config_file = venv_python.parent.parent / "pyvenv.cfg"
    try:
        lines = config_file.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    home = next((v.strip() for k, _, v in (line.partition("=") for line in lines) if k.strip().lower() == "home"), "")
    real = Path(home) / venv_python.name if home else None
    return real if real is not None and real.is_file() else None


def _hit_cpu_limit(returncode: int | None) -> bool:
    """True when the OS ended the run for using up its CPU seconds (SIGXCPU, or the Windows job time limit)."""
    if config.IS_WINDOWS:
        return returncode in winjob.EXIT_CPU_LIMITS
    return returncode == -signal.SIGXCPU


def _memory_in_use(process: psutil.Process) -> int:
    """Bytes the process holds. On Windows a fresh allocation is not resident until it is touched, so the
    committed (private) size is what shows a runaway allocation; elsewhere resident memory does."""
    info = process.memory_info()
    if config.IS_WINDOWS:
        return max(info.rss, getattr(info, "private", 0))
    return info.rss


def _kill_tree(pid: int) -> None:
    """Kill a process and everything it started (Windows has no process groups to signal)."""
    try:
        root = psutil.Process(pid)
    except psutil.Error:
        return
    try:
        victims = root.children(recursive=True)
    except psutil.Error:
        victims = []
    for victim in [*victims, root]:
        try:
            victim.kill()
        except psutil.Error:
            pass


def _remove_tree(path: Path) -> None:
    """Delete a run workspace. On Windows a file a dying process still holds blocks deletion for a moment."""
    for attempt in range(10 if config.IS_WINDOWS else 1):
        shutil.rmtree(path, ignore_errors=True)
        if not path.exists():
            return
        time.sleep(0.05 * (attempt + 1))


class SubprocessExecutor:
    def __init__(
        self,
        python: Path = config.SANDBOX_PYTHON,
        runner: Path = config.SANDBOX_RUNNER,
        work_root: Path = config.WORKSPACE_ROOT,
        mpl_cache: Path = config.MPL_CACHE_DIR,
        seatbelt: bool | None = None,
    ):
        self.python = Path(python)
        self.python_real = Path(os.path.realpath(self.python))
        self.runner = Path(runner)
        self.work_root = Path(os.path.realpath(work_root))
        self.mpl_cache = Path(os.path.realpath(mpl_cache))
        self.work_root.mkdir(parents=True, exist_ok=True)
        self.mpl_cache.mkdir(parents=True, exist_ok=True)
        if not self.python.exists():
            raise RuntimeError(
                f"Sandbox interpreter not found at {self.python}. Run ./setup.sh to create the sandbox environment."
            )
        self._write_theme()
        self.seatbelt = self._probe_seatbelt() if seatbelt is None else seatbelt
        self.sandbox_label = (
            "seatbelt+rlimit+audit" if self.seatbelt else "job+audit" if config.IS_WINDOWS else "rlimit+audit"
        )
        self._warm_lock = threading.Lock()
        self._warmed = False
        # What actually gets started. Windows tries the real interpreter behind the venv launcher; `warm` checks
        # that it sees the same environment before any run relies on it.
        self._interpreter = self.python
        self._direct = _direct_interpreter(self.python) if config.IS_WINDOWS else None

    def _use_direct_interpreter(self) -> None:
        """Switch to the real interpreter if it really behaves like the venv's python (else keep the launcher)."""
        if self._direct is None:
            return
        probe = "import sys, numpy; print(sys.prefix)"
        try:
            done = subprocess.run(
                [str(self._direct), "-I", "-c", probe],
                env={**self._env(self.mpl_cache), "__PYVENV_LAUNCHER__": str(self.python)},
                capture_output=True,
                timeout=120,
                cwd=str(self.mpl_cache),
                creationflags=_CREATE_NO_WINDOW,
            )
            same = os.path.normcase(done.stdout.decode().strip()) == os.path.normcase(str(self.python.parent.parent))
        except (OSError, subprocess.SubprocessError):
            same = False
        if same:
            self._interpreter = self._direct
        self._direct = None

    @property
    def _process_cap(self) -> int:
        return _WINDOWS_PROCESS_CAP if self._interpreter != self.python else _WINDOWS_PROCESS_CAP_VIA_LAUNCHER

    # ---- one-off preparation -------------------------------------------------
    def _write_theme(self) -> None:
        """Charts made by player code should look like they belong in the game."""
        rc = self.mpl_cache / "matplotlibrc"
        rc.write_text(
            "\n".join(
                [
                    "figure.facecolor: 11151C",
                    "figure.edgecolor: 11151C",
                    "savefig.facecolor: 11151C",
                    "axes.facecolor: 11151C",
                    "axes.edgecolor: 3A4656",
                    "axes.labelcolor: A5ADB8",
                    "axes.titlecolor: E9E3D5",
                    "axes.titlesize: 12",
                    "axes.titleweight: 600",
                    "axes.titlelocation: left",
                    "axes.spines.top: False",
                    "axes.spines.right: False",
                    "axes.grid: True",
                    "axes.axisbelow: True",
                    "grid.color: 232D39",
                    "grid.linewidth: 0.6",
                    "text.color: E9E3D5",
                    "xtick.color: 6E7885",
                    "ytick.color: 6E7885",
                    "xtick.labelcolor: A5ADB8",
                    "ytick.labelcolor: A5ADB8",
                    "legend.frameon: False",
                    "legend.labelcolor: A5ADB8",
                    "lines.linewidth: 1.8",
                    "patch.edgecolor: 11151C",
                    "figure.figsize: 7.2, 4.0",
                    "font.size: 10",
                    "axes.prop_cycle: cycler('color', ['C9A45C', '4FA89A', '6C9BD2', 'D97B66', 'B58BD6', '8FA3B8', 'E6C680'])",
                    "",
                ]
            ),
            encoding="utf-8",
        )

    def _probe_seatbelt(self) -> bool:
        if sys.platform != "darwin" or shutil.which("sandbox-exec") is None:
            return False
        try:
            done = subprocess.run(
                ["sandbox-exec", "-p", "(version 1)(allow default)", "/usr/bin/true"],
                capture_output=True,
                timeout=5,
            )
            return done.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def warm(self) -> None:
        """Build matplotlib's font cache once, outside the sandbox (it shells out to list system fonts)."""
        with self._warm_lock:
            if self._warmed:
                return
            self._use_direct_interpreter()
            # Importing the scientific stack once also primes the OS cache of their shared
            # libraries; without this the first player import of scipy can take several seconds.
            try:
                subprocess.run(
                    [
                        str(self._interpreter),
                        "-I",
                        "-c",
                        "import numpy, pandas, scipy.optimize, scipy.stats, matplotlib.pyplot, cvxpy, "
                        "sklearn, statsmodels, xgboost, lightgbm, catboost, torch, pydantic_ai, strands",
                    ],
                    env=self._env(self.mpl_cache),
                    capture_output=True,
                    timeout=180,
                    cwd=str(self.mpl_cache),
                    creationflags=_CREATE_NO_WINDOW,
                )
            except (OSError, subprocess.SubprocessError):
                pass
            self._warmed = True

    def _env(self, workspace: Path) -> dict[str, str]:
        return {**self._platform_env(workspace), **self._common_env()}

    def _platform_env(self, workspace: Path) -> dict[str, str]:
        if not config.IS_WINDOWS:
            return {
                "PATH": "/usr/bin:/bin",
                "HOME": str(workspace),
                "TMPDIR": str(workspace),
                "LANG": "en_GB.UTF-8",
                "LC_ALL": "en_GB.UTF-8",
            }
        # Windows needs SYSTEMROOT or CPython cannot even seed its hash randomisation ("failed to get random
        # numbers to initialize Python"), and it reads TEMP/TMP/USERPROFILE where POSIX reads TMPDIR/HOME.
        root = os.environ.get("SystemRoot") or os.environ.get("SYSTEMROOT") or r"C:\Windows"
        # Started directly (not through the venv launcher), the interpreter learns which environment it belongs to
        # from this variable, exactly as the launcher would have told it.
        launcher = {"__PYVENV_LAUNCHER__": str(self.python)} if self._interpreter != self.python else {}
        return {
            **launcher,
            "SYSTEMROOT": root,
            "WINDIR": root,
            "PATH": os.pathsep.join([str(self.python.parent), rf"{root}\System32", root]),
            "HOME": str(workspace),
            "USERPROFILE": str(workspace),
            "TEMP": str(workspace),
            "TMP": str(workspace),
            "TMPDIR": str(workspace),
            "APPDATA": str(workspace),
            "LOCALAPPDATA": str(workspace),
        }

    def _common_env(self) -> dict[str, str]:
        return {
            "PYTHONIOENCODING": "utf-8",
            "QUANTUM_TIME_SCALE": f"{config.TIME_SCALE:g}",  # qcheck divides measured speeds by it
            "MPLBACKEND": "Agg",
            "MPLCONFIGDIR": str(self.mpl_cache),
            "OPENBLAS_NUM_THREADS": "2",
            "OMP_NUM_THREADS": "2",
            "MKL_NUM_THREADS": "2",
            "VECLIB_MAXIMUM_THREADS": "2",
            # Polars and Arrow use a thread per core by default; the CPU-time limit counts every thread.
            "POLARS_MAX_THREADS": "2",
            "RAYON_NUM_THREADS": "2",
            "ARROW_NUM_THREADS": "2",
        }

    # ---- running ---------------------------------------------------------------
    def run(self, job: Job) -> ExecutionResult:
        self.warm()
        scale = config.TIME_SCALE
        if config.IS_WINDOWS and job.allow_processes:
            scale *= _SPAWN_SCALE
        job = replace(job, limits=job.limits.scaled(scale))
        workspace = self.work_root / uuid.uuid4().hex
        workspace.mkdir(parents=True)
        try:
            return self._run_in(workspace, job)
        finally:
            _remove_tree(workspace)

    def _run_in(self, workspace: Path, job: Job) -> ExecutionResult:
        for name, source in job.files.items():
            target = workspace / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)

        job_path = workspace / ".job.json"
        result_path = workspace / ".result.json"
        job_path.write_text(
            json.dumps(
                {
                    "code": job.code,
                    "checks": job.checks,
                    "only": job.only,
                    "limits": job.limits.to_job(),
                    "inspect": job.inspect,
                    "check_after_error": job.check_after_error,
                    "language": job.language,
                    "database": job.database,
                    "setup_sql": job.setup_sql,
                    "allow_processes": job.allow_processes,
                    "market_environment": job.market_environment,
                    "write_roots": [str(self.mpl_cache)],
                }
            ),
            encoding="utf-8",
        )

        # -X utf8: player code reads and writes text as UTF-8 on every platform (Windows would use cp1252, and
        # -I makes the interpreter ignore PYTHONUTF8 and PYTHONIOENCODING).
        command = [str(self._interpreter), "-I", "-B", "-u", "-X", "utf8", str(self.runner), str(job_path), str(result_path)]
        sandbox = self.sandbox_label
        if self.seatbelt:
            profile = _seatbelt_profile(workspace, [self.mpl_cache], self.python_real)
            command = ["sandbox-exec", "-p", profile, *command]

        started = time.perf_counter()
        process, os_job = self._spawn(command, workspace, job)
        killed_for: list[str] = []
        stop = threading.Event()
        watchdog = threading.Thread(
            target=self._watch_memory, args=(process, job.limits.memory_mb, killed_for, stop, os_job), daemon=True
        )
        watchdog.start()
        try:
            wall_s = job.limits.wall_s + _STARTUP_ALLOWANCE_S
            deadline = time.monotonic() + wall_s
            while True:
                if job.cancel_event is not None and job.cancel_event.is_set():
                    killed_for.append("cancelled")
                    self._kill(process, os_job)
                    raw_out, raw_err = process.communicate()
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    killed_for.append("timeout")
                    self._kill(process, os_job)
                    raw_out, raw_err = process.communicate()
                    break
                try:
                    raw_out, raw_err = process.communicate(timeout=min(0.1, remaining))
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            stop.set()
            if os_job is not None:
                os_job.close()  # kill-on-close: nothing the run started outlives it
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        out_text = raw_out.decode("utf-8", "replace")[: job.limits.output_chars]
        err_text = raw_err.decode("utf-8", "replace")[: job.limits.output_chars]

        if result_path.exists() and not killed_for:
            try:
                data = json.loads(result_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                data = None
            if data is not None:
                return ExecutionResult(
                    status=data["status"],
                    stdout=data.get("stdout", ""),
                    stderr=data.get("stderr", ""),
                    stdout_truncated=data.get("stdout_truncated", False),
                    error=data.get("error"),
                    variables=data.get("variables", []),
                    figures=data.get("figures", []),
                    plotly=data.get("plotly", []),
                    documents=data.get("documents", []),
                    checks=data.get("checks"),
                    checks_error=data.get("checks_error"),
                    duration_ms=data.get("duration_ms", elapsed_ms),
                    sandbox=sandbox,
                )

        if "cancelled" in killed_for:
            status = "cancelled"
            error = {
                "type": "JobCancelled",
                "message": "This run was cancelled by the player.",
            }
        elif "memory" in killed_for:
            status = "memory"
            error = {
                "type": "MemoryLimitExceeded",
                "message": f"Your code was stopped because it used more than {job.limits.memory_mb} MB of memory.",
            }
        elif "timeout" in killed_for:
            status = "timeout"
            error = {
                "type": "TimeLimitExceeded",
                "message": f"Your code was stopped after {wall_s:g} seconds.",
            }
        elif _hit_cpu_limit(process.returncode):
            status = "timeout"
            error = {
                "type": "TimeLimitExceeded",
                "message": (
                    f"Your code was stopped after using {job.limits.cpu_s} seconds of processor time, counting the "
                    "checks that run it. Look for loops that repeat work a vectorised operation could do once."
                ),
            }
        else:
            status = "crashed"
            error = {
                "type": "ProcessExited",
                "message": (
                    "The Python process ended before it could report back "
                    f"(exit status {process.returncode}). This usually means the interpreter itself was "
                    "terminated, for example by os._exit() or by running out of a system resource."
                ),
            }
        error.update({"line": None, "offset": None, "text": "", "function": None, "traceback": "", "phase": "runtime"})
        return ExecutionResult(
            status=status, stdout=out_text, stderr=err_text, error=error, duration_ms=elapsed_ms, sandbox=sandbox
        )

    def _spawn(self, command: list[str], workspace: Path, job: Job) -> tuple[subprocess.Popen, Any]:
        """Start the sandbox process. Returns it with its Windows job object (None elsewhere)."""
        common: dict[str, Any] = {
            "cwd": str(workspace),
            "env": self._env(workspace),
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
        }
        if not config.IS_WINDOWS:
            return subprocess.Popen(command, start_new_session=True, **common), None

        # Start suspended, put the process in its job, then let it run: it is never outside the limits.
        # If the run goes through the virtual environment's launcher, which starts the real python.exe as a
        # child, the process cap leaves room for that. Multiprocessing lessons get a few more.
        os_job = None
        try:
            os_job = winjob.Job(
                max_processes=_WINDOWS_PROCESS_CAP_MULTI if job.allow_processes else self._process_cap,
                cpu_seconds=job.limits.cpu_s,
            )
        except OSError:
            os_job = None  # limits are a second line of defence; the watchdogs and the audit hook still apply
        flags = _CREATE_NO_WINDOW | _CREATE_NEW_PROCESS_GROUP | (_CREATE_SUSPENDED if os_job is not None else 0)
        process = subprocess.Popen(command, creationflags=flags, **common)
        if os_job is not None:
            try:
                os_job.assign(int(process._handle))  # noqa: SLF001 - the Win32 handle
            except OSError:
                os_job.close()
                os_job = None
            try:
                psutil.Process(process.pid).resume()
            except psutil.Error:
                process.kill()
                raise
        return process, os_job

    @staticmethod
    def _kill(process: subprocess.Popen, os_job: Any = None) -> None:
        if config.IS_WINDOWS:
            if os_job is not None:
                os_job.close()  # terminates every process in the job
            _kill_tree(process.pid)
            return
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            try:
                process.kill()
            except ProcessLookupError:
                pass

    def _watch_memory(
        self,
        process: subprocess.Popen,
        limit_mb: int,
        killed_for: list[str],
        stop: threading.Event,
        os_job: Any = None,
    ) -> None:
        limit = limit_mb * 1024 * 1024
        try:
            parent = psutil.Process(process.pid)
        except psutil.Error:
            return
        while not stop.wait(0.05):
            try:
                total = _memory_in_use(parent)
                for child in parent.children(recursive=True):
                    try:
                        total += _memory_in_use(child)
                    except psutil.Error:
                        continue
            except psutil.Error:
                return
            if total > limit:
                killed_for.append("memory")
                self._kill(process, os_job)
                return


_default: SubprocessExecutor | DockerExecutor | None = None
_default_lock = threading.Lock()


class DockerExecutor:
    """Container-based executor for M5-sized ML workloads when Docker is available."""

    def __init__(self, image: str = "quantum-m5-sandbox:latest", work_root: Path = config.WORKSPACE_ROOT):
        self.image = image
        self.work_root = Path(os.path.realpath(work_root))
        self.work_root.mkdir(parents=True, exist_ok=True)
        if shutil.which("docker") is None:
            raise RuntimeError("Docker is not installed.")
        probe = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            timeout=10,
        )
        if probe.returncode != 0:
            raise RuntimeError("The Docker daemon is unavailable.")
        self.seatbelt = False
        self.sandbox_label = "docker"

    def warm(self) -> None:
        return

    def run(self, job: Job) -> ExecutionResult:
        workspace = self.work_root / uuid.uuid4().hex
        workspace.mkdir(parents=True)
        container = f"quantum-m5-{uuid.uuid4().hex}"
        try:
            for name, source in job.files.items():
                target = workspace / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
            job_path = workspace / ".job.json"
            result_path = workspace / ".result.json"
            job_path.write_text(
                json.dumps({
                    "code": job.code,
                    "checks": job.checks,
                    "only": job.only,
                    "limits": job.limits.to_job(),
                    "inspect": job.inspect,
                    "check_after_error": job.check_after_error,
                    "language": job.language,
                    "database": job.database,
                    "setup_sql": job.setup_sql,
                    "allow_processes": job.allow_processes,
                    "market_environment": job.market_environment,
                    "write_roots": ["/workspace"],
                }),
                encoding="utf-8",
            )
            command = [
                "docker", "run", "--rm", "--name", container,
                "--network", "none",
                "--memory", f"{job.limits.memory_mb}m",
                "--cpus", "1",
                "--pids-limit", "128",
                "-v", f"{workspace}:/workspace",
                "-w", "/workspace",
                self.image,
                "python3.12", "-I", "-B", "-u",
                "/opt/quantum/runner.py",
                "/workspace/.job.json",
                "/workspace/.result.json",
            ]
            started = time.perf_counter()
            process = subprocess.Popen(
                command,
                cwd=str(workspace),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,
            )
            killed_for: list[str] = []
            deadline = time.monotonic() + job.limits.wall_s
            while True:
                if job.cancel_event is not None and job.cancel_event.is_set():
                    killed_for.append("cancelled")
                    subprocess.run(["docker", "stop", container], capture_output=True, timeout=10)
                    process.kill()
                    raw_out, raw_err = process.communicate()
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    killed_for.append("timeout")
                    subprocess.run(["docker", "stop", container], capture_output=True, timeout=10)
                    process.kill()
                    raw_out, raw_err = process.communicate()
                    break
                try:
                    raw_out, raw_err = process.communicate(timeout=min(0.1, remaining))
                    break
                except subprocess.TimeoutExpired:
                    continue
            elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
            if result_path.exists() and not killed_for:
                data = json.loads(result_path.read_text(encoding="utf-8"))
                return ExecutionResult(
                    status=data["status"],
                    stdout=data.get("stdout", ""),
                    stderr=data.get("stderr", ""),
                    stdout_truncated=data.get("stdout_truncated", False),
                    error=data.get("error"),
                    variables=data.get("variables", []),
                    figures=data.get("figures", []),
                    plotly=data.get("plotly", []),
                    documents=data.get("documents", []),
                    checks=data.get("checks"),
                    checks_error=data.get("checks_error"),
                    duration_ms=data.get("duration_ms", elapsed_ms),
                    sandbox="docker",
                )
            if "cancelled" in killed_for:
                status = "cancelled"
                message = "This run was cancelled by the player."
            else:
                status = "timeout"
                message = f"Your code was stopped after {job.limits.wall_s:g} seconds."
            return ExecutionResult(
                status=status,
                stdout=(raw_out or b"").decode("utf-8", "replace"),
                stderr=(raw_err or b"").decode("utf-8", "replace"),
                error={"type": "JobCancelled" if status == "cancelled" else "TimeLimitExceeded",
                       "message": message, "line": None, "offset": None, "text": "",
                       "function": None, "traceback": "", "phase": "runtime"},
                duration_ms=elapsed_ms,
                sandbox="docker",
            )
        finally:
            subprocess.run(["docker", "rm", "-f", container], capture_output=True, timeout=10)
            shutil.rmtree(workspace, ignore_errors=True)


def get_executor() -> SubprocessExecutor | DockerExecutor:
    global _default
    with _default_lock:
        if _default is None:
            mode = os.environ.get("QUANTUM_EXECUTOR", "subprocess").lower()
            if mode == "docker":
                _default = DockerExecutor()
            else:
                _default = SubprocessExecutor()
        return _default
