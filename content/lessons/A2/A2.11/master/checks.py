import os
import threading
import time

import researchlib
from researchlib import Fundamentals, Valuation

from qcheck import CheckFailed, check, expect, short

UNIVERSE = [
    "HLX", "ORB", "VHG", "KDR", "TMS", "PYR", "SLT", "ALD",
    "HXR", "NGB", "KSC", "VRC", "MSG", "FEL", "QNT", "DRM",
]

THREADS_FOR_WAITING = (
    "A download spends its time waiting on the vendor, and a waiting thread gives up the GIL: put the "
    "downloads on a thread pool sized by `connections`. If they are on threads and still queue, look for "
    "a lock that is held while a download is in flight. A lock should cover the allowance sheet and "
    "nothing else."
)
PROCESSES_FOR_COMPUTING = (
    "`value_range` never waits, so threads take turns at it under one GIL and finish no sooner than a "
    "loop. Each process has its own interpreter: run the valuations on a `ProcessPoolExecutor` created "
    'with `mp_context=multiprocessing.get_context("fork")`, sized by `workers`.'
)
CHECK_THEN_ACT = (
    "Reading the allowance, deciding, and writing it back is one step that several threads must not "
    "interleave: two threads that both read 1 will both download. Either hold a `threading.Lock` around "
    "the read and the write, or settle the allowance in the main thread before any download starts, "
    "where no other thread can touch the sheet."
)
NOT_PICKLABLE = (
    "Only `value_range` and the `Fundamentals` records should cross to another process. `download` and "
    "`allowance` cannot be pickled, and they do not need a core: waiting belongs on threads."
)

_reference = {}


def fundamentals_of(ticker, paths):
    index = UNIVERSE.index(ticker)
    return Fundamentals(
        ticker=ticker,
        eps=2.0 + 0.35 * index,
        growth=0.03 + 0.005 * (index % 5),
        growth_vol=0.06,
        discount_rate=0.09,
        exit_pe=12.0 + index % 4,
        paths=paths,
    )


def reference(ticker, paths):
    """The correct valuation, computed once in the check's own process."""
    if (ticker, paths) not in _reference:
        _reference[(ticker, paths)] = researchlib.value_range(fundamentals_of(ticker, paths))
    return _reference[(ticker, paths)]


class Vendor:
    """Castlegate's download service, simulated, recording how it was used."""

    def __init__(self, delay=0.02, down=(), delays=None, paths=6_000):
        self.delay = delay
        self.delays = delays or {}
        self.down = set(down)
        self.paths = paths
        self.calls = []
        self.active = 0
        self.peak = 0
        self.first_start = None
        self.last_end = None
        self._lock = threading.Lock()

    def __call__(self, ticker):
        with self._lock:
            if self.first_start is None:
                self.first_start = time.perf_counter()
            self.calls.append(ticker)
            self.active += 1
            self.peak = max(self.peak, self.active)
        try:
            time.sleep(self.delays.get(ticker, self.delay))
            if ticker in self.down:
                raise ConnectionError(self.message(ticker))
            return fundamentals_of(ticker, self.paths)
        finally:
            with self._lock:
                self.active -= 1
                self.last_end = time.perf_counter()

    @staticmethod
    def message(ticker):
        return f"Castlegate dropped the request for {ticker}"

    @property
    def span(self):
        return 0.0 if self.first_start is None else self.last_end - self.first_start


class Allowance:
    """The download allowance in Dev's sheet on the shared drive: slow to read, slow to write."""

    def __init__(self, remaining, delay=0.002):
        self.remaining = remaining
        self.lowest = remaining
        self.delay = delay

    def read(self):
        time.sleep(self.delay)
        return self.remaining

    def write(self, value):
        time.sleep(self.delay)
        self.remaining = value
        self.lowest = min(self.lowest, value)


