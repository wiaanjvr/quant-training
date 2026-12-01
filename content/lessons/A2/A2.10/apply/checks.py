import time

from qcheck import CheckFailed, check, expect

MEASURE = (
    "Profile `nightly_valuation_legacy(*sample_night())` under `cProfile` and sort by `tottime`, the time a "
    "function spends in its own lines. `cumtime` is largest for the outermost function, which only waits."
)


# ---- the reference: the legacy job, exactly as it appears in the starter --------------------------------


def legacy_parse_position(line):
    client, ticker, quantity, currency = line.strip().split(",")
    return client, ticker, float(quantity), currency


def legacy_lookup_price(ticker, price_rows):
    for listed, price in price_rows:
        if listed == ticker:
            return price
    raise KeyError(ticker)


def legacy_latest_rate(currency, rate_rows):
    latest = None
    for day, listed, rate in rate_rows:
        if listed == currency:
            latest = rate
    if latest is None:
        raise KeyError(currency)
    return latest


def legacy(position_lines, price_rows, rate_rows):
    totals = {}
    for line in position_lines:
        if not line.strip():
            continue
        client, ticker, quantity, currency = legacy_parse_position(line)
        value = quantity * legacy_lookup_price(ticker, price_rows) * legacy_latest_rate(currency, rate_rows)
        totals[client] = totals.get(client, 0.0) + value
    return dict(sorted(totals.items()))


CURRENCIES = ["GBP", "USD", "EUR", "ZAR"]


def night(position_count, security_count, day_count, shift=0):
    """A deterministic night. `shift` changes every price and rate without changing a ticker or a client."""
    base = {"GBP": 1.0, "USD": 0.79 + 0.01 * shift, "EUR": 0.86 - 0.01 * shift, "ZAR": 0.043}
    price_rows = [(f"T{number:04d}", 20.0 + (number * 7 + shift * 3) % 90 + 0.25) for number in range(security_count)]
    rate_rows = [
        (f"2026-{1 + day // 21:02d}-{1 + day % 21:02d}", currency, base[currency] * (1 + 0.0004 * ((day * 7 + place) % 11 - 5)))
        for day in range(day_count)
        for place, currency in enumerate(CURRENCIES)
    ]
    position_lines = [
        f"Client {(number * 13) % 300:03d},T{(number * 37) % security_count:04d},{100 + number % 50},"
        f"{CURRENCIES[(number * 37) % security_count % 4]}"
        for number in range(position_count)
    ]
    return position_lines, price_rows, rate_rows


SMALL_PRICES = [("HLX", 50.0), ("ORB", 20.0), ("VHG", 200.0)]
SMALL_RATES = [
    ("2026-11-26", "USD", 0.80),
    ("2026-11-26", "EUR", 0.85),
    ("2026-11-26", "GBP", 1.0),
    ("2026-11-27", "USD", 0.78),
    ("2026-11-27", "EUR", 0.86),
    ("2026-11-27", "GBP", 1.0),
]
SMALL_LINES = ["Okafor,HLX,100,USD", "Okafor,ORB,50,GBP", "Hartwell,VHG,10,EUR", "Hartwell,HLX,20,USD"]


def fastest(function, *args, repeat=3):
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        function(*args)
        best = min(best, time.perf_counter() - start)
    return best


def run_reference(reference, args):
    """What the reference returns, and the faster of two timed runs of it, in seconds."""
    best = float("inf")
    result = None
    for _ in range(2):
        start = time.perf_counter()
        result = reference(*args)
        best = min(best, time.perf_counter() - start)
    return result, best


def time_player(function, args, slow, needed):
    """Best time of the player's function, in seconds. One that is nowhere near the required factor is
    timed once only, so that a slow submission gets its message and not a timeout."""
    fast = fastest(function, *args, repeat=1)
    if slow / max(fast, 1e-9) >= needed / 4:
        fast = min(fast, fastest(function, *args, repeat=4))
    return max(fast, 1e-9)


