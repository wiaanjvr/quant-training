import threading
import time

from qcheck import CheckFailed, check, expect, short

CLIENTS = ["OKA", "MAR", "VAL", "HAR", "SOL", "DUB", "LAU", "RAM"]

OVERLAP = (
    "A thread pool lets the waits overlap: submit every call before you ask for the first result. "
    "A loop that fetches and collects one client before starting the next is still a queue, and so is "
    "a pool whose threads all hold the same lock while they fetch."
)
RACE = (
    "Between one thread's `sheet.read()` and its `sheet.write()` the other threads read the same stale "
    "total, and each then overwrites the others. Hold one `threading.Lock`, created once in `__init__`, "
    "around the read and the write together."
)


def positions_of(client_id):
    return [{"client": client_id, "ticker": "HLX", "quantity": 100 + len(client_id)}]


class Custodian:
    """A simulated custodian call that records how it was used."""

    def __init__(self, delay=0.02, down=(), delays=None):
        self.delay = delay
        self.delays = delays or {}
        self.down = set(down)
        self.calls = []
        self.active = 0
        self.peak = 0
        self._lock = threading.Lock()

    def __call__(self, client_id):
        with self._lock:
            self.calls.append(client_id)
            self.active += 1
            self.peak = max(self.peak, self.active)
        try:
            time.sleep(self.delays.get(client_id, self.delay))
            if client_id in self.down:
                raise ConnectionError(f"custodian dropped the call for {client_id}")
            return positions_of(client_id)
        finally:
            with self._lock:
                self.active -= 1

    def __deepcopy__(self, memo):
        return self

    def __repr__(self):
        return "fetch"


class Sheet:
    """Dev's control sheet: slow to read, slow to write, and able to fail."""

    def __init__(self, value=0.0, delay=0.001, failing_writes=0):
        self.value = value
        self.delay = delay
        self.failing_writes = failing_writes

    def read(self):
        time.sleep(self.delay)
        return self.value

    def write(self, value):
        time.sleep(self.delay)
        if self.failing_writes > 0:
            self.failing_writes -= 1
            raise OSError("the shared drive is unavailable")
        self.value = value

    def __deepcopy__(self, memo):
        return self

    def __repr__(self):
        return "sheet"


def load(s, client_ids, fetch, **kwargs):
    """Call the player's loader; return (loaded, failed, seconds)."""
    started = time.perf_counter()
    result = s.call("load_positions", client_ids, fetch, **kwargs)
    elapsed = time.perf_counter() - started
    expect.true(
        isinstance(result, tuple) and len(result) == 2,
        f"`load_positions(...)` should return a pair `(loaded, failed)`, but it returned {short(result)}.",
    )
    loaded, failed = result
    expect.is_type(loaded, dict, what="loaded")
    expect.is_type(failed, dict, what="failed")
    return loaded, failed, elapsed


def control_total(s, sheet):
    total = s.call("ControlTotal", sheet)
    expect.true(callable(getattr(total, "add", None)), "`ControlTotal(sheet)` should have a method `add(amount)`.")
    return total


def add_together(total, amounts, patience=1.0):
    """Call total.add(amount) for every amount, each from its own thread. Returns the errors raised."""
    errors = []

    def one(amount):
        try:
            total.add(amount)
        except Exception as error:  # noqa: BLE001 - reported to the player below
            errors.append(error)

    threads = [threading.Thread(target=one, args=(amount,), daemon=True) for amount in amounts]
    for thread in threads:
        thread.start()
    deadline = time.perf_counter() + patience
    for thread in threads:
        thread.join(max(0.0, deadline - time.perf_counter()))
    if any(thread.is_alive() for thread in threads):
        raise CheckFailed(
            "Some `add` calls never returned. A lock that is acquired and not released blocks every "
            "later caller for ever: take it with `with`, so that it is always given back."
        )
    return errors


