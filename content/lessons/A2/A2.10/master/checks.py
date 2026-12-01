import time

from qcheck import CheckFailed, check, expect

ROUTES = (
    "A share can be reached by several routes: directly, through one fund, and through funds inside other "
    "funds. The amounts arriving by every route add up, each scaled by the weights along its own route."
)


# ---- the reference: the legacy report, exactly as it appears in the starter -----------------------------


def legacy_expand(instrument, amount, funds, exposures):
    if instrument in funds:
        for constituent, weight in funds[instrument].items():
            legacy_expand(constituent, amount * weight, funds, exposures)
    else:
        exposures[instrument] = exposures.get(instrument, 0.0) + amount


def legacy_look_through(holdings, funds):
    exposures = {}
    for instrument, amount in holdings.items():
        legacy_expand(instrument, amount, funds, exposures)
    return exposures


def legacy_restricted(exposures, restricted):
    total = 0.0
    for ticker, amount in exposures.items():
        if ticker in restricted:
            total += amount
    return total


def legacy_report(book, funds, restricted):
    report = {}
    for client, holdings in book.items():
        report[client] = legacy_restricted(legacy_look_through(holdings, funds), restricted)
    return report


def morning(layers=7, clients=60, names=1_500):
    """A deterministic morning in the shape of the starter's sample_morning(): (book, funds, restricted)."""
    letters = "ABC"
    funds = {}
    for level in range(layers):
        for place, letter in enumerate(letters):
            if level == layers - 1:
                funds[f"FUND{level}{letter}"] = {f"{letter}{number:02d}": 0.125 for number in range(8)}
            else:
                below = [f"FUND{level + 1}{letters[(place + step) % 3]}" for step in range(3)]
                funds[f"FUND{level}{letter}"] = {below[0]: 0.45, below[1]: 0.30, below[2]: 0.20, f"D{level}{letter}": 0.05}
    book = {
        f"Client {number:03d}": {
            f"FUND0{letters[number % 3]}": 400_000.0 + 1_000.0 * number,
            f"FUND0{letters[(number + 1) % 3]}": 250_000.0,
            f"X{number % 7:02d}": 50_000.0,
        }
        for number in range(clients)
    }
    restricted = [f"R{number:04d}" for number in range(names)] + ["A03", "B07", "D2A", "X03", "A03"]
    return book, funds, restricted


# A small structure worked by hand. BALANCED reaches CORE by two routes.
FUNDS = {
    "BALANCED": {"GROWTH": 0.5, "INCOME": 0.5},
    "GROWTH": {"CORE": 1.0},
    "INCOME": {"CORE": 0.5, "ORB": 0.5},
    "CORE": {"HLX": 0.4, "VHG": 0.6},
}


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


def same_amounts(actual, expected, what):
    """Two dicts of name -> pounds agree to one part in a billion."""
    expect.is_type(actual, dict, what=what)
    expect.equal(sorted(actual), sorted(expected), what=f"sorted({what})")
    for name, amount in expected.items():
        expect.close(actual[name], amount, rel=1e-9, tol=1e-6, what=f'{what}["{name}"]')


@check("look_through: a fund of shares is opened into its shares", concept="py.optimisation")
def opens_one_fund(s):
    result = s.call("look_through", {"CORE": 100_000.0}, FUNDS)
    same_amounts(result, {"HLX": 40_000.0, "VHG": 60_000.0}, 'look_through({"CORE": 100000.0}, funds)')


@check("look_through: funds inside funds, with one fund reached by two routes", concept="py.optimisation", feedback=ROUTES)
def opens_funds_of_funds(s):
    result = s.call("look_through", {"BALANCED": 1_000_000.0}, FUNDS)
    # CORE receives 500,000 through GROWTH and 250,000 through INCOME.
    same_amounts(result, {"HLX": 300_000.0, "VHG": 450_000.0, "ORB": 250_000.0}, 'look_through({"BALANCED": 1000000.0}, funds)')


@check("look_through: a share held directly and through a fund is one line, and no holdings is no exposure", category="edge", concept="py.dicts", feedback=ROUTES)
def direct_and_through(s):
    result = s.call("look_through", {"HLX": 10_000.0, "CORE": 50_000.0, "KDR": 5_000.0}, FUNDS)
    same_amounts(result, {"HLX": 30_000.0, "VHG": 30_000.0, "KDR": 5_000.0}, "look_through(holdings, funds)")
    expect.equal(s.call("look_through", {}, FUNDS), {}, what="look_through({}, funds)")


@check(
    "restricted_exposure: the total on the restricted list, however the list is given",
    concept="py.sets",
    feedback="`restricted` may be a list, a tuple or a stream that can be read only once, and may repeat a "
    "name. Build a set from it once, before the first membership test: a set can be asked any number of "
    "times, and a name that appears twice is still one restriction.",
)
def restricted_total(s):
    exposures = {"HLX": 300_000.0, "VHG": 450_000.0, "ORB": 250_000.0}
    expect.close(
        s.call("restricted_exposure", exposures, ["ORB", "TMS", "HLX", "ORB"]), 550_000.0, tol=1e-6,
        what='restricted_exposure(exposures, ["ORB", "TMS", "HLX", "ORB"])',
    )
    expect.close(
        s.call("restricted_exposure", exposures, ("KDR", "TMS")), 0.0, tol=1e-9,
        what='restricted_exposure(exposures, ("KDR", "TMS"))',
    )
    function = s.fn("restricted_exposure")
    try:
        streamed = function(dict(exposures), (name for name in ["VHG", "VHG"]))
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`restricted_exposure(exposures, generator_of_names)` raised {type(exc).__name__}: {exc}") from None
    expect.close(streamed, 450_000.0, tol=1e-6, what="restricted_exposure(exposures, generator_of_names)")


