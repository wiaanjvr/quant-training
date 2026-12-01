import os

import risklib
from risklib import Portfolio, Scenario, TailResult

from qcheck import CheckFailed, check, expect, short

SCENARIOS = [
    Scenario("equity crash", -0.25, 0.12, paths=3_000),
    Scenario("rate shock", -0.10, 0.08, paths=3_000),
    Scenario("currency slide", -0.06, 0.10, paths=3_000),
]
BOOK = [
    Portfolio("OKA", (0.30, 0.25, 0.20, 0.15, 0.10)),
    Portfolio("MAR", (0.22, 0.19, 0.17, 0.14, 0.11, 0.09, 0.08)),
    Portfolio("VAL", (0.50, 0.30, 0.20)),
    Portfolio("HAR", (0.125,) * 8),
    Portfolio("SOL", (0.40, 0.35, 0.25)),
    Portfolio("DUB", (0.20,) * 5),
    Portfolio("LAU", (0.60, 0.40)),
    Portfolio("RAM", (0.10,) * 10),
]

PROCESSES = (
    "Threads share one interpreter and one GIL, so a pure-Python simulation gains nothing from them. "
    "Each process has its own. Hand the work to a `ProcessPoolExecutor` created with "
    '`mp_context=multiprocessing.get_context("fork")`.'
)

PICKLING = (
    "The pool could not send your worker function to another process. A function travels to a worker by "
    "name, so it must be defined with `def` at the top level of your file: not inside another function, "
    "and not as a `lambda`."
)

_reference = {}


def reference(portfolio, scenario):
    """The correct tail return, computed once in the check's own process."""
    key = (portfolio.client_id, portfolio.weights, scenario)
    if key not in _reference:
        _reference[key] = risklib.simulate_tail(portfolio, scenario).tail_return
    return _reference[key]


def call(s, what, name, *args, **kwargs):
    """Call a player function, describing the call in the words the player would use."""
    function = s.fn(name)
    try:
        return function(*args, **kwargs)
    except CheckFailed:
        raise
    except Exception as error:  # noqa: BLE001 - turned into a readable failure
        message = f"`{what}` raised {type(error).__name__}: {error}"
        if "pickle" in str(error).lower() or "local object" in str(error):
            message += "\n" + PICKLING
        raise CheckFailed(message, raised=type(error).__name__) from None


def stress(s, portfolios, scenarios, workers):
    """Run the player's run_stress on a fresh pickle count; return (flat list of results, pickle counts)."""
    what = f"run_stress(portfolios, scenarios, workers={workers})"
    risklib.reset_shipments()
    report = call(s, what, "run_stress", portfolios, scenarios, workers=workers)
    counts = risklib.shipments()
    expect.is_type(report, dict, what=what)
    expect.equal(list(report), [portfolio.client_id for portfolio in portfolios], what=f"list({what})")
    flat = []
    for portfolio in portfolios:
        results = report[portfolio.client_id]
        expect.true(
            isinstance(results, list) and len(results) == len(scenarios),
            f"`{what}[{portfolio.client_id!r}]` should be a list of {len(scenarios)} TailResult, one per "
            f"scenario, but it is {short(results)}.",
        )
        for scenario, result in zip(scenarios, results):
            expect.true(
                isinstance(result, TailResult),
                f"`{what}[{portfolio.client_id!r}]` should hold the TailResult objects that `simulate_tail` "
                f"returns, but it holds {short(result)}.",
            )
            expect.true(
                result.client_id == portfolio.client_id and result.scenario == scenario.name,
                f"`{what}[{portfolio.client_id!r}]` should hold {portfolio.client_id}'s results in the order of "
                f"`scenarios`, but where {scenario.name!r} belongs it has {result.client_id} under "
                f"{result.scenario!r}.",
            )
            expect.close(
                result.tail_return,
                reference(portfolio, scenario),
                tol=1e-12,
                what=f"the tail_return for {portfolio.client_id} under {scenario.name!r}",
            )
            flat.append(result)
    return flat, counts


