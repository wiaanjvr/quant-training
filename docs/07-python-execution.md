# QUANTUM: Python Execution Architecture

**Read with:** [Technical architecture](04-technical-architecture.md)

The game does not simulate programming. Every Run and every Submit starts a real CPython 3.12 interpreter,
executes the player's code, and reports what actually happened. This document describes how that is made
safe, repeatable and useful for learning.

## 1. Requirements and how each is met

| Requirement | How it is met |
|---|---|
| Code actually executes | A fresh `python` process per run, from a dedicated virtual environment |
| Controlled dependencies | The sandbox environment (`backend/sandbox/.venv`) contains only what `backend/sandbox/requirements.txt` pins: NumPy, pandas, SciPy, matplotlib. The server's own environment is separate and invisible to player code. |
| Execution time limits | An in-process timer stops the player's top-level code (6 s) and each check (2 s) with a traceback that shows where it was; `RLIMIT_CPU` backs that up; the parent kills the process group at a hard wall-clock limit (12 s) |
| Memory limits | A watchdog thread in the server polls the resident memory of the process tree and kills it above the limit (768 MB); `RLIMIT_AS` is also applied where the platform enforces it |
| No unrestricted network access | The OS sandbox denies all network operations; an audit hook turns any attempt into a clear `PermissionError` |
| Separate execution workspaces | Every run gets a new empty directory, populated with only the datasets the challenge declares, and deleted afterwards |
| Inspect variables, dataframes, charts | The harness serialises the resulting namespace, previews DataFrames and Series, and captures every matplotlib figure |
| Meaningful assessment | Checks run in the same process against the player's live namespace, so they can call functions, time them and analyse the source |

## 2. Anatomy of a run

```mermaid
sequenceDiagram
  participant S as Server (SubprocessExecutor)
  participant O as OS sandbox (Seatbelt)
  participant R as runner.py
  participant U as Player code
  participant C as checks.py (qcheck)

  S->>S: create workspace/<uuid>, copy declared datasets, write .job.json
  S->>O: sandbox-exec -p profile python -I -B -u runner.py job result
  O->>R: start (no network, writes confined, no exec of other programs)
  R->>R: read and delete .job.json, apply rlimits, install audit hook
  R->>U: compile and exec with captured stdout and stderr, time limit
  U-->>R: namespace, or an exception trimmed to the player's frames
  R->>R: inspect variables, preview dataframes, render figures
  opt Submit
    R->>C: exec checks.py, run each check with its own time limit
    C-->>R: pass or fail, message, concept; hidden checks give feedback only
  end
  R->>S: .result.json
  S->>S: read result, delete workspace
  Note over S: watchdogs: wall clock and resident memory, kill the process group
```

`runner.py` is started with `-I` (isolated: no environment variables, no user site-packages), `-B` (no
bytecode writes) and `-u` (unbuffered, so partial output survives a kill).

## 3. Isolation layers

Defence is layered; each layer covers for the limits of the others.

| Layer | Where | What it stops |
|---|---|---|
| **OS sandbox** | `sandbox-exec` with a generated Seatbelt profile (macOS) | All network access; every file write outside the workspace and the chart cache; launching any program other than the sandbox interpreter. Enforced by the kernel, so it holds whatever the Python code does. |
| **Audit hook** | `sys.addaudithook` in `runner.py` | Sockets, subprocesses, `os.system`, `exec`, `fork`, writes and deletions outside the workspace. Its purpose is teaching: it raises a `PermissionError` that says what is not allowed and why, which the error tutor then explains. It also provides a baseline on platforms without an OS sandbox. |
| **Resource limits** | `resource.setrlimit` in `runner.py` | CPU seconds, open files, file size, core dumps; address space on Linux |
| **Watchdogs** | `executor.py` in the server | Wall-clock time and resident memory of the whole process tree; kills the process group |
| **Clean environment** | `executor.py` | The child receives a minimal environment: no inherited variables, `HOME` and `TMPDIR` inside the workspace, thread counts capped |
| **Output caps** | `runner.py` | Standard output and error are truncated at 40,000 characters, so a print loop cannot exhaust memory |

