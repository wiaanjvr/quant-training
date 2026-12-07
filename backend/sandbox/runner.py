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

import ast
import base64
import builtins
import contextlib
import importlib.abc
import importlib.util
import inspect
import io
import json
import linecache
import os
import re
import reprlib
import shutil
import signal
import sys
import threading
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
    # Windows: multiprocessing starts its workers with CreateProcess directly, not through subprocess.Popen.
    "_winapi.CreateProcess",
    "os.startfile",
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


_DEVICES = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty"}
# Windows has no /dev: the null device is NUL (reported as \\.\NUL once resolved) and the console is CON.
_WINDOWS_DEVICES = {"nul", "con", "conin$", "conout$"}
_IS_WINDOWS = os.name == "nt"


def _is_device(path: str, real: str) -> bool:
    if path in _DEVICES or real in _DEVICES:
        return True
    if _IS_WINDOWS:
        # Split by hand: ntpath treats "\\.\NUL" as a bare drive and reports an empty basename.
        return any(p.replace("/", "\\").rsplit("\\", 1)[-1].lower() in _WINDOWS_DEVICES for p in (path, real))
    return False


def _inside_roots(path) -> bool:
    try:
        raw = os.fspath(path)
        real = os.path.realpath(raw)
    except TypeError:
        return True  # file descriptors and other non-path targets
    if isinstance(raw, bytes):
        raw, real = os.fsdecode(raw), os.fsdecode(real)
    if _is_device(raw, real):
        return True  # libraries (pytest, logging) legitimately open the null device
    real = os.path.normcase(real)  # Windows compares paths without regard to case or slash direction
    return any(real == root or real.startswith(root + os.sep) for root in _guard["roots"])


def _is_local_socketpair(event: str) -> bool:
    """Windows has no native socketpair: the standard library builds one from a loopback listener and a
    connection to it, and asyncio's event loop needs one. Allow exactly that, and nothing else, there."""
    if not _IS_WINDOWS or event not in ("socket.bind", "socket.connect"):
        return False
    frame = sys._getframe(2)  # the caller of the code that raised the audit event
    for _ in range(3):
        if frame is None:
            return False
        code = frame.f_code
        if code.co_name in ("socketpair", "_fallback_socketpair") and os.path.basename(code.co_filename) == "socket.py":
            return True
        frame = frame.f_back
    return False


def _audit(event: str, args: tuple) -> None:
    if not _guard["on"]:
        return
    if event in _NETWORK_EVENTS and not _is_local_socketpair(event):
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


_importing = [0]  # how many imports are in progress; only the Windows time limit looks at it


def _stop_clock_during_imports() -> None:
    """Count imports in progress, through both the import statement and importlib.import_module."""
    import importlib

    def counted(original):
        def wrapper(*args, **kwargs):
            _importing[0] += 1
            try:
                return original(*args, **kwargs)
            finally:
                _importing[0] -= 1

        return wrapper

    builtins.__import__ = counted(builtins.__import__)
    importlib.import_module = counted(importlib.import_module)


def _raise_in_thread(thread_id: int, exception) -> None:
    """Make ``exception`` (a class, or None to cancel one still pending) surface in another thread."""
    import ctypes

    ctypes.pythonapi.PyThreadState_SetAsyncExc(
        ctypes.c_ulong(thread_id), None if exception is None else ctypes.py_object(exception)
    )


