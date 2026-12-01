# Concurrency: threads, processes and the GIL

Ingrid's scenario run is slow in two different ways. First it asks the custodian for each client's
positions and waits for every reply. Then it simulates each portfolio, which keeps one processor core
busy for hours while seven sit idle. The two have different cures, so start as A2.10 taught you to:
measure, and ask whether the program is **waiting** or **computing**.

| | I/O-bound | CPU-bound |
|---|---|---|
| The time goes on | waiting for a network, a disk, a database | executing Python code |
| The processor is | idle | flat out, on one core |
| The cure | threads | processes |

## Threads: overlapping the waits

A **thread** is a second line of execution inside the same program. A pool of them lets several calls
wait at once:

```python
import time
from concurrent.futures import ThreadPoolExecutor

def fetch(client_id):
    time.sleep(0.5)                  # stands in for the custodian's reply
    return f"positions for {client_id}"

with ThreadPoolExecutor(max_workers=8) as pool:
    results = list(pool.map(fetch, ["OKA", "MAR", "VAL"]))
```

Three half-second waits finish in about half a second. `pool.map` returns results **in the order of the
inputs**, whichever call finished first. The `with` block (A2.8) waits for every thread before it exits.
`max_workers` caps how many calls are in flight, which is also how you respect a vendor's connection limit.

If one call raises, `map` re-raises when you reach its result and the later results are lost to you. To
deal with each call separately, `submit` them. Each `submit` returns a **future**, and `future.result()`
either gives that call's value or re-raises that call's exception:

```python
futures = [pool.submit(fetch, client_id) for client_id in client_ids]
for client_id, future in zip(client_ids, futures):
    try:
        positions = future.result()
    except ConnectionError as error:
        print(client_id, "failed:", error)
```

## The GIL: why threads do not compute faster

CPython has a **global interpreter lock**. Only the thread holding it may execute Python bytecode, so two
threads never run Python code at the same instant, however many cores the machine has. A thread gives the
GIL up whenever it waits (on `time.sleep`, a socket, a file), which is why threads suit waiting so well.
A pure-Python calculation never waits. Four threads running one take turns on a single core and finish no
sooner than a plain loop.

## What the GIL does not protect

Threads share every object: as in A2.9, each holds a reference to the same thing. The GIL keeps the
interpreter's own internals consistent. It does nothing for *your* invariants:

```python
def add(self, amount):
    current = self.total              # read
    write_audit_line(amount)          # waits, so another thread runs and reads the same total
    self.total = current + amount     # write: the other thread's deposit is overwritten
```

That is a **race condition**: the answer depends on timing. Even `self.total += amount` is a read, an
addition and a write, and nothing promises that the three happen as one step. The cure is a lock held
across the whole read-modify-write:

```python
self.lock = threading.Lock()          # in __init__: one lock, shared by every thread

with self.lock:                       # one thread at a time; released even if the block raises
    self.total = self.total + amount
```

Keep a lock for as short a time as you can: a lock held around a slow call turns your threads back into a
queue. Better still, share nothing. Let each worker **return** its result and combine the results in the
one thread that collects them. A pure function (A2.5) cannot race.

## Processes: one interpreter per core

A **process** has its own interpreter, its own memory and its own GIL, so four processes really do
compute on four cores:

```python
import multiprocessing
from concurrent.futures import ProcessPoolExecutor

fork = multiprocessing.get_context("fork")      # the start method this workstation supports
with ProcessPoolExecutor(max_workers=4, mp_context=fork) as pool:
    results = list(pool.map(simulate, jobs))
```

The interface matches the thread pool's. The costs do not:

- **Nothing is shared.** Every argument is **pickled** (serialised), copied to the worker and rebuilt
  there, and results return the same way. A worker that changes its argument, or a global, changes its
  own copy. The return value is the only way back.
- **The function travels by name.** It must be defined with `def` at the top level of a module. A
  `lambda`, or a function defined inside another function, cannot be pickled.
- **Starting processes and pickling data take time.** For a single job, or for thousands of tiny ones,
  the overhead can exceed the saving. Give each worker a substantial piece of work, and send a large
  object once, not once per task.

## Choosing

| The work | Use | Because |
|---|---|---|
| waits on vendors, files, databases | `ThreadPoolExecutor` | the GIL is released while waiting; threads are cheap and share memory |
| pure-Python number crunching | `ProcessPoolExecutor` | each process has its own GIL and its own core |
| small, or already fast | a plain loop | every pool has a cost: measure before and after |

Three cautions a professional would add. More workers than cores (`os.cpu_count()`) buy nothing for
CPU-bound work, and whatever part of a job stays sequential limits the speed-up however many cores you
add. `fork` copies the program exactly as it stands, so start a process pool when no other threads are
running. And speed changes nothing about what is computed: a simulation that finishes in a quarter of
the time rests on exactly the assumptions it rested on before.