def refresh(s, tickers, vendor, allowance, **kwargs):
    """Call the player's refresh; return (valuations, failed) after checking the report's shape."""
    what = "refresh(tickers, download, allowance" + "".join(f", {k}={v}" for k, v in kwargs.items()) + ")"
    function = s.fn("refresh")
    try:
        report = function(list(tickers), vendor, allowance, **kwargs)
    except CheckFailed:
        raise
    except Exception as error:  # noqa: BLE001 - turned into a readable failure
        message = f"`{what}` raised {type(error).__name__}: {error}"
        if "pickle" in str(error).lower() or "local object" in str(error):
            message += "\n" + NOT_PICKLABLE
        raise CheckFailed(message, raised=type(error).__name__) from None
    expect.true(
        isinstance(report, dict) and set(report) == {"valuations", "failed"},
        f'`{what}` should return a dict with exactly the keys "valuations" and "failed", but it returned '
        f"{short(report)}.",
    )
    expect.is_type(report["valuations"], dict, what='report["valuations"]')
    expect.is_type(report["failed"], dict, what='report["failed"]')
    return report["valuations"], report["failed"]


def expect_valued(valuations, tickers, paths):
    """`valuations` holds exactly `tickers`, in that order, each with the correct range."""
    expect.equal(list(valuations), list(tickers), what='list(report["valuations"])')
    for ticker in tickers:
        got, want = valuations[ticker], reference(ticker, paths)
        expect.true(
            isinstance(got, Valuation) and got.ticker == ticker,
            f'`report["valuations"][{ticker!r}]` should be the Valuation that `value_range` returns for '
            f"{ticker}, but it is {short(got)}.",
        )
        expect.true(
            abs(got.low - want.low) < 1e-9 and abs(got.mid - want.mid) < 1e-9 and abs(got.high - want.high) < 1e-9,
            f"The valuation of {ticker} should be {want.low:.4f} / {want.mid:.4f} / {want.high:.4f} "
            f"(low / mid / high), but it is {got.low:.4f} / {got.mid:.4f} / {got.high:.4f}.",
        )


def worker_pids(valuations):
    return {valuation.pid for valuation in valuations.values()}


@check("A clean run values every company on the watchlist", concept="py.thread_pools")
def clean_run(s):
    tickers = UNIVERSE[:6]
    vendor = Vendor(delay=0.01)
    valuations, failed = refresh(s, tickers, vendor, Allowance(40))
    expect_valued(valuations, tickers, vendor.paths)
    expect.equal(failed, {}, what='report["failed"]')


@check(
    "Both parts of the report follow the watchlist, whichever download finishes first",
    concept="py.thread_pools",
    feedback="Keep each result paired with the ticker it was requested for. Futures held in watchlist "
    "order, and `pool.map`, both return results in the order of the inputs, not the order of completion.",
)
def follows_the_watchlist(s):
    tickers = ["SLT", "ALD", "HXR", "NGB", "KSC", "VRC", "MSG"]
    delays = {ticker: 0.05 - 0.006 * index for index, ticker in enumerate(tickers)}
    vendor = Vendor(delays=delays, down={"HXR", "VRC"})
    valuations, failed = refresh(s, tickers, vendor, Allowance(40))
    expect_valued(valuations, ["SLT", "ALD", "NGB", "KSC", "MSG"], vendor.paths)
    expect.equal(list(failed), ["HXR", "VRC"], what='list(report["failed"])')


@check(
    "The downloads overlap: eight waits of 0.06 seconds take far less than 0.48",
    category="efficiency",
    concept="py.thread_pools",
    feedback=THREADS_FOR_WAITING,
)
def downloads_overlap(s):
    vendor = Vendor(delay=0.06)
    refresh(s, UNIVERSE[:8], vendor, Allowance(40), connections=8)
    expect.equal(len(vendor.calls), 8, what="the number of downloads")
    expect.true(
        vendor.peak >= 2 and vendor.span < 0.36,
        f"From the first download starting to the last finishing took {vendor.span:.2f} seconds, with at "
        f"most {vendor.peak} in flight at once. One at a time takes 0.48 seconds; together, about 0.06.",
    )