def same_totals(actual, expected, what, ordered=False):
    expect.is_type(actual, dict, what=what)
    expect.equal(sorted(actual), sorted(expected), what=f"sorted({what})")
    if ordered:
        expect.true(
            list(actual) == sorted(actual),
            f"`{what}` has the right clients, but not in alphabetical order as the legacy job returns them: "
            f"it starts {list(actual)[:3]}.",
        )
    for client, total in expected.items():
        expect.close(actual[client], total, rel=1e-9, tol=1e-6, what=f'{what}["{client}"]')


@check("A small night worked by hand: totals in pounds, clients in alphabetical order", concept="py.optimisation")
def small_night(s):
    result = s.call("nightly_valuation", SMALL_LINES, SMALL_PRICES, SMALL_RATES)
    same_totals(result, {"Hartwell": 2_500.0, "Okafor": 4_900.0}, "nightly_valuation(position_lines, price_rows, rate_rows)", ordered=True)


@check(
    "The rate used is the last one listed for the currency",
    concept="py.dicts",
    feedback="`rate_rows` is in date order and holds a rate for every day. The legacy job reads to the end "
    "and keeps the last match. A dict filled in the same order does the same, because a later row "
    "overwrites an earlier one; stopping at the first match would use the oldest rate.",
)
def latest_rate_used(s):
    rates = [("2026-11-25", "USD", 0.50), ("2026-11-26", "USD", 0.70), ("2026-11-27", "USD", 0.80)]
    result = s.call("nightly_valuation", ["Okafor,HLX,10,USD"], [("HLX", 100.0)], rates)
    same_totals(result, {"Okafor": 800.0}, "nightly_valuation(position_lines, price_rows, three_days_of_rates)")


@check("The totals agree with the legacy job on a 400-position night", category="numerical", concept="py.optimisation")
def matches_legacy(s):
    inputs = night(400, 500, 30)
    same_totals(
        s.call("nightly_valuation", *inputs), legacy(*inputs), "nightly_valuation(position_lines, price_rows, rate_rows)", ordered=True
    )


@check("Blank lines are ignored, and a night with no positions is an empty dict", category="edge", concept="py.optimisation")
def blank_and_empty(s):
    lines = ["", "Okafor,HLX,100,USD\n", "   ", "Okafor,ORB,50,GBP\n", "\n"]
    result = s.call("nightly_valuation", lines, SMALL_PRICES, SMALL_RATES)
    same_totals(result, {"Okafor": 4_900.0}, "nightly_valuation(lines_with_blanks, price_rows, rate_rows)")
    expect.equal(s.call("nightly_valuation", [], SMALL_PRICES, SMALL_RATES), {}, what="nightly_valuation([], price_rows, rate_rows)")


@check(
    "A ticker with no price, or a currency with no rate, is still a KeyError",
    category="edge",
    concept="py.dicts",
    feedback="The legacy job stops with a `KeyError` when it cannot price or convert a position. Looking up "
    "with square brackets keeps that behaviour. A default of zero or one would produce a total that looks "
    "complete and is wrong.",
)
def unknown_raises(s):
    function = s.fn("nightly_valuation")
    for lines, missing in [(["Okafor,TMS,5,USD"], "a ticker with no price"), (["Okafor,HLX,5,CHF"], "a currency with no rate")]:
        try:
            result = function(lines, list(SMALL_PRICES), list(SMALL_RATES))
        except KeyError:
            continue
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"A position in {missing} should raise KeyError, but `nightly_valuation` raised {type(exc).__name__}: {exc}") from None
        raise CheckFailed(f"A position in {missing} should raise KeyError, but `nightly_valuation` returned {result!r}.")