@contextlib.contextmanager
def time_limit(seconds: float):
    if seconds <= 0:
        yield
        return
    if not hasattr(signal, "setitimer"):
        # Windows has no interval timers. A watcher thread raises the same exception in this thread instead.
        # Like the signal it replaces, it lands between bytecodes: a long C call (a big matrix product) is
        # only interrupted when it returns, and the parent's wall-clock kill covers that case.
        # The clock stands still while a module is being imported: loading PyTorch or XGBoost takes seconds
        # on Windows, and the player should not lose their run to a library's start-up.
        thread_id = threading.get_ident()
        lock = threading.Lock()
        done = threading.Event()

        def watch() -> None:
            left = seconds
            last = time.monotonic()
            while not done.wait(0.02):
                now = time.monotonic()
                if _importing[0] == 0:
                    left -= now - last
                last = now
                if left <= 0:
                    with lock:
                        if not done.is_set():
                            _raise_in_thread(thread_id, _Timeout)
                    return

        watcher = threading.Thread(target=watch, daemon=True)
        watcher.start()
        try:
            yield
        finally:
            with lock:
                done.set()
            _raise_in_thread(thread_id, None)  # a late-firing exception must not escape the block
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
        if isinstance(value, (types.FunctionType, types.BuiltinFunctionType, type)):
            if getattr(value, "__module__", None) != "__main__":
                continue  # imported, not something the player wrote
        if type(value).__name__ == "_Feature":
            continue  # `from __future__ import ...`
        entry = describe_value(name, value)
        if entry is not None:
            out.append(entry)
        if len(out) >= limit:
            break
    return out


def collect_figures(limit: int = 6) -> list[str]:
    """Render the open figures. They stay open, so that checks can inspect them (`plt.gcf()`)."""
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is None:
        return []
    figures = []
    current = plt.gcf().number if plt.get_fignums() else None
    for number in plt.get_fignums()[:limit]:
        try:
            buffer = io.BytesIO()
            plt.figure(number).savefig(buffer, format="png", dpi=120, bbox_inches="tight")
            figures.append(base64.b64encode(buffer.getvalue()).decode("ascii"))
        except Exception:
            continue
    if current is not None:
        plt.figure(current)
    return figures


# --------------------------------------------------------------------------- plotly

_shown_figures: list = []


class _PlotlyShowPatch(importlib.abc.MetaPathFinder):
    """Make ``fig.show()`` hand the figure to the workstation instead of trying to open a browser."""

    def find_spec(self, name, path, target=None):
        if name != "plotly.basedatatypes":
            return None
        sys.meta_path.remove(self)
        spec = importlib.util.find_spec(name)
        if spec is None or spec.loader is None:
            return spec
        original = spec.loader.exec_module

        def exec_module(module):
            original(module)
            module.BaseFigure.show = lambda figure, *args, **kwargs: _shown_figures.append(figure)

        spec.loader.exec_module = exec_module
        return spec


def _precise_loop_clock(module) -> None:
    import time as _time

    loop = module.BaseEventLoop
    loop.time = lambda self: _time.perf_counter()
    initialise = loop.__init__

    def init(self, *args, **kwargs):
        initialise(self, *args, **kwargs)
        self._clock_resolution = _time.get_clock_info("perf_counter").resolution

    loop.__init__ = init


class _AsyncioClockPatch(importlib.abc.MetaPathFinder):
    """Python 3.12 on Windows times asyncio with a clock that ticks every 15.6 ms, so ``asyncio.sleep(0.03)``
    can return up to 15 ms early by the performance counter. Python 3.13 fixed that by using the counter.
    Give the event loop the precise clock, so timings in the async lessons mean the same on every platform."""

    def find_spec(self, name, path, target=None):
        if name != "asyncio.base_events":
            return None
        sys.meta_path.remove(self)
        spec = importlib.util.find_spec(name)
        if spec is None or spec.loader is None:
            return spec
        original = spec.loader.exec_module

        def exec_module(module):
            original(module)
            _precise_loop_clock(module)

        spec.loader.exec_module = exec_module
        return spec


def collect_plotly(ns: dict, limit: int = 4, max_chars: int = 1_500_000) -> list[dict]:
    base = sys.modules.get("plotly.basedatatypes")
    if base is None:
        return []
    figures = list(_shown_figures)
    for value in list(ns.values()):
        if isinstance(value, base.BaseFigure) and not any(value is f for f in figures):
            figures.append(value)
    out = []
    for figure in figures[:limit]:
        try:
            text = figure.to_json()
        except Exception:
            continue
        if len(text) <= max_chars:
            out.append(json.loads(text))
    return out