@check(
    "Never more than `connections` downloads are in flight",
    category="edge",
    concept="py.thread_pools",
    feedback="`connections` is Castlegate's limit on simultaneous downloads. Make it the size of the "
    "thread pool.",
)
def connection_cap(s):
    vendor = Vendor(delay=0.02)
    refresh(s, UNIVERSE[:6], vendor, Allowance(40), connections=2)
    expect.true(
        vendor.peak == 2,
        f"With `connections=2` and six tickers, the number of downloads in flight peaked at {vendor.peak}. "
        "It should reach 2 and never pass it.",
    )


@check(
    "The valuations run in worker processes: more than one, never more than `workers`",
    concept="py.multiprocessing",
    feedback=PROCESSES_FOR_COMPUTING,
)
def valuations_use_processes(s):
    vendor = Vendor(delay=0.01, paths=12_000)
    valuations, _ = refresh(s, UNIVERSE[:8], vendor, Allowance(40), workers=4)
    expect_valued(valuations, UNIVERSE[:8], vendor.paths)
    pids = worker_pids(valuations)
    expect.true(
        os.getpid() not in pids,
        "Valuations were computed in the calling process. Every Valuation records the process that "
        "computed it, and with eight companies to value none of them should be this one.",
    )
    expect.true(
        2 <= len(pids) <= 4,
        f"With eight companies and `workers=4`, the valuations ran in {len(pids)} worker "
        f"process{'es' if len(pids) != 1 else ''}. It should be between 2 and 4.",
    )
    valuations, _ = refresh(s, UNIVERSE[8:14], Vendor(delay=0.01, paths=12_000), Allowance(40), workers=2)
    pids = worker_pids(valuations) - {os.getpid()}
    expect.true(
        len(pids) == 2,
        f"With six companies and `workers=2`, the valuations ran in {len(pids)} worker "
        f"process{'es' if len(pids) != 1 else ''}. It should be 2.",
    )


@check(
    "A dropped download is reported with the vendor's message, and the rest are still valued",
    category="edge",
    concept="py.thread_pools",
    feedback="`future.result()` re-raises the error from that one download. Catch `ConnectionError` "
    "around each result, record its text under the ticker, and carry on with the others.",
)
def dropped_download_reported(s):
    tickers = UNIVERSE[:6]
    vendor = Vendor(delay=0.01, down={"ORB", "PYR"})
    valuations, failed = refresh(s, tickers, vendor, Allowance(40))
    expect.equal(failed, {"ORB": Vendor.message("ORB"), "PYR": Vendor.message("PYR")}, what='report["failed"]')
    expect_valued(valuations, ["HLX", "VHG", "KDR", "TMS"], vendor.paths)


@check(
    "The allowance sheet goes down by exactly one for every download",
    concept="py.gil",
    feedback=CHECK_THEN_ACT,
)
def allowance_counts_every_download(s):
    tickers = UNIVERSE[:8]
    vendor = Vendor(delay=0.01, down={"KDR"})
    allowance = Allowance(30)
    refresh(s, tickers, vendor, allowance, connections=8)
    expect.equal(sorted(vendor.calls), sorted(tickers), what="the tickers downloaded")
    expect.true(
        allowance.remaining == 22,
        f"Eight downloads, one of which failed, with 30 left on the allowance should leave 22 in the "
        f"sheet. It shows {allowance.remaining}. Every call to `download` uses a unit, whether or not it "
        "succeeds.",
    )