The job file carries the hidden checks. The harness reads and deletes it before any player code runs.

### What this is, and is not

This design is right for the game as it stands: one player, on their own machine, running their own code.
It prevents accidents (a runaway loop, a stray `rm`, an unintended download), keeps runs reproducible and
makes the forbidden operations teachable. It is **not** a boundary for hostile multi-tenant code: reads of
the local file system are not restricted, and the audit hook can be bypassed by determined code, which is
why the kernel-level sandbox sits underneath it. Hosting the game for other people requires the container
executor below.

## 4. The Executor seam

```python
class Executor(Protocol):
    def run(self, job: Job) -> ExecutionResult: ...
```

`Job` carries the code, an optional checks file, the datasets to mount and the limits. `ExecutionResult`
carries status (`ok`, `error`, `timeout`, `memory`, `crashed`), output, a structured error, variables,
figures and per-check results. Assessment, progression and the API depend only on this protocol.

| Executor | Status | Isolation |
|---|---|---|
| `SubprocessExecutor` | Shipped. Uses Seatbelt when `sandbox-exec` is available; on Windows a Job Object and the audit hook (section 10); otherwise rlimits and the audit hook | Process |
| `DockerExecutor` | Planned (Milestone 2, optional; required for hosting). The development machine has no Docker installed, which is why it did not ship first. | Container: read-only root, no network namespace, memory and PID cgroups, non-root user, per-run tmpfs workspace, pre-built image pinned to `requirements.txt` |
| Remote executor | Possible later for GPU-backed deep-learning modules | Separate host |

The harness (`runner.py`, `qcheck.py`) is identical under every executor; only the wrapper around it changes.

## 5. Errors as teaching material

The harness returns errors as data, not text:

- **Syntax errors**: type, message, line, column and the offending line.
- **Runtime errors**: type, message, the line and function in the player's file, and a traceback trimmed to
  the player's own frames (library internals and the harness are removed).
- **Time limit**: reported with the line that was executing when the code was stopped, and the variables as
  they stood at that moment, which is usually enough to see which loop never ended.
- **Memory limit and process exit**: reported with a plain statement of what happened.

`engine/error_tutor.py` then explains the error in three parts (what happened, the idea behind it, a
question to ask yourself) and the editor marks the line. Nothing in this path suggests a fix.

## 6. Inspection

After the player's code runs (including when it fails), the harness walks the namespace and reports:

| Kind | Reported |
|---|---|
| Scalars and collections | Type, length, a bounded `repr` |
| Functions | Signature and the first line of the docstring |
| NumPy arrays | Shape, dtype, a truncated rendering |
| pandas DataFrames and Series | Shape, dtypes and the first 25 rows as a table |
| matplotlib figures | Rendered to PNG with the house style, up to six per run |

The house chart style is a `matplotlibrc` written into the chart cache directory, so charts produced by
player code match the rest of the game without the player doing anything.

## 7. Performance

| Run | Typical time |
|---|---|
| Plain Python | about 30 ms |
| NumPy | about 50 ms |
| pandas and a matplotlib chart | about 330 ms |

The sandbox libraries are byte-compiled at setup (player code runs with `-B`), and the server imports the
scientific stack once at start-up to warm the operating system's cache of their shared libraries; without
that, the first SciPy import after a reboot can take several seconds.

## 8. Beyond single-file Python