def add_in_turn(total, amounts):
    """Call total.add for each amount, one after another, without ever hanging the check."""
    for amount in amounts:
        errors = add_together(total, [amount])
        if errors:
            error = errors[0]
            raise CheckFailed(f"`add({amount!r})` raised {type(error).__name__}: {error}", raised=type(error).__name__)


@check("Every client's positions are loaded, keyed by client id", concept="py.thread_pools")
def loads_everything(s):
    fetch = Custodian()
    loaded, failed, _ = load(s, CLIENTS, fetch)
    expect.equal(loaded, {client: positions_of(client) for client in CLIENTS}, what="loaded")
    expect.equal(failed, {}, what="failed")
    expect.equal(sorted(fetch.calls), sorted(CLIENTS), what="the clients fetch was called with")


@check(
    "The waits overlap: eight 0.05-second calls take far less than 0.40 seconds",
    category="efficiency",
    concept="py.thread_pools",
    feedback=OVERLAP,
)
def waits_overlap(s):
    fetch = Custodian(delay=0.05)
    _, _, elapsed = load(s, CLIENTS, fetch)
    expect.true(
        fetch.peak >= 2 and elapsed < 0.3,
        f"Eight calls of 0.05 seconds took {elapsed:.2f} seconds, with at most {fetch.peak} in flight at "
        "once. One at a time takes 0.40 seconds; all eight together take about 0.05.",
    )


@check(
    "Results keep the order of client_ids, whichever call finishes first",
    concept="py.thread_pools",
    feedback="Pair each result with the client it was requested for, not with the order in which the "
    "calls happen to finish. Futures kept in the order of `client_ids` do this for you.",
)
def keeps_order(s):
    delays = {client: 0.064 - 0.008 * index for index, client in enumerate(CLIENTS)}
    fetch = Custodian(delays=delays)
    loaded, _, _ = load(s, CLIENTS, fetch)
    expect.equal(list(loaded), CLIENTS, what="list(loaded)")
    for client, positions in loaded.items():
        expect.equal(positions, positions_of(client), what=f"loaded[{client!r}]")


@check(
    "Never more than max_workers calls are in flight",
    category="edge",
    concept="py.thread_pools",
    feedback="`max_workers` is the custodian's connection limit. Pass it to the pool; do not start a "
    "thread per client.",
)
def respects_max_workers(s):
    fetch = Custodian(delay=0.02)
    clients = CLIENTS + ["KDR"]
    loaded, _, _ = load(s, clients, fetch, max_workers=3)
    expect.equal(len(loaded), 9, what="len(loaded)")
    expect.true(
        2 <= fetch.peak <= 3,
        f"With `max_workers=3` and nine clients, the number of calls in flight at once peaked at {fetch.peak}. "
        "It should reach 3 and never pass it.",
    )


@check(
    "A dropped call is reported in failed, and the other clients still load",
    category="edge",
    concept="py.thread_pools",
    feedback="`future.result()` re-raises the error from that one call. Catch `ConnectionError` around "
    "each result separately, so that one client's failure is recorded and the loop carries on.",
)
def failure_is_reported(s):
    delays = {client: 0.04 - 0.004 * index for index, client in enumerate(CLIENTS)}
    fetch = Custodian(delays=delays, down={"VAL", "LAU"})
    loaded, failed, _ = load(s, CLIENTS, fetch)
    expect.equal(
        failed,
        {"VAL": "custodian dropped the call for VAL", "LAU": "custodian dropped the call for LAU"},
        what="failed",
    )
    expect.equal(list(failed), ["VAL", "LAU"], what="list(failed)")
    expect.equal(
        loaded,
        {client: positions_of(client) for client in CLIENTS if client not in ("VAL", "LAU")},
        what="loaded",
    )
    expect.equal(len(fetch.calls), 8, what="the number of calls to fetch")


@check("An empty list of clients loads nothing and fails nothing", category="edge", concept="py.thread_pools")
def nothing_to_load(s):
    loaded, failed, _ = load(s, [], Custodian())
    expect.equal(loaded, {}, what="loaded")
    expect.equal(failed, {}, what="failed")