# --------------------------------------------------------------------------- sql

_SQL_COMMENT = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)
_SQL_LEAD = re.compile(r"(?:\s|--[^\n]*|/\*.*?\*/)*", re.S)


def split_sql(source: str) -> list[tuple[int, str]]:
    """Split a script into statements, keeping the line each one starts on.

    Splits at every semicolon that SQLite itself says ends a complete statement, so several statements on
    one line, semicolons inside strings and comments, and trigger bodies are all handled as SQLite would.
    """
    import sqlite3

    statements: list[tuple[int, str]] = []
    buffer: list[str] = []
    line = 1
    start_line: int | None = None
    for char in source:
        if start_line is None and not char.isspace():
            start_line = line
        buffer.append(char)
        if char == "\n":
            line += 1
        if char == ";":
            text = "".join(buffer)
            if sqlite3.complete_statement(text):
                if _SQL_COMMENT.sub("", text).strip(" \t\r\n;"):
                    lead = _SQL_LEAD.match(text).group()  # report the line of the SQL, not of a comment above it
                    statements.append(((start_line or line) + lead.lstrip(" \t").count("\n"), text.strip()))
                buffer = []
                start_line = None
    rest = "".join(buffer)
    if _SQL_COMMENT.sub("", rest).strip(" \t\r\n;"):
        lead = _SQL_LEAD.match(rest).group()
        statements.append(((start_line or line) + lead.lstrip(" \t").count("\n"), rest.strip()))
    return statements


SQL_ROW_CAP = 250_000  # rows kept for the checks; the display shows far fewer


def run_sql(
    source: str, database: str | None, wall_s: float, row_cap: int = SQL_ROW_CAP, setup: str | None = None
) -> tuple[dict | None, dict]:
    """Execute a SQL script against the workspace database. Returns (error, state for the checks).

    The connection is in SQLite's own autocommit mode (``isolation_level=None``): every statement commits
    on its own unless the script opens a transaction with BEGIN, exactly as in the sqlite3 shell. Python's
    legacy implicit transactions would make ``INSERT ...; BEGIN;`` fail and let ROLLBACK undo statements
    the player believed were already committed, which would teach transactions wrongly.
    """
    import sqlite3

    database = database or "workspace.db"  # always a file, so that reference and committed queries work
    state: dict = {"db": None, "result": None, "statements": [], "reference": None, "path": database}
    if setup:
        # The challenge's own tables and rows, created before the player's script runs.
        try:
            with contextlib.closing(sqlite3.connect(database)) as prepare:
                prepare.executescript(setup)
                prepare.commit()
        except sqlite3.Error as exc:
            return (
                {
                    "type": "SetupError", "message": f"The challenge's own setup.sql failed before your SQL ran: {exc}. "
                    "This is a fault in the challenge, not in your code.", "line": None, "offset": None, "text": "",
                    "function": None, "traceback": "", "phase": "sql",
                },
                state,
            )
    os.makedirs(".reference", exist_ok=True)
    state["reference"] = os.path.join(".reference", os.path.basename(database))
    if os.path.exists(database):
        shutil.copyfile(database, state["reference"])
    else:
        sqlite3.connect(state["reference"]).close()
    connection = sqlite3.connect(database, isolation_level=None)
    state["db"] = connection
    connection.execute("PRAGMA foreign_keys = ON")

    def authorizer(action, *_):
        return sqlite3.SQLITE_DENY if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH) else sqlite3.SQLITE_OK

    connection.set_authorizer(authorizer)
    deadline = time.perf_counter() + wall_s
    connection.set_progress_handler(lambda: 1 if time.perf_counter() > deadline else 0, 20_000)

    statements = split_sql(source)
    state["statements"] = [text for _, text in statements]
    if not statements:
        return (
            {
                "type": "EmptyQuery", "message": "There is no SQL statement to run.", "line": None, "offset": None,
                "text": "", "function": None, "traceback": "", "phase": "sql",
            },
            state,
        )
    for line, text in statements:
        try:
            cursor = connection.execute(text)
        except sqlite3.Error as exc:
            message = str(exc)
            kind = type(exc).__name__
            if "interrupted" in message:
                kind, message = "TimeLimitExceeded", f"Your query was stopped after {wall_s:g} seconds."
            return (
                {
                    "type": kind, "message": message, "line": line, "offset": None,
                    "text": text.splitlines()[0][:200], "function": None, "traceback": "", "phase": "sql",
                },
                state,
            )
        if cursor.description is not None:
            try:
                rows = cursor.fetchmany(row_cap + 1)
            except sqlite3.Error as exc:
                message = str(exc)
                kind = "TimeLimitExceeded" if "interrupted" in message else type(exc).__name__
                if kind == "TimeLimitExceeded":
                    message = f"Your query was stopped after {wall_s:g} seconds."
                return (
                    {
                        "type": kind, "message": message, "line": line, "offset": None,
                        "text": text.splitlines()[0][:200], "function": None, "traceback": "", "phase": "sql",
                    },
                    state,
                )
            state["result"] = {
                "columns": [d[0] for d in cursor.description],
                "rows": [tuple(r) for r in rows[:row_cap]],
                "truncated": len(rows) > row_cap,
            }
    # Deliberately no commit here: a transaction the player opened and never closed stays open, so the
    # checks can see it (``s.db.in_transaction``) and can compare with the committed state.
    connection.set_progress_handler(None, 0)
    return None, state