| Capability | How it works |
|---|---|
| **Multi-file work** | Anything under a challenge's `files/` directory, and any declared dataset, is copied into the run workspace with its relative path. Player code can import a provided package, read custodian exports, and write output files that the checks then read back. The workspace is discarded after each run. |
| **A real `__main__`** | The player's code is executed as a module object registered in `sys.modules["__main__"]`, so dataclasses, Pydantic models, `pickle` and pytest resolve the player's names exactly as they would in a script. |
| **SQL** | For `language: sql` the harness copies the challenge's SQLite database, executes the player's script statement by statement, and keeps the rows of the last query as the result set (capped at 2,000 rows for display). A progress handler enforces the time limit inside the database engine, `ATTACH` is refused, and a second untouched copy is kept so that reference queries are never affected by what the player's statements changed. Errors are reported with the line the failing statement starts on. |
| **Charts** | matplotlib figures are rendered to PNG in the house style. Plotly figures are captured as JSON when the code calls `fig.show()` (patched so that it never tries to open a browser) or leaves a figure in a top-level variable, and are drawn interactively in the client. |
| **Processes** | `fork` is refused by default. A challenge that teaches multiprocessing sets `sandbox: {processes: true}`; the audit hook then permits `fork` while the OS sandbox still refuses to execute any program other than the sandbox interpreter. The memory watchdog covers the whole process tree. |
| **pytest** | Installed in the sandbox and runnable in-process with `pytest.main([...])`. For challenges where the player writes tests, the checks run the player's `test_*` functions against the correct implementation and against deliberately faulty ones. |
| **Market environments** | Python challenges using the standard daily prices, index or regimes expose six alternative histories in the workstation. An ungraded Run replaces those standard files with the selected history and preserves the baseline schemas, including Parquet date types; Submit always assesses the declared baseline data. SQL assessment stays on its declared database. |
| **Libraries** | NumPy, pandas, SciPy, matplotlib, seaborn, Plotly, Polars, PyArrow, Pydantic, pytest, cvxpy,
scikit-learn, statsmodels, XGBoost, LightGBM, CatBoost and PyTorch, pinned in
`backend/sandbox/requirements.txt`. XGBoost's native OpenMP runtime is installed by `setup.sh` on macOS with
Homebrew. |
| **Milestone 5 ML jobs** | The local API supports tracked, cancellable run jobs. Experiment runs and model
cards persist against the player save. The DockerExecutor is selectable for heavier ML workloads and uses the
same runner and assessment contract as the subprocess executor. |

## 9. Assessment inside the sandbox

Checks are ordinary Python in each challenge's `checks.py`, written against `qcheck` (see
[Content authoring](content-authoring.md)). They run after the player's code, in the same process, with:

- defensive copies of arguments, so a check cannot be confused by a function that mutates its inputs
  (and a dedicated check can detect that it does);
- a time limit per check, so one infinite loop fails one check rather than the whole submission;
- messages that name the call, the expected value and the actual value, with common causes spelt out
  (a function with no `return` gives `None`);
- hidden checks whose inputs never leave the sandbox process: on failure the player receives only the
  author's concept-level feedback and the kind of failure.

`backend/tests/test_content.py` runs every reference solution and every starter through exactly this path,
so the assessment the player meets is the one that was tested.

### Numbers, randomness and findings (Milestone 3)

Mathematics and finance lessons need assessment that is exact where the mathematics is exact and fair where
it is not:

- **Named tolerances.** `expect.close(..., kind=...)` applies the house policy in `qcheck.TOLERANCES`:
  `closed_form` (relative 1e-9), `numerical` (relative 1e-6, for root-finding, numerical derivatives and
  optimisers), `money` (0.005) and `rate` (5e-7, a hundredth of a basis point). A check never compares how a
  number is printed.
- **Sampled estimates.** `expect.estimate(value, truth, se, z=4)` accepts a Monte Carlo or bootstrap estimate
  within four standard errors of the true value. A correct simulation fails it about once in 16,000 runs,
  so assessment of random work is not flaky, and a biased method is still caught.
- **Reproducible randomness.** Functions that draw random numbers take a `numpy.random.Generator` (`rng`).
  `s.expect_reproducible` proves that one seed reproduces a result and another changes it, and
  `s.uses_global_random` detects draws from hidden global state.
- **Structured findings.** Research-style challenges end with a `FINDINGS` dictionary the player's code
  builds. `s.findings(...)` checks its shape (numbers, booleans, choices from a list, sentences of a minimum
  length). Further checks require reported figures to reproduce from the player's own computation and from an
  independent one. Free text is checked for presence only and is never claimed to be assessed.

## 10. Running on Windows

The game runs on Windows 10 and 11 with the same harness (`runner.py`, `qcheck.py`) and the same content. What
changes is the wrapper around the interpreter, and the isolation is weaker than on macOS.