@check("ControlTotal.add reads the sheet, adds, and writes the new total back", concept="py.gil")
def total_one_at_a_time(s):
    sheet = Sheet(value=1_000.0)
    total = control_total(s, sheet)
    add_in_turn(total, [250.0, 4_000.5])
    expect.true(
        abs(sheet.value - 5_250.5) < 0.005,
        f"The sheet held 1,000.00. After `add(250.0)` and `add(4000.5)` it should hold 5,250.50, but it "
        f"holds {sheet.value:,.2f}.",
    )


@check(
    "Twenty-four simultaneous add calls leave exactly the sum in the sheet",
    concept="py.gil",
    feedback=RACE,
)
def total_under_contention(s):
    sheet = Sheet(value=500_000.0)
    total = control_total(s, sheet)
    amounts = [10_000.0 * (index + 1) for index in range(24)]
    errors = add_together(total, amounts)
    expect.true(not errors, f"`add` raised {type(errors[0]).__name__}: {errors[0]}" if errors else "")
    expected = 500_000.0 + sum(amounts)
    expect.true(
        abs(sheet.value - expected) < 0.005,
        f"After 24 simultaneous `add` calls the sheet should hold {expected:,.2f}, but it holds "
        f"{sheet.value:,.2f}. Deposits were lost.",
    )


@check(
    "An error from the sheet reaches the caller and does not jam the next add",
    category="edge",
    concept="py.context_managers",
    feedback="`with lock:` gives the lock back on the way out even when the block raises. A bare "
    "`acquire()` with a `release()` further down is skipped by the exception, and the lock stays held. "
    "Do not catch the error either: Dev needs to know the write failed.",
)
def error_does_not_jam(s):
    sheet = Sheet(value=100.0, failing_writes=1)
    total = control_total(s, sheet)
    errors = add_together(total, [40.0])
    expect.true(
        len(errors) == 1 and isinstance(errors[0], OSError),
        "When `sheet.write` raises OSError, `add` should let that error reach its caller, but "
        + (f"it raised {type(errors[0]).__name__}." if errors else "it returned as if the write had worked."),
    )
    add_in_turn(total, [25.0])
    expect.true(
        abs(sheet.value - 125.0) < 0.005,
        f"The sheet held 100.00. After an `add(40.0)` whose write failed and an `add(25.0)` that worked it "
        f"should hold 125.00, but it holds {sheet.value:,.2f}.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.gil",
    feedback="A hidden case runs two control totals on two different sheets at the same time, with "
    "amounts that include withdrawals, and loads the book with a single worker while the custodian drops "
    "a call. Each total must come out exact, each `ControlTotal` must guard its own sheet, and a pool of "
    "one must still load every other client, in order.",
)
def two_totals_and_one_worker(s):
    first_sheet, second_sheet = Sheet(value=2_000_000.0), Sheet(value=-750.0)
    first, second = control_total(s, first_sheet), control_total(s, second_sheet)
    first_amounts = [125_000.0, -40_000.0, 3_500.0, -1_250.0] * 4
    second_amounts = [900.0, -150.0, 75.0] * 5

    class Both:
        def add(self, pair):
            target, amount = pair
            target.add(amount)

    pairs = [(first, amount) for amount in first_amounts] + [(second, amount) for amount in second_amounts]
    errors = add_together(Both(), pairs)
    expect.true(not errors, "add raised an error")
    expect.true(abs(first_sheet.value - (2_000_000.0 + sum(first_amounts))) < 0.005, "a total is wrong")
    expect.true(abs(second_sheet.value - (-750.0 + sum(second_amounts))) < 0.005, "a total is wrong")

    fetch = Custodian(delay=0.005, down={"SOL"})
    loaded, failed, _ = load(s, CLIENTS, fetch, max_workers=1)
    expect.equal(fetch.peak, 1, what="calls in flight")
    expect.equal(list(loaded), [client for client in CLIENTS if client != "SOL"], what="loaded")
    expect.equal(list(failed), ["SOL"], what="failed")