@check("Every portfolio is stressed under every scenario, in order", concept="py.multiprocessing")
def every_portfolio_every_scenario(s):
    flat, _ = stress(s, BOOK[:4], SCENARIOS, workers=2)
    expect.equal(len(flat), 12, what="the number of results")


@check(
    "The simulations run in worker processes, not in the calling process",
    concept="py.gil",
    feedback=PROCESSES,
)
def runs_in_workers(s):
    flat, _ = stress(s, BOOK[:6], SCENARIOS, workers=3)
    at_home = sum(1 for result in flat if result.pid == os.getpid())
    expect.true(
        at_home == 0,
        f"With six portfolios and `workers=3`, {at_home} of the 18 simulations ran in the calling process. "
        "Every TailResult records the process that computed it.",
    )


@check(
    "The work is shared between workers, and never more than `workers` of them",
    category="edge",
    concept="py.multiprocessing",
    feedback="`workers` is the size of the pool: pass it as `max_workers`. Give the pool several tasks, "
    "so that it has something to share out: one task holding the whole book runs in a single worker.",
)
def shares_the_work(s):
    flat, _ = stress(s, BOOK, SCENARIOS[:2], workers=2)
    pids = {result.pid for result in flat} - {os.getpid()}
    expect.true(
        len(pids) == 2,
        f"With eight portfolios and `workers=2`, the simulations ran in {len(pids)} worker "
        f"process{'es' if len(pids) != 1 else ''}. It should be 2.",
    )


@check(
    "No portfolio is pickled more than once per run",
    category="efficiency",
    concept="py.multiprocessing",
    feedback="Everything you submit to a pool is pickled, once for every task it appears in. One task per "
    "(portfolio, scenario) pair sends each portfolio once per scenario. Make the unit of work one "
    "portfolio together with all of its scenarios.",
)
def one_pickle_per_portfolio(s):
    scenarios = SCENARIOS + [Scenario("slow grind", -0.03, 0.05, paths=3_000)]
    _, counts = stress(s, BOOK[:5], scenarios, workers=2)
    worst = max(counts.values(), default=0)
    expect.true(
        worst <= 1,
        f"After one run of five portfolios under four scenarios, `risklib.shipments()` is {counts}. "
        "No portfolio should be pickled more than once.",
    )


@check(
    "One worker, or one portfolio, is computed in the calling process with no pool",
    category="edge",
    concept="py.optimisation",
    feedback="Starting processes and pickling data cost time. When there is nothing to share out, a pool "
    "can only make the run slower: test for that case first and use a plain loop.",
)
def small_runs_stay_home(s):
    flat, counts = stress(s, BOOK[:3], SCENARIOS, workers=1)
    expect.true(
        all(result.pid == os.getpid() for result in flat) and not counts,
        "With `workers=1` every simulation should run in the calling process and nothing should be "
        "pickled. A pool was started all the same.",
    )
    flat, counts = stress(s, BOOK[3:4], SCENARIOS, workers=4)
    expect.true(
        all(result.pid == os.getpid() for result in flat) and not counts,
        "A single portfolio should be computed in the calling process even when `workers=4`: there is "
        "nothing to share out.",
    )


@check("An empty book returns an empty report", category="edge", concept="py.multiprocessing")
def empty_book(s):
    report = call(s, "run_stress([], scenarios, workers=4)", "run_stress", [], SCENARIOS, workers=4)
    expect.equal(report, {}, what="run_stress([], scenarios, workers=4)")


@check(
    "Results are paired with the right client, whichever worker finishes first",
    concept="py.multiprocessing",
    feedback="`pool.map` returns results in the order of the tasks, not the order they finish. Pair them "
    "with the portfolios in that same order.",
)
def order_follows_the_book(s):
    heavy = Portfolio("KDR", tuple([0.04] * 25))
    book = [heavy, BOOK[2], BOOK[4], BOOK[6]]
    flat, _ = stress(s, book, SCENARIOS[:2], workers=3)
    expect.equal(len(flat), 8, what="the number of results")


