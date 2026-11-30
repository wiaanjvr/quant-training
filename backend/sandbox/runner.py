"""The harness that runs inside the sandbox process.

    python -I -B -u runner.py <job.json> <result.json>

It executes the player's code for real, captures output, inspects the resulting
namespace (variables, dataframes, figures) and, when the job carries a checks
file, runs every registered check against the submission.

Isolation is layered. The parent applies an OS sandbox (no network, writes
confined to the workspace) and a wall-clock and memory watchdog. This file adds
resource limits and an audit hook that turns forbidden operations into clear,
teachable errors instead of silent kernel denials.
"""

from __future__ import annotations

import base64
import builtins
import contextlib
import inspect
import io
import json
import linecache
import os
import reprlib
import signal
import sys
import time
import traceback
import types

HERE = os.path.dirname(os.path.abspath(__file__))
USER_FILE = "solution.py"
CHECKS_FILE = "checks.py"

# --------------------------------------------------------------------------- guard

_guard = {"on": False, "roots": (), "allow_processes": False}

_NETWORK_EVENTS = {
    "socket.connect",
    "socket.bind",
    "socket.getaddrinfo",
    "socket.gethostbyname",
    "socket.gethostbyaddr",
    "socket.sendto",
    "socket.sendmsg",
    "urllib.Request",
    "http.client.connect",
    "ftplib.connect",
    "smtplib.connect",
}
_PROCESS_EVENTS = {
    "subprocess.Popen",
    "os.system",
    "os.exec",
    "os.posix_spawn",
    "os.spawn",
    "os.fork",
    "os.forkpty",
    "pty.spawn",
}
_PATH_EVENTS = {
    "os.remove": (0,),
    "os.rename": (0, 1),
    "os.rmdir": (0,),
    "os.mkdir": (0,),
    "os.chmod": (0,),
    "os.chown": (0,),
    "os.truncate": (0,),
    "os.symlink": (1,),
    "os.link": (1,),
    "shutil.rmtree": (0,),
    "shutil.move": (0, 1),
    "shutil.copyfile": (1,),
    "shutil.copytree": (1,),
}


def _inside_roots(path) -> bool:
    try:
        real = os.path.realpath(os.fspath(path))
    except TypeError:
        return True  # file descriptors and other non-path targets
    return any(real == root or real.startswith(root + os.sep) for root in _guard["roots"])


def _audit(event: str, args: tuple) -> None:
    if not _guard["on"]:
        return
    if event in _NETWORK_EVENTS:
        raise PermissionError(
            "Network access is switched off inside the workstation sandbox. "
            "Use the datasets provided in your workspace."
        )
    if event in _PROCESS_EVENTS and not _guard["allow_processes"]:
        raise PermissionError("Starting other programs is not permitted inside the workstation sandbox.")
    if event == "open":
        path, mode, flags = args
        if isinstance(path, int):
            return
        if mode is not None:
            writing = any(c in mode for c in "wax+")
        else:
            writing = bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC))
        if writing and not _inside_roots(path):
            raise PermissionError(f"Writing outside your workspace is not permitted: {path}")
    elif event in _PATH_EVENTS:
        for index in _PATH_EVENTS[event]:
            if index < len(args) and args[index] is not None and not _inside_roots(args[index]):
                raise PermissionError(f"Changing files outside your workspace is not permitted: {args[index]}")


def _apply_limits(limits: dict) -> None:
    try:
        import resource
    except ImportError:  # pragma: no cover - non-POSIX
        return

    def cap(kind: int, value: int) -> None:
        try:
            resource.setrlimit(kind, (value, value))
        except (ValueError, OSError):
            pass  # not every platform enforces every limit; the parent watchdog still applies

    cap(resource.RLIMIT_CPU, int(limits.get("cpu_s", 8)))
    cap(resource.RLIMIT_CORE, 0)
    cap(resource.RLIMIT_FSIZE, int(limits.get("file_mb", 32)) * 1024 * 1024)
    cap(resource.RLIMIT_NOFILE, 256)
    if sys.platform.startswith("linux"):
        cap(resource.RLIMIT_AS, int(limits.get("memory_mb", 768)) * 1024 * 1024)


