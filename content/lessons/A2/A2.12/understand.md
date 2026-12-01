# Asyncio: fetching many sources at once

The morning pull asks five vendors for data, one after another, and waits for each reply before it asks
the next. The total is the sum of five waits, and one slow vendor delays everything behind it. A2.11 gave
you one cure for waiting: a thread per call. `asyncio` is the other: **one** thread that keeps many waits
in progress and switches between them only at points you mark.

## Coroutines and the event loop

```python
import asyncio

async def fetch(vendor):
    await asyncio.sleep(0.5)            # stands in for the network: a wait that lets other work run
    return f"{vendor} ok"
```

`async def` defines a **coroutine function**. Calling it runs nothing: like a generator function (A2.7),
it returns an object, a **coroutine**, that has yet to start. `await` runs a coroutine to completion and
hands you its result. `await` is only legal inside `async def`, so ordinary code needs a way in:

```python
reply = asyncio.run(fetch("prices"))    # start an event loop, run the coroutine, close the loop
```

The **event loop** is the scheduler. It runs one coroutine until that coroutine reaches an `await` that
has to wait, parks it there, and runs another that is ready.

## Awaiting in a row is still a queue

```python
async def pull():
    prices = await fetch("prices")      # 0.5 s
    rates = await fetch("fx")           # and then another 0.5 s
```

`async` makes nothing concurrent by itself. To overlap the waits, give the loop several coroutines at once:

```python
prices, rates, news = await asyncio.gather(fetch("prices"), fetch("fx"), fetch("news"))
```

`gather` wraps each coroutine in a **task**, runs the tasks concurrently, and returns their results as a
list **in the order you passed them**, whichever finished first. Three half-second waits take half a
second. `asyncio.TaskGroup` does the same job as a context manager (A2.8):

```python
async with asyncio.TaskGroup() as group:
    prices = group.create_task(fetch("prices"))
    rates = group.create_task(fetch("fx"))
print(prices.result(), rates.result())  # the block exits only when every task has finished
```

## One blocking call stalls everything

There is one thread, and the loop can change task only at an `await`. Anything that waits *without*
awaiting (`time.sleep`, a long calculation, an ordinary blocking library call) freezes every task until it
returns. Inside a coroutine, wait with `await asyncio.sleep(...)`. When you have to call a blocking
function, hand it to a thread (A2.11) and await that:

```python
positions = await asyncio.to_thread(load_positions, "OKA")    # the loop stays free meanwhile
```

Asyncio does nothing for CPU-bound work: one thread, one core, and the GIL besides.

## When a source fails

By default `gather` raises the first exception from any of its coroutines; the others carry on, but
their results never reach you. With `return_exceptions=True` an exception is *returned*, in that source's
place in the list:

```python
results = await asyncio.gather(*(fetch(v) for v in vendors), return_exceptions=True)
for vendor, result in zip(vendors, results):
    if isinstance(result, Exception):
        print(vendor, "failed:", result)
```

A `TaskGroup` takes the opposite view: when one task fails it cancels the rest and raises. Use it when
the results are only useful together.

## Timeouts and cancellation

```python
try:
    reply = await asyncio.wait_for(fetch("fundamentals"), timeout=2.0)
except TimeoutError:
    reply = None
```

When the time is up the inner coroutine is **cancelled**: `asyncio.CancelledError` is raised inside it at
the `await` where it was parked, so its `finally` blocks and `with` blocks still clean up.
`async with asyncio.timeout(2.0):` does the same for a whole block. If you catch `CancelledError` to
tidy up, re-raise it.

## Limits, retries and back-pressure

Vendors cap simultaneous connections. A **semaphore** admits a fixed number of tasks and makes the rest
wait their turn:

```python
limit = asyncio.Semaphore(5)

async def polite_fetch(ticker):
    async with limit:                   # at most five are inside at any moment
        return await fetch(ticker)
```

That is **back-pressure**: you may create a thousand tasks, yet only five requests are ever in flight.
Hold the semaphore for the request itself, not for time spent pausing before a retry.

A transient failure deserves another attempt, after a pause that grows, so that a struggling vendor is
not hammered:

```python
async def with_retry(ticker, attempts=3, pause=0.5):
    for attempt in range(attempts):
        try:
            return await polite_fetch(ticker)
        except ConnectionError:
            if attempt == attempts - 1:
                raise                   # out of attempts: let the caller see the failure
            await asyncio.sleep(pause)
            pause *= 2                  # back off: 0.5 s, then 1 s, then 2 s
```

Retry only what might succeed next time. A dropped connection might. An unknown ticker will not.

## Threads or asyncio?

| | Threads (A2.11) | asyncio |
|---|---|---|
| Changes task | whenever the interpreter decides | only at an `await` |
| Shared state | needs a lock | safe unless an `await` sits in the middle of the update |
| Works with | any blocking library | libraries written for `async` |
| Comfortable with | tens of waits | thousands |

Neither makes a single request any faster. Both only stop you waiting in single file. And a connection
limit agreed with a vendor is theirs to raise, not yours: concurrency that ignores it buys a morning
with no data at all.