@check(
    "When the allowance runs out, the downloads stop",
    category="edge",
    concept="py.gil",
    feedback=CHECK_THEN_ACT,
)
def allowance_runs_out(s):
    tickers = UNIVERSE[:8]
    vendor = Vendor(delay=0.01)
    allowance = Allowance(3)
    valuations, failed = refresh(s, tickers, vendor, allowance, connections=4)
    expect.true(
        len(vendor.calls) == 3,
        f"With 3 downloads left on the allowance and eight tickers, `download` was called "
        f"{len(vendor.calls)} times. It should be called exactly 3 times.",
    )
    expect.true(
        allowance.remaining == 0 and allowance.lowest >= 0,
        f"The sheet should finish at 0 and never go below it. It shows {allowance.remaining}, and its "
        f"lowest value during the run was {allowance.lowest}.",
    )
    expect_valued(valuations, [ticker for ticker in tickers if ticker in vendor.calls], vendor.paths)
    expect.equal(
        failed,
        {ticker: "no allowance" for ticker in tickers if ticker not in vendor.calls},
        what='report["failed"]',
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.multiprocessing",
    feedback="A hidden case leaves the valuation stage with little or nothing to do: an empty watchlist, "
    "an allowance of zero, a morning on which every download fails, and one on which a single company "
    "gets through. A pool cannot be created with no workers, and none of these mornings is an error: "
    "each has a correct, mostly empty, report, and the allowance sheet must still be right.",
)
def quiet_mornings(s):
    vendor, allowance = Vendor(delay=0.005), Allowance(5)
    valuations, failed = refresh(s, [], vendor, allowance)
    expect.true(valuations == {} and failed == {} and not vendor.calls and allowance.remaining == 5, "empty watchlist")

    vendor, allowance = Vendor(delay=0.005), Allowance(0)
    valuations, failed = refresh(s, UNIVERSE[:3], vendor, allowance)
    expect.true(valuations == {} and not vendor.calls and allowance.remaining == 0, "no allowance")
    expect.equal(failed, {ticker: "no allowance" for ticker in UNIVERSE[:3]}, what="failed")
    expect.equal(list(failed), UNIVERSE[:3], what="order")

    tickers = UNIVERSE[4:8]
    vendor, allowance = Vendor(delay=0.005, down=tickers), Allowance(9)
    valuations, failed = refresh(s, tickers, vendor, allowance)
    expect.true(valuations == {} and allowance.remaining == 5, "every download failed")
    expect.equal(failed, {ticker: Vendor.message(ticker) for ticker in tickers}, what="failed")

    vendor, allowance = Vendor(delay=0.005, down={"HXR", "KSC"}), Allowance(9)
    valuations, failed = refresh(s, ["HXR", "NGB", "KSC"], vendor, allowance, workers=3)
    expect_valued(valuations, ["NGB"], vendor.paths)
    expect.equal(list(failed), ["HXR", "KSC"], what="failed")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.gil",
    feedback="A hidden case is a busy Monday: sixteen tickers, eight connections, an allowance that "
    "covers only some of them, several dropped downloads and uneven vendor delays. Every ticker must "
    "appear exactly once, in `valuations` or in `failed`, in watchlist order; `download` must be called "
    "exactly as often as the allowance permits and never twice for one ticker; the sheet must finish at "
    "zero without ever going negative; and the valuations must come from worker processes.",
)
def busy_monday(s):
    tickers = list(UNIVERSE)
    delays = {ticker: 0.01 + 0.004 * ((index * 5) % 7) for index, ticker in enumerate(tickers)}
    vendor = Vendor(delays=delays, down={"VHG", "ALD", "MSG"})
    allowance = Allowance(11)
    valuations, failed = refresh(s, tickers, vendor, allowance, connections=8, workers=3)
    expect.true(len(vendor.calls) == 11 and len(set(vendor.calls)) == 11, "the number of downloads is wrong")
    expect.true(vendor.peak <= 8, "too many connections")
    expect.true(allowance.remaining == 0 and allowance.lowest >= 0, "the allowance sheet is wrong")
    downloaded = set(vendor.calls)
    valued = [ticker for ticker in tickers if ticker in downloaded and ticker not in vendor.down]
    expect_valued(valuations, valued, vendor.paths)
    expected_failed = {}
    for ticker in tickers:
        if ticker not in downloaded:
            expected_failed[ticker] = "no allowance"
        elif ticker in vendor.down:
            expected_failed[ticker] = Vendor.message(ticker)
    expect.equal(failed, expected_failed, what="failed")
    expect.equal(list(failed), list(expected_failed), what="order")
    pids = worker_pids(valuations)
    expect.true(os.getpid() not in pids and len(pids) <= 3, "the wrong processes were used")