@check("morning_report: every client's restricted exposure, on a book worked by hand", concept="py.optimisation")
def report_small(s):
    book = {
        "Okafor": {"BALANCED": 1_000_000.0},
        "Hartwell": {"CORE": 200_000.0, "ORB": 40_000.0},
        "Adeyemi": {"KDR": 75_000.0},
    }
    result = s.call("morning_report", book, FUNDS, ["ORB", "HLX"])
    same_amounts(result, {"Okafor": 550_000.0, "Hartwell": 120_000.0, "Adeyemi": 0.0}, "morning_report(book, funds, restricted)")
    expect.equal(list(result), ["Okafor", "Hartwell", "Adeyemi"], what="list(morning_report(book, funds, restricted))")


@check("The figures agree with the legacy report to one part in a billion on a five-layer structure", category="numerical", concept="py.optimisation")
def matches_legacy(s):
    book, funds, restricted = morning(layers=5, clients=12, names=40)
    holdings = book["Client 004"]
    same_amounts(s.call("look_through", holdings, funds), legacy_look_through(holdings, funds), "look_through(holdings, funds)")
    same_amounts(s.call("morning_report", book, funds, restricted), legacy_report(book, funds, restricted), "morning_report(book, funds, restricted)")


@check("The book, the funds and the restricted list are left as they were found", category="quality", concept="py.optimisation")
def inputs_unchanged(s):
    book, funds, restricted = morning(layers=3, clients=4, names=10)
    s.expect_no_mutation("morning_report", book, funds, restricted)
    s.expect_no_mutation("look_through", book["Client 001"], funds)


@check(
    "morning_report is at least 25 times faster than the legacy report on a full morning, with the same figures",
    category="efficiency",
    concept="py.complexity",
    feedback="Profile your own `morning_report` on `sample_morning()` and read the call counts. Is any fund "
    "opened more than once in a report: along a second route, or again for the next client? Is the "
    "restricted list searched, or converted, more than once? Work that does not depend on the client "
    "belongs before the loop over clients.",
)
def twenty_five_times_faster(s):
    inputs = morning()
    expected, slow = run_reference(legacy_report, inputs)
    try:
        same_amounts(s.call("morning_report", *inputs), expected, "morning_report(*full_morning)")
    except CheckFailed as failure:
        raise CheckFailed(
            "No timing was taken, because on the full morning the figures differ from the legacy report's: "
            f"{failure} A faster report that gives different numbers is not an optimisation.",
            raised=failure.raised,
        ) from None
    fast = time_player(s.fn("morning_report"), inputs, slow, needed=25)
    ratio = slow / fast
    expect.true(
        ratio >= 25,
        f"On 60 clients, seven layers of funds and 1,500 restricted names `morning_report` took "
        f"{fast * 1000:.1f} ms against {slow * 1000:.1f} ms for the legacy report, which makes it "
        f"{ratio:.1f} times as fast. The specification asks for at least 25 times.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.caching",
    feedback="A hidden case calls your functions with one set of fund compositions, then with different "
    "compositions under the same fund names, then with the first set again. Whatever you remember about a "
    "fund is true only for the compositions it was computed from. A store that outlives the call serves "
    "yesterday's structure; create it inside the call, from that call's arguments.",
)
def fresh_every_call(s):
    monday = {"FEEDER": {"CORE": 0.6, "HLX": 0.4}, "CORE": {"ORB": 0.5, "VHG": 0.5}}
    tuesday = {"FEEDER": {"CORE": 0.5, "KDR": 0.5}, "CORE": {"ORB": 1.0}}
    holdings = {"FEEDER": 1_000_000.0}
    book = {"Okafor": {"FEEDER": 1_000_000.0}, "Hartwell": {"CORE": 300_000.0}}
    for funds, restricted in ((monday, ["ORB"]), (tuesday, ["KDR", "VHG"]), (monday, ["HLX", "VHG"])):
        exposures = s.call("look_through", holdings, funds)
        same_amounts(exposures, legacy_look_through(holdings, funds), "the exposures")
        exposures.clear()
        same_amounts(s.call("morning_report", book, funds, restricted), legacy_report(book, funds, restricted), "the report")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.caching",
    feedback="A hidden case reaches the same fund with different amounts of money: held directly by one "
    "client, through another fund by the same client, and in a different size by the next client. What you "
    "remember about a fund must not depend on how much was invested the first time it was opened; remember "
    "its breakdown per pound and scale it each time.",
)
def same_fund_different_amounts(s):
    funds = {
        "FEEDER": {"CORE": 0.5, "SATELLITE": 0.3, "HLX": 0.2},
        "SATELLITE": {"CORE": 0.5, "KDR": 0.5},
        "CORE": {"HLX": 0.25, "ORB": 0.75},
    }
    book = {
        "Okafor": {"FEEDER": 800_000.0, "CORE": 100_000.0, "HLX": 20_000.0},
        "Hartwell": {"CORE": 40_000.0, "FEEDER": 10_000.0},
        "Adeyemi": {},
        "Mbeki": {"SATELLITE": 60_000.0, "VHG": 5_000.0},
    }
    restricted = ("HLX", "KDR", "HLX")
    for client, holdings in book.items():
        same_amounts(s.call("look_through", holdings, funds), legacy_look_through(holdings, funds), "the exposures")
    same_amounts(s.call("morning_report", book, funds, restricted), legacy_report(book, funds, restricted), "the report")
    same_amounts(s.call("morning_report", book, funds, []), {client: 0.0 for client in book}, "the report")