# --------------------------------------------------------------------------- output


class Tee(io.TextIOBase):
    """Forward writes to the real stream (so partial output survives a kill) and keep a capped copy."""

    def __init__(self, real, cap: int):
        self._real = real
        self._parts: list[str] = []
        self._size = 0
        self._cap = cap
        self.truncated = False

    def writable(self) -> bool:
        return True

    def write(self, text) -> int:
        if not isinstance(text, str):
            raise TypeError(f"write() argument must be str, not {type(text).__name__}")
        room = self._cap - self._size
        if room > 0:
            piece = text[:room]
            self._parts.append(piece)
            self._size += len(piece)
            self._real.write(piece)
            if len(piece) < len(text):
                self.truncated = True
        elif text:
            self.truncated = True
        return len(text)

    def flush(self) -> None:
        with contextlib.suppress(Exception):
            self._real.flush()

    def getvalue(self) -> str:
        return "".join(self._parts)


class _Timeout(BaseException):
    """Raised by the interval timer. BaseException so that `except Exception` cannot swallow it."""


def _on_alarm(signum, frame):
    raise _Timeout()


@contextlib.contextmanager
def time_limit(seconds: float):
    if seconds <= 0 or not hasattr(signal, "setitimer"):
        yield
        return
    previous = signal.signal(signal.SIGALRM, _on_alarm)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


# --------------------------------------------------------------------------- errors


def _user_frames(tb) -> list[traceback.FrameSummary]:
    return [f for f in traceback.extract_tb(tb) if f.filename == USER_FILE]


def describe_exception(exc: BaseException) -> dict:
    """A structured error with a traceback trimmed to the player's own code."""
    if isinstance(exc, SyntaxError):
        lines = traceback.format_exception_only(type(exc), exc)
        return {
            "type": type(exc).__name__,
            "message": exc.msg or str(exc),
            "line": exc.lineno if exc.filename == USER_FILE else None,
            "offset": exc.offset,
            "text": (exc.text or "").rstrip("\n"),
            "function": None,
            "traceback": "".join(lines).rstrip(),
            "phase": "syntax",
        }
    frames = _user_frames(exc.__traceback__)
    parts = ["Traceback (most recent call last):\n"]
    parts.extend(traceback.format_list(frames))
    parts.extend(traceback.format_exception_only(type(exc), exc))
    last = frames[-1] if frames else None
    return {
        "type": type(exc).__name__,
        "message": str(exc),
        "line": last.lineno if last else None,
        "offset": None,
        "text": (last.line or "") if last else "",
        "function": None if last is None or last.name == "<module>" else last.name,
        "traceback": "".join(parts).rstrip(),
        "phase": "runtime",
    }


# --------------------------------------------------------------------------- inspection

_value_repr = reprlib.Repr()
_value_repr.maxstring = 240
_value_repr.maxother = 240
_value_repr.maxlist = 24
_value_repr.maxtuple = 24
_value_repr.maxdict = 16
_value_repr.maxset = 24
_value_repr.maxlevel = 4


def _frame_preview(frame, rows: int = 25) -> dict:
    head = frame.head(rows)
    data = json.loads(head.to_json(orient="split", date_format="iso", default_handler=str, double_precision=8))
    return {
        "columns": [str(c) for c in data.get("columns", [])],
        "index": [str(i) for i in data.get("index", [])],
        "rows": data.get("data", []),
        "dtypes": [str(t) for t in getattr(head, "dtypes", [])],
        "total_rows": int(frame.shape[0]),
    }


