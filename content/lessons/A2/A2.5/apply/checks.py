import copy
from functools import partial

from qcheck import CheckFailed, check, expect, short

TERMS = {
    "Okafor Family Trust": {"rate": 0.0075, "minimum": 25_000.0},
    "Marchetti Family Office": {"rate": 0.0060, "minimum": 50_000.0},
    "Lindqvist Estate": {"rate": 0.0100, "minimum": 15_000.0},
    "Hartwell Family Office": {"rate": 0.0085, "minimum": 20_000.0},
}
PORTFOLIOS = [
    {"client": "Okafor Family Trust", "value": 6_930_000.0},
    {"client": "Marchetti Family Office", "value": 48_200_000.0},
    {"client": "Lindqvist Estate", "value": 1_150_000.0},
    {"client": "Hartwell Family Office", "value": 2_400_000.0},
]

LATE_BINDING = (
    "If every client is charged on the same terms, the calculators are sharing one variable. A `lambda` "
    "or inner function written in a loop reads the loop variable when it is called, after the loop has "
    "finished. Give each calculator its own values with `functools.partial` or a factory function."
)


def calculators_from(s, terms, what="build_calculators(terms)"):
    """Call the player's build_calculators on the object given (no copy) and check the shape of the result."""
    builder = s.fn("build_calculators")
    try:
        made = builder(terms)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.is_type(made, dict, what=what)
    expect.equal(sorted(made), sorted(terms), what=f"the client names in {what}")
    for client, calculator in made.items():
        expect.true(
            callable(calculator),
            f"`{what}[{client!r}]` should be a function of the portfolio value, "
            f"but it is {short(calculator)} ({type(calculator).__name__}).",
        )
    return made


def charge(calculators, client, value):
    """Call one calculator with a readable failure."""
    what = f"build_calculators(terms)[{client!r}]({value!r})"
    try:
        fee = calculators[client](value)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    return fee, what


def run_of(s, portfolios, calculators, what="fee_run(portfolios, calculators)"):
    result = s.call("fee_run", portfolios, calculators)
    expect.is_type(result, list, what=what)
    for record in result:
        expect.true(
            isinstance(record, dict) and set(record) == {"client", "value", "fee"},
            f'`{what}` should be a list of dicts with the keys "client", "value" and "fee", '
            f"but it contains {short(record)}.",
        )
    return result


def flat(rate):
    """A calculator with no minimum, for checks that supply their own calculators."""
    return lambda value: value * rate


def reference_calculators():
    """Correct calculators for TERMS, so that fee_run is assessed independently of build_calculators."""

    def fee(value, rate, minimum):
        return max(value * rate, minimum)

    return {client: partial(fee, rate=mandate["rate"], minimum=mandate["minimum"]) for client, mandate in TERMS.items()}


@check("management_fee: the rate, the minimum, and the default minimum", concept="py.pure_functions")
def fee_basic(s):
    s.expect_call("management_fee", 2_400_000.0, 0.0085, 20_000.0, returns=20_400.0, tol=1e-6)
    s.expect_call("management_fee", 1_150_000.0, 0.0100, 15_000.0, returns=15_000.0, tol=1e-6)
    s.expect_call("management_fee", 500_000.0, 0.0100, returns=5_000.0, tol=1e-6)
    s.expect_call("management_fee", 500_000.0, rate=0.0100, minimum=7_500.0, returns=7_500.0, tol=1e-6)


@check("build_calculators returns one function per client", concept="py.higher_order")
def one_calculator_each(s):
    calculators = calculators_from(s, copy.deepcopy(TERMS))
    fee, what = charge(calculators, "Hartwell Family Office", 2_400_000.0)
    expect.close(fee, 20_400.0, tol=1e-6, what=what)


@check("Each calculator applies its own client's rate and minimum", concept="py.closures", feedback=LATE_BINDING)
def own_terms(s):
    calculators = calculators_from(s, copy.deepcopy(TERMS))
    for client, expected in [
        ("Okafor Family Trust", 75_000.0),
        ("Marchetti Family Office", 60_000.0),
        ("Lindqvist Estate", 100_000.0),
        ("Hartwell Family Office", 85_000.0),
    ]:
        fee, what = charge(calculators, client, 10_000_000.0)
        expect.close(fee, expected, tol=1e-6, what=what)
    for client, expected in [
        ("Okafor Family Trust", 25_000.0),
        ("Marchetti Family Office", 50_000.0),
        ("Lindqvist Estate", 15_000.0),
        ("Hartwell Family Office", 20_000.0),
    ]:
        fee, what = charge(calculators, client, 1_000_000.0)
        expect.close(fee, expected, tol=1e-6, what=what)