| Layer | macOS | Windows |
|---|---|---|
| Kernel sandbox: no network, writes confined, no exec | Seatbelt profile | **None.** Windows has no unprivileged equivalent that a game can apply per process |
| Audit hook | Yes | Yes. Also refuses `CreateProcess` and `os.startfile`; allows only the loopback socket pair that `socket.socketpair()` and asyncio build on Windows |
| Resource limits | `setrlimit` | A Job Object (`app/engine/winjob.py`): the whole process tree dies when the run ends, a cap on live processes, a per-process CPU limit |
| Memory watchdog | Resident size | Committed (private) size, because Windows does not make a fresh allocation resident until it is touched |
| Hard kill | Process group | Job Object plus a `psutil` tree kill |
| Time limit with a line number | `SIGALRM` | A watcher thread raises the same exception in the main thread; it stops between bytecodes, so a long C call is only cut by the wall-clock kill |

Consequences for the threat model in section 3: on Windows a determined program could open a network
connection (a worker started by a multiprocessing lesson is a fresh interpreter without the audit hook), and
could read files outside the workspace (reads were never restricted). Writes outside the workspace are
still refused by the audit hook in the main process. This is acceptable for one player running their own
code; it is not for hosting the game, which needs the container executor.

**Start-up cost.** The scientific libraries load several times slower on Windows, more so under real-time
antivirus. Several allowances follow. Every time limit is multiplied by `config.TIME_SCALE` (3 on Windows;
`QUANTUM_TIME_SCALE` overrides it, and the limits quoted to the player scale with it), and `qcheck`'s
`s.seconds(...)` divides what it measures by the same factor so efficiency thresholds stay calibrated to the
reference machine. Jobs that start worker processes get a further factor of 3, because every Windows worker is a
fresh interpreter. The in-process run and
check timers do not tick while a module is being imported. The parent's wall-clock kill gets 20 further seconds.

**Process creation is the fixed cost of a run.** On a managed machine an endpoint agent inspects every new
process, which costs about 0.4 s each (even `cmd /c exit`). A virtual environment's `python.exe` on Windows is a
launcher that starts the real interpreter as a child, so a run paid that twice. The executor therefore starts the
real interpreter (the `home` in `pyvenv.cfg`) directly and sets `__PYVENV_LAUNCHER__` to the venv's python, which
gives it the same `sys.prefix` and `site-packages`. `warm()` checks that once (it must report the venv as its
prefix and import numpy) and falls back to the launcher if not. With one process the job object's cap is 1
rather than 2. A trivial Run went from about 1.8 s to 0.9 s. Keeping a spare interpreter ready to take the next job
would hide the remaining cost; it has not been built because it needs care with the CPU and memory limits, which
would otherwise count the spare's own start-up.

**Process-based lessons (A2.11).** Windows cannot `fork`. A worker is a fresh interpreter that rebuilds
`__main__` by importing the script's file, and the player's code is not a file. For jobs that allow processes,
the runner writes `.quantum_main.py` into the workspace: the player's imports, functions, classes and plain
assignments, without calls, loops or `with` blocks (those would run again in every worker). It sets that as
`__main__.__file__`, and `multiprocessing.get_context("fork")` returns the spawn context. A player who writes
`if __name__ == "__main__":` is also fine. Worker start-up is slower than a fork, so timings in those lessons
show a smaller gain on Windows; the lessons teach why.

**Event-loop clock.** Python 3.12 on Windows times asyncio with a clock that ticks every 15.6 ms, so
`asyncio.sleep(0.03)` can return up to 15 ms early by the performance counter (3.13 fixed this). The runner gives
the event loop the precise clock, so timings in the async lessons mean the same thing everywhere.

**Text encoding.** The child runs with `-X utf8`, so `open()` reads and writes UTF-8 as on macOS (Windows would
default to cp1252). Files the player writes use `\n` unless their code asks for otherwise: `open(..., "w")`
translates to `\r\n` on Windows, `newline=""` does not.

**Line endings in the repository.** `.gitattributes` stores text as LF and treats data as bytes, because the
frozen datasets have pinned SHA-256 hashes and some custodian exports are deliberately CRLF.