def describe_result(result: dict | None) -> list[dict]:
    if result is None:
        return []
    rows = result["rows"]
    shown = [[None if v is None else (v if isinstance(v, (int, float, str)) else str(v)) for v in row] for row in rows[:200]]
    return [
        {
            "name": "result",
            "type": "ResultSet",
            "kind": "dataframe",
            "shape": [len(rows), len(result["columns"])],
            "repr": f"{len(rows)}{'+' if result['truncated'] else ''} rows x {len(result['columns'])} columns",
            "preview": {
                "columns": result["columns"],
                "index": [str(i + 1) for i in range(len(shown))],
                "rows": shown,
                "dtypes": ["" for _ in result["columns"]],
                "total_rows": len(rows),
            },
        }
    ]


# --------------------------------------------------------------------------- execution


def run_user_code(code: str, ns: dict, wall_s: float) -> dict | None:
    """Execute the player's code. Returns an error description, or None on success."""
    linecache.cache[USER_FILE] = (len(code), None, code.splitlines(True), USER_FILE)
    try:
        # dont_inherit: this harness's own `from __future__ import annotations` must not leak into the
        # player's code, which has to behave exactly as Python 3.12 does when run as a script.
        compiled = compile(code, USER_FILE, "exec", dont_inherit=True)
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


def run_checks(
    source: str,
    ns: dict,
    code: str,
    stdout: str,
    timeout: float,
    only: list[str] | None,
    sql: dict | None = None,
    error: dict | None = None,
) -> list[dict]:
    sys.path.insert(0, HERE)
    import qcheck  # noqa: PLC0415 - must be importable only after sys.path is prepared

    qcheck.REGISTRY.clear()
    linecache.cache[CHECKS_FILE] = (len(source), None, source.splitlines(True), CHECKS_FILE)
    exec(compile(source, CHECKS_FILE, "exec", dont_inherit=True), {"__name__": "checks"})
    submission = qcheck.Submission(ns=ns, source=code, stdout=stdout)
    submission.error = error
    if sql is not None:
        submission.db = sql["db"]
        submission.statements = sql["statements"]
        submission.reference_path = sql["reference"]
        submission.database_path = sql.get("path")
        if sql["result"] is not None:
            submission.result = qcheck.ResultSet(
                sql["result"]["columns"], sql["result"]["rows"], truncated=sql["result"]["truncated"]
            )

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
        elif not passed and item.feedback and kind in ("fail", "timeout"):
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