@check(
    "Editing the terms table afterwards does not change a calculator",
    category="edge",
    concept="py.closures",
    feedback="A closure that keeps hold of the terms table, or of one client's terms dict, looks the "
    "numbers up again on every call and so sees every later edit. Take the rate and the minimum out of "
    "the table while the calculator is being built, and store those.",
)
def fixed_when_built(s):
    terms = copy.deepcopy(TERMS)
    calculators = calculators_from(s, terms)
    terms["Hartwell Family Office"]["rate"] = 0.02
    terms["Hartwell Family Office"]["minimum"] = 90_000.0
    terms["Okafor Family Trust"] = {"rate": 0.05, "minimum": 0.0}
    del terms["Lindqvist Estate"]
    terms["Abbey Estate"] = {"rate": 0.01, "minimum": 0.0}
    note = " after the terms table was edited"
    fee, what = charge(calculators, "Hartwell Family Office", 2_400_000.0)
    expect.close(fee, 20_400.0, tol=1e-6, what=what + note)
    fee, what = charge(calculators, "Okafor Family Trust", 6_930_000.0)
    expect.close(fee, 51_975.0, tol=1e-6, what=what + note)
    fee, what = charge(calculators, "Lindqvist Estate", 1_150_000.0)
    expect.close(fee, 15_000.0, tol=1e-6, what=what + note)


@check("fee_run returns new records, largest fee first", concept="py.sorting_keys")
def run_sorted(s):
    result = run_of(s, PORTFOLIOS, reference_calculators())
    expect.equal(
        [record["client"] for record in result],
        ["Marchetti Family Office", "Okafor Family Trust", "Hartwell Family Office", "Lindqvist Estate"],
        what="the clients of fee_run(portfolios, calculators), in order",
    )
    expect.seq_close(
        [record["fee"] for record in result],
        [289_200.0, 51_975.0, 20_400.0, 15_000.0],
        tol=1e-6,
        what="the fees of fee_run(portfolios, calculators)",
    )
    expect.seq_close(
        [record["value"] for record in result],
        [48_200_000.0, 6_930_000.0, 2_400_000.0, 1_150_000.0],
        tol=1e-6,
        what="the values of fee_run(portfolios, calculators)",
    )


@check(
    "Equal fees stay in the order given",
    category="edge",
    concept="py.sorting_keys",
    feedback="`sorted(..., reverse=True)` keeps tied records in their original order. Sorting ascending "
    "and then reversing the list flips them.",
)
def run_ties(s):
    portfolios = [
        {"client": "Abbey Estate", "value": 900_000.0},
        {"client": "Lindqvist Estate", "value": 1_150_000.0},
        {"client": "Hartwell Family Office", "value": 2_400_000.0},
        {"client": "Lindqvist Foundation", "value": 400_000.0},
    ]
    minimum_only = lambda value: 15_000.0  # noqa: E731 - every small mandate pays the same minimum
    calculators = {
        "Abbey Estate": minimum_only,
        "Lindqvist Estate": minimum_only,
        "Hartwell Family Office": flat(0.0085),
        "Lindqvist Foundation": minimum_only,
    }
    result = run_of(s, portfolios, calculators)
    expect.equal(
        [record["client"] for record in result],
        ["Hartwell Family Office", "Abbey Estate", "Lindqvist Estate", "Lindqvist Foundation"],
        what="the clients of fee_run(portfolios, calculators), where three mandates pay the same fee",
    )