@check(
    "position_lines may be a stream that can be read only once",
    category="edge",
    concept="py.lazy_pipelines",
    feedback="The custodian's file arrives as a stream: a generator gives up each line once and is then "
    "empty. Read `position_lines` in a single loop; do not call `len` on it, index it, or loop over it twice.",
)
def one_pass_stream(s):
    function = s.fn("nightly_valuation")
    try:
        result = function((line for line in SMALL_LINES), list(SMALL_PRICES), list(SMALL_RATES))
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`nightly_valuation(generator_of_lines, price_rows, rate_rows)` raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    same_totals(result, {"Hartwell": 2_500.0, "Okafor": 4_900.0}, "nightly_valuation(generator_of_lines, price_rows, rate_rows)")


@check("The lines, prices and rates are left as they were found", category="quality", concept="py.optimisation")
def inputs_unchanged(s):
    lines, price_rows, rate_rows = night(50, 40, 5)
    s.expect_no_mutation("nightly_valuation", lines, price_rows, rate_rows)


@check(
    "At least 20 times faster than the legacy job on a full-sized night, with the same totals",
    category="efficiency",
    concept="py.complexity",
    feedback="Two legacy functions walk a list once for every position. Removing the first makes the job "
    "three or four times faster and no more, because the second then accounts for nearly all of what is left. Profile "
    "your own `nightly_valuation` on `sample_night()`: whatever is at the top now is the next thing to fix.",
)
def twenty_times_faster(s):
    inputs = night(2_000, 6_000, 252)
    expected, slow = run_reference(legacy, inputs)
    try:
        same_totals(s.call("nightly_valuation", *inputs), expected, "nightly_valuation(*full_sized_night)")
    except CheckFailed as failure:
        raise CheckFailed(
            "No timing was taken, because on the full-sized night the totals differ from the legacy job's: "
            f"{failure} A faster job that gives different numbers is not an optimisation.",
            raised=failure.raised,
        ) from None
    fast = time_player(s.fn("nightly_valuation"), inputs, slow, needed=20)
    ratio = slow / fast
    expect.true(
        ratio >= 20,
        f"On 2,000 positions, 6,000 prices and 252 days of rates `nightly_valuation` took {fast * 1000:.1f} ms "
        f"against {slow * 1000:.1f} ms for the legacy job, which makes it {ratio:.1f} times as fast. The "
        "specification asks for at least 20 times.",
    )


@check("HOT_SPOT names the legacy function with the most time in its own lines", concept="py.profiling", feedback=MEASURE)
def hot_spot_named(s):
    answer = s.var("HOT_SPOT")
    expect.is_type(answer, str, what="HOT_SPOT")
    name = answer.strip().removesuffix("()")
    if name == "nightly_valuation_legacy":
        raise CheckFailed(
            "`nightly_valuation_legacy` has the largest cumulative time, because everything happens inside "
            "it, but almost none of that time is spent in its own lines."
        )
    if name == "latest_rate":
        raise CheckFailed(
            "`latest_rate` is where most of the time goes once the first problem has been fixed. In the "
            "legacy job as it stands, another function has about twice as much own time."
        )
    if name == "parse_position":
        raise CheckFailed(
            "`parse_position` is Dev's theory. It is called for every line, but the profile shows that it "
            "accounts for about one per cent of the run."
        )
    expect.equal(name, "lookup_price", what="HOT_SPOT")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.caching",
    feedback="A hidden case values two different nights one after the other: the same clients and tickers, "
    "with different prices and rates. Anything you build to avoid repeated work must be built from the "
    "arguments of the current call. A lookup table or cache that survives from one call to the next will "
    "answer tonight's question with last night's numbers.",
)
def fresh_every_night(s):
    first = night(120, 60, 4)
    second = night(120, 60, 4, shift=2)
    function = s.fn("nightly_valuation")
    for inputs in (first, second, first):
        try:
            result = function(*inputs)
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"raised {type(exc).__name__}", raised=type(exc).__name__) from None
        same_totals(result, legacy(*inputs), "the totals")