def collect_documents(workspace: str, since: float, limit: int = 3, max_chars: int = 200_000) -> list[dict]:
    """Markdown files the player's code wrote in the workspace during the run (a research report), newest first."""
    found = []
    for entry in os.scandir(workspace):
        if entry.is_file() and entry.name.lower().endswith(".md") and entry.stat().st_mtime >= since:
            found.append((entry.stat().st_mtime, entry.name, entry.path))
    documents = []
    for _, name, path in sorted(found, reverse=True)[:limit]:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read(max_chars + 1)
        documents.append({"name": name, "text": text[:max_chars], "truncated": len(text) > max_chars})
    return documents


_SPAWN_AS_FORK = (
    "import multiprocessing.context as _mpc\n"
    "_mpc._concrete_contexts.setdefault('fork', _mpc._concrete_contexts['spawn'])\n"
)


def _alias_fork_to_spawn() -> None:
    """Windows has no fork: make get_context("fork") return the spawn context, the nearest thing it has."""
    import multiprocessing.context as mpc

    mpc._concrete_contexts.setdefault("fork", mpc._concrete_contexts["spawn"])


def _enable_windows_processes(module: types.ModuleType, code: str, workspace: str) -> None:
    """Let the multiprocessing lessons run on Windows, which has no ``fork``.

    On macOS and Linux a forked worker is a copy of this process, so it already knows every function the
    player defined. Windows starts each worker as a fresh interpreter that rebuilds ``__main__`` by importing
    the script's file, and the player's code here is not a file. So this writes one: the player's imports,
    functions, classes and plain assignments, without the statements that *do* things (calls, loops, ``with``
    blocks), which would run again in every worker. Workers import that file and find the player's
    functions by name. (``get_context("fork")`` itself is answered by ``_alias_fork_to_spawn``.)
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return  # the run will report it
    defs = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    own = {node.name for node in tree.body if isinstance(node, defs)}

    def calls_own_code(node: ast.AST) -> bool:
        return any(
            isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name) and inner.func.id in own
            for inner in ast.walk(node)
        )

    kept: list[ast.stmt] = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, *defs)):
            kept.append(node)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None and not calls_own_code(node.value):
            kept.append(node)
    # `from __future__ import ...` has to come first in a file, so the fork alias goes after it.
    future = [n for n in kept if isinstance(n, ast.ImportFrom) and n.module == "__future__"]
    rest = [n for n in kept if n not in future]
    path = os.path.join(workspace, ".quantum_main.py")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(ast.unparse(ast.Module(body=future, type_ignores=[])) + "\n")
        handle.write(_SPAWN_AS_FORK)
        handle.write(ast.unparse(ast.Module(body=rest, type_ignores=[])) + "\n")
    module.__file__ = path


def apply_market_environment(environment: str | None) -> None:
    """Replace declared base-market files in the workspace for an ungraded run."""
    if environment is None:
        return
    import pandas as pd  # noqa: PLC0415

    root = os.path.join(".market_environment")
    prices = pd.read_parquet(os.path.join(root, f"{environment}_prices.parquet"))
    market = pd.read_csv(os.path.join(root, f"{environment}_market.csv"))
    if os.path.exists("prices.csv"):
        prices.loc[:, ["date", "ticker", "close", "volume"]].to_csv("prices.csv", index=False)
    if os.path.exists("prices.parquet"):
        parquet = prices.loc[:, ["date", "ticker", "close", "volume"]].copy()
        parquet["date"] = pd.to_datetime(parquet["date"]).dt.date
        parquet.to_parquet("prices.parquet", index=False)
    if os.path.exists("index.csv"):
        market.loc[:, ["date", "index"]].rename(columns={"index": "level"}).to_csv("index.csv", index=False)
    if os.path.exists("regimes.csv"):
        market.loc[:, ["date", "regime"]].to_csv("regimes.csv", index=False)


def main() -> int:
    job_path, result_path = sys.argv[1], sys.argv[2]
    with open(job_path, encoding="utf-8") as handle:
        job = json.load(handle)
    with contextlib.suppress(OSError):
        os.remove(job_path)  # the job carries hidden checks; do not leave it where player code can read it

    limits = job.get("limits", {})
    workspace = os.path.realpath(os.getcwd())
    _guard["roots"] = tuple(os.path.normcase(os.path.realpath(p)) for p in [workspace, *job.get("write_roots", [])])
    _guard["allow_processes"] = bool(job.get("allow_processes", False))
    sys.addaudithook(_audit)
    _apply_limits(limits)
    if not hasattr(signal, "setitimer"):
        _stop_clock_during_imports()

    if workspace not in sys.path:
        sys.path.append(workspace)  # so that the player can import modules they write
    builtins.input = _no_input

    real_out, real_err = sys.stdout, sys.stderr
    cap = int(limits.get("output_chars", 40000))
    out, err = Tee(real_out, cap), Tee(real_err, cap)
    code: str = job.get("code", "")
    language: str = job.get("language", "python")
    # The player's code runs as a real module registered as __main__, so that dataclasses, Pydantic,
    # pickle and pytest can find the names it defines exactly as they would in a script.
    module = types.ModuleType("__main__")
    module.__dict__["__builtins__"] = builtins
    sys.modules["__main__"] = module
    ns: dict = module.__dict__
    if _IS_WINDOWS:
        sys.meta_path.insert(0, _AsyncioClockPatch())
        _alias_fork_to_spawn()  # also when processes are not allowed, so the player meets the sandbox's refusal
        if _guard["allow_processes"] and language == "python":
            _enable_windows_processes(module, code, workspace)
    sys.meta_path.insert(0, _PlotlyShowPatch())
    sql_state: dict | None = None
    started = time.perf_counter()
    started_wall = time.time() - 1.0  # file times have coarse resolution on some filesystems

    apply_market_environment(job.get("market_environment"))
    sys.stdout, sys.stderr = out, err
    _guard["on"] = True
    try:
        if language == "sql":
            error, sql_state = run_sql(
                code, job.get("database"), float(limits.get("run_s", 6)), setup=job.get("setup_sql")
            )
            if error is None:
                result_set = sql_state["result"]
                count = len(sql_state["statements"])
                summary = f"{count} statement{'s' if count != 1 else ''} executed."
                if result_set is not None:
                    count_rows = len(result_set["rows"])
                    summary += f" The last query returned {count_rows:,} row{'s' if count_rows != 1 else ''}"
                    summary += f" (more exist; only the first {SQL_ROW_CAP:,} are kept)." if result_set["truncated"] else "."
                    if count_rows > 200:
                        summary += " The Result tab shows the first 200."
                if sql_state and sql_state["db"] is not None and sql_state["db"].in_transaction:
                    summary += " A transaction is still open: nothing since BEGIN has been committed."
                print(summary)
        else:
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
        "plotly": [],
        "documents": [],
        "checks": None,
        "checks_error": None,
        "duration_ms": run_ms,
    }
    if job.get("inspect", True):
        try:
            if language == "sql":
                result["variables"] = describe_result(sql_state["result"] if sql_state else None)
            else:
                result["variables"] = inspect_namespace(ns)
                result["figures"] = collect_figures()
                result["plotly"] = collect_plotly(ns)
            result["documents"] = collect_documents(workspace, started_wall)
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
                sql_state,
                error,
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