@check(
    "A portfolio whose weights do not sum to 1 stops the run with ValueError",
    category="edge",
    concept="py.multiprocessing",
    feedback="An exception raised in a worker process is pickled, sent back and re-raised in the parent "
    "when that result is read. Let it through: do not catch it and return a book with a client missing.",
)
def bad_weights_stop_the_run(s):
    book = [BOOK[0], Portfolio("TMS", (0.50, 0.30, 0.10)), BOOK[4], BOOK[5]]
    function = s.fn("run_stress")
    for workers in (2, 1):
        what = f"run_stress(portfolios, scenarios, workers={workers})"
        try:
            function(book, SCENARIOS, workers=workers)
        except ValueError:
            continue
        except Exception as error:  # noqa: BLE001 - reported to the player
            raise CheckFailed(
                f"`{what}` should raise ValueError when a portfolio's weights sum to 0.9, but it raised "
                f"{type(error).__name__}: {error}"
            ) from None
        raise CheckFailed(
            f"`{what}` should raise ValueError when a portfolio's weights sum to 0.9, but it returned a "
            "report as if nothing were wrong."
        )


@check(
    "worst_by_client gives each client's most damaging scenario and leaves the report alone",
    concept="py.pure_functions",
    feedback="The most damaging scenario has the most negative `tail_return`: `min` with a key. Build a "
    "new dict of `(scenario, tail_return)` pairs and leave the report as you found it.",
)
def worst_by_client_picks_the_hardest(s):
    report = {
        "OKA": [
            TailResult("OKA", "equity crash", -0.3125, 4101),
            TailResult("OKA", "rate shock", -0.1250, 4102),
            TailResult("OKA", "slow grind", -0.0200, 4101),
        ],
        "LAU": [
            TailResult("LAU", "equity crash", -0.0500, 4102),
            TailResult("LAU", "rate shock", -0.4375, 4101),
            TailResult("LAU", "slow grind", 0.0100, 4102),
        ],
        "RAM": [
            TailResult("RAM", "equity crash", 0.0400, 4101),
            TailResult("RAM", "slow grind", 0.0150, 4101),
        ],
    }
    result = s.expect_no_mutation("worst_by_client", report)
    expect.equal(
        result,
        {"OKA": ("equity crash", -0.3125), "LAU": ("rate shock", -0.4375), "RAM": ("slow grind", 0.0150)},
        what="worst_by_client(report)",
    )
    expect.equal(list(result), ["OKA", "LAU", "RAM"], what="list(worst_by_client(report))")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.multiprocessing",
    feedback="A hidden case runs the same book twice in a row, with more workers than there are "
    "portfolios and with the scenarios passed as a tuple, then asks `worst_by_client` about the result. "
    "The second run must not depend on anything the first left behind, each run must pickle each "
    "portfolio at most once, and no simulation may run in the calling process.",
)
def twice_with_spare_workers(s):
    book = [BOOK[1], BOOK[6], BOOK[3]]
    scenarios = tuple(SCENARIOS)
    for _ in range(2):
        flat, counts = stress(s, book, scenarios, workers=8)
        pids = {result.pid for result in flat}
        expect.true(os.getpid() not in pids and 2 <= len(pids) <= 3, "the wrong processes were used")
        expect.true(max(counts.values(), default=0) <= 1, "a portfolio was pickled more than once")
    report = call(s, "run_stress(...)", "run_stress", book, scenarios, workers=8)
    worst = call(s, "worst_by_client(...)", "worst_by_client", report)
    expect.is_type(worst, dict, what="the result")
    for portfolio in book:
        hardest = min(scenarios, key=lambda scenario: reference(portfolio, scenario))
        pair = worst.get(portfolio.client_id)
        expect.true(
            isinstance(pair, tuple) and len(pair) == 2 and pair[0] == hardest.name
            and abs(pair[1] - reference(portfolio, hardest)) < 1e-12,
            "the worst scenario is wrong",
        )