@check(
    "fee_run changes nothing it is given and gives the same answer twice",
    category="quality",
    concept="py.pure_functions",
    feedback="Build a new dict for every record instead of adding a `\"fee\"` key to the caller's dict, "
    "sort into a new list, and keep no total or list outside the function. Then a second run has nothing "
    "left over from the first.",
)
def run_pure(s):
    portfolios = copy.deepcopy(PORTFOLIOS)
    calculators = {client: flat(mandate["rate"]) for client, mandate in TERMS.items()}
    runner = s.fn("fee_run")
    try:
        first = runner(portfolios, calculators)
        second = runner(portfolios, calculators)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`fee_run(portfolios, calculators)` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(
        portfolios == PORTFOLIOS,
        "`fee_run` changed the portfolios it was given (their order, or the dicts themselves). "
        "Callers do not expect their records to be edited.",
    )
    expect.is_type(first, list, what="fee_run(portfolios, calculators)")
    expect.true(
        not any(record is portfolio for record in first for portfolio in portfolios),
        "`fee_run` returned the caller's own dicts. Build a new dict for each record.",
    )
    expect.equal(second, first, what="a second fee_run(portfolios, calculators) with the same arguments")


@check(
    "Any function of one argument works as a calculator",
    concept="py.higher_order",
    feedback="`fee_run` should not care how a calculator was made. It looks the function up by client "
    "and calls it with the portfolio value: a `lambda`, a `def`, a `partial` and a closure all answer.",
)
def any_calculator(s):
    def tiered(value):
        return 5_000_000.0 * 0.01 + max(value - 5_000_000.0, 0.0) * 0.005

    def general_fee(value, rate, minimum):
        return max(value * rate, minimum)

    calculators = {
        "Okafor Family Trust": tiered,
        "Lindqvist Estate": partial(general_fee, rate=0.01, minimum=15_000.0),
        "Hartwell Family Office": lambda value: 30_000.0,
    }
    portfolios = [
        {"client": "Lindqvist Estate", "value": 1_150_000.0},
        {"client": "Hartwell Family Office", "value": 2_400_000.0},
        {"client": "Okafor Family Trust", "value": 6_930_000.0},
    ]
    result = run_of(s, portfolios, calculators)
    expect.equal(
        [record["client"] for record in result],
        ["Okafor Family Trust", "Hartwell Family Office", "Lindqvist Estate"],
        what="the clients of fee_run(portfolios, calculators), in order",
    )
    expect.seq_close(
        [record["fee"] for record in result], [59_650.0, 30_000.0, 15_000.0], tol=1e-6,
        what="the fees of fee_run(portfolios, calculators)",
    )


@check(
    "A client with no calculator raises KeyError",
    category="edge",
    concept="py.validation",
    feedback="Skipping the portfolio, or charging it nothing, turns a data error into lost revenue that "
    "nobody notices. Looking the calculator up with square brackets raises KeyError by itself.",
)
def missing_calculator(s):
    runner = s.fn("fee_run")
    portfolios = [
        {"client": "Hartwell Family Office", "value": 2_400_000.0},
        {"client": "Abbey Estate", "value": 900_000.0},
    ]
    calculators = {"Hartwell Family Office": flat(0.0085)}
    expect.raises(KeyError, runner, portfolios, calculators, what="fee_run(portfolios, calculators) with no calculator for Abbey Estate")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.closures",
    feedback="A hidden case builds calculators from a table with a single mandate and from an empty "
    "table, runs fees for no portfolios at all, values a portfolio at zero, and calls the same "
    "calculator several times. A calculator must give the same fee for the same value every time, the "
    "minimum still applies to an empty portfolio, and nothing you are passed may be modified.",
)
def small_tables_and_repeats(s):
    expect.equal(calculators_from(s, {}, what="build_calculators({})"), {}, what="the calculators for an empty table")
    table = {"Abbey Estate": {"rate": 0.0125, "minimum": 12_000.0}}
    before = copy.deepcopy(table)
    calculators = calculators_from(s, table)
    expect.true(table == before, "`build_calculators` changed the terms table it was given.")
    for _ in range(3):
        fee, what = charge(calculators, "Abbey Estate", 2_000_000.0)
        expect.close(fee, 25_000.0, tol=1e-6, what=what)
    fee, what = charge(calculators, "Abbey Estate", 0.0)
    expect.close(fee, 12_000.0, tol=1e-6, what=what)
    expect.equal(s.call("fee_run", [], calculators), [], what="fee_run([], calculators)")
    result = run_of(s, [{"client": "Abbey Estate", "value": 0.0}], calculators)
    expect.close(result[0]["fee"], 12_000.0, tol=1e-6, what="the fee")
    s.expect_call("management_fee", 0.0, 0.01, returns=0.0, tol=1e-9)