def describe_value(name: str, value) -> dict | None:
    if isinstance(value, types.ModuleType):
        return None
    entry: dict = {"name": name, "type": type(value).__name__, "kind": "value"}
    np = sys.modules.get("numpy")
    pd = sys.modules.get("pandas")
    try:
        if isinstance(value, (types.FunctionType, types.BuiltinFunctionType)):
            entry["kind"] = "function"
            try:
                entry["repr"] = f"{name}{inspect.signature(value)}"
            except (TypeError, ValueError):
                entry["repr"] = f"{name}(...)"
            doc = inspect.getdoc(value)
            if doc:
                entry["doc"] = doc.strip().splitlines()[0][:160]
        elif isinstance(value, type):
            entry["kind"] = "class"
            entry["repr"] = f"class {value.__name__}"
        elif pd is not None and isinstance(value, pd.DataFrame):
            entry["kind"] = "dataframe"
            entry["shape"] = list(value.shape)
            entry["repr"] = f"DataFrame {value.shape[0]} rows x {value.shape[1]} columns"
            entry["preview"] = _frame_preview(value)
        elif pd is not None and isinstance(value, pd.Series):
            entry["kind"] = "dataframe"
            entry["shape"] = list(value.shape)
            entry["repr"] = f"Series of {value.shape[0]} values ({value.dtype})"
            entry["preview"] = _frame_preview(value.to_frame(name=value.name if value.name is not None else "value"))
        elif np is not None and isinstance(value, np.ndarray):
            entry["kind"] = "ndarray"
            entry["shape"] = list(value.shape)
            entry["dtype"] = str(value.dtype)
            entry["repr"] = np.array2string(value, threshold=24, edgeitems=3, precision=6, max_line_width=100)
        else:
            entry["repr"] = _value_repr.repr(value)
            if hasattr(value, "__len__") and not isinstance(value, (str, bytes)):
                entry["length"] = len(value)
    except Exception as exc:  # a hostile or broken __repr__ must not sink the run
        entry["repr"] = f"<could not display: {type(exc).__name__}>"
    return entry


def inspect_namespace(ns: dict, limit: int = 80) -> list[dict]:
    out = []
    for name, value in list(ns.items()):
        if name.startswith("_"):
            continue
        entry = describe_value(name, value)
        if entry is not None:
            out.append(entry)
        if len(out) >= limit:
            break
    return out


def collect_figures(limit: int = 6) -> list[str]:
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is None:
        return []
    figures = []
    for number in plt.get_fignums()[:limit]:
        try:
            buffer = io.BytesIO()
            plt.figure(number).savefig(buffer, format="png", dpi=120, bbox_inches="tight")
            figures.append(base64.b64encode(buffer.getvalue()).decode("ascii"))
        except Exception:
            continue
    with contextlib.suppress(Exception):
        plt.close("all")
    return figures


# --------------------------------------------------------------------------- execution


def run_user_code(code: str, ns: dict, wall_s: float) -> dict | None:
    """Execute the player's code. Returns an error description, or None on success."""
    linecache.cache[USER_FILE] = (len(code), None, code.splitlines(True), USER_FILE)
    try:
        compiled = compile(code, USER_FILE, "exec")
    except SyntaxError as exc:
        return describe_exception(exc)
    try:
        with time_limit(wall_s):
            exec(compiled, ns)
    except SystemExit:
        return None
    except _Timeout:
        frames = _user_frames(sys.exc_info()[2])
        last = frames[-1] if frames else None
        where = f" It was at line {last.lineno} when it was stopped." if last else ""
        return {
            "type": "TimeLimitExceeded",
            "message": f"Your code was stopped after {wall_s:g} seconds.{where}",
            "line": last.lineno if last else None,
            "offset": None,
            "text": (last.line or "") if last else "",
            "function": None if last is None or last.name == "<module>" else last.name,
            "traceback": "",
            "phase": "runtime",
        }
    except BaseException as exc:  # noqa: BLE001 - player code may raise anything
        return describe_exception(exc)
    return None


HIDDEN_DEFAULT = (
    "A hidden case failed. Re-read the acceptance criteria and think about inputs "
    "that the visible checks do not cover."
)


def run_checks(source: str, ns: dict, code: str, stdout: str, timeout: float, only: list[str] | None) -> list[dict]:
    sys.path.insert(0, HERE)
    import qcheck  # noqa: PLC0415 - must be importable only after sys.path is prepared

    qcheck.REGISTRY.clear()
    linecache.cache[CHECKS_FILE] = (len(source), None, source.splitlines(True), CHECKS_FILE)
    exec(compile(source, CHECKS_FILE, "exec"), {"__name__": "checks"})
    submission = qcheck.Submission(ns=ns, source=code, stdout=stdout)

    results = []
    for item in list(qcheck.REGISTRY):
        if only is not None and item.id not in only:
            continue
        started = time.perf_counter()
        passed, message, raised, kind = True, "", None, "pass"
        try:
            with contextlib.redirect_stdout(io.StringIO()), time_limit(timeout):
                item.fn(submission)
        except qcheck.CheckFailed as exc:
            passed, message, raised, kind = False, str(exc), exc.raised, "fail"
        except AssertionError as exc:
            passed, message, kind = False, str(exc) or "A condition this check relies on did not hold.", "fail"
        except _Timeout:
            passed, kind = False, "timeout"
            message = (
                f"This check was stopped after {timeout:g} seconds. Look for a loop that never ends, "
                "or work that grows much faster than the size of the input."
            )
        except Exception as exc:  # noqa: BLE001
            passed, kind = False, "error"
            message = f"The check could not complete: {type(exc).__name__}: {exc}"
        if not passed and item.hidden:
            shown = item.feedback or HIDDEN_DEFAULT
            if kind == "timeout":
                shown += " (Your code ran out of time on a hidden input.)"
            elif raised:
                shown += f" (Your code raised {raised} on a hidden input.)"
            message = shown
        elif not passed and item.feedback and kind == "fail":
            message = f"{message}\n{item.feedback}"
        results.append(
            {
                "id": item.id,
                "title": item.title,
                "category": item.category,
                "hidden": item.hidden,
                "concept": item.concept,
                "points": item.points,
                "passed": passed,
                "kind": kind,
                "message": message,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            }
        )
    return results


def _no_input(prompt: str = ""):
    raise RuntimeError(
        "input() is not available in the workstation: there is nobody at the keyboard while your "
        "code runs. Put the value in a variable instead."
    )


def main() -> int:
    job_path, result_path = sys.argv[1], sys.argv[2]
    with open(job_path, encoding="utf-8") as handle:
        job = json.load(handle)
    with contextlib.suppress(OSError):
        os.remove(job_path)  # the job carries hidden checks; do not leave it where player code can read it

    limits = job.get("limits", {})
    workspace = os.path.realpath(os.getcwd())
    _guard["roots"] = tuple(os.path.realpath(p) for p in [workspace, *job.get("write_roots", [])])
    _guard["allow_processes"] = bool(job.get("allow_processes", False))
    sys.addaudithook(_audit)
    _apply_limits(limits)

    if workspace not in sys.path:
        sys.path.append(workspace)  # so that the player can import modules they write
    builtins.input = _no_input

    real_out, real_err = sys.stdout, sys.stderr
    cap = int(limits.get("output_chars", 40000))
    out, err = Tee(real_out, cap), Tee(real_err, cap)
    code: str = job.get("code", "")
    ns: dict = {"__name__": "__main__", "__builtins__": builtins}
    started = time.perf_counter()

    sys.stdout, sys.stderr = out, err
    _guard["on"] = True
    try:
        error = run_user_code(code, ns, float(limits.get("run_s", 6)))
    finally:
        _guard["on"] = False
        sys.stdout, sys.stderr = real_out, real_err
    run_ms = round((time.perf_counter() - started) * 1000, 2)

    result: dict = {
        "status": "error" if error else "ok",
        "stdout": out.getvalue(),
        "stderr": err.getvalue(),
        "stdout_truncated": out.truncated,
        "error": error,
        "variables": [],
        "figures": [],
        "checks": None,
        "checks_error": None,
        "duration_ms": run_ms,
    }
    if job.get("inspect", True):
        try:
            result["variables"] = inspect_namespace(ns)
            result["figures"] = collect_figures()
        except Exception as exc:  # noqa: BLE001
            result["inspect_error"] = f"{type(exc).__name__}: {exc}"

    checks_source = job.get("checks")
    if checks_source and (error is None or job.get("check_after_error", False)):
        _guard["on"] = True
        try:
            result["checks"] = run_checks(
                checks_source,
                ns,
                code,
                out.getvalue(),
                float(limits.get("check_s", 2)),
                job.get("only"),
            )
        except BaseException as exc:  # noqa: BLE001 - a broken checks file is an authoring bug
            result["checks_error"] = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))[-4000:]
        finally:
            _guard["on"] = False

    with open(result_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
