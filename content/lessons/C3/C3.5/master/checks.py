import pandas as pd

from qcheck import CheckFailed, check, expect

METHODS = ["perpetuity_growth", "exit_multiple", "value_neutral"]
COLUMNS = ["terminal_value", "pv_terminal", "enterprise_value", "terminal_share", "implied_growth", "implied_multiple"]


def bkl_forecast():
    return pd.read_csv("bkl_forecast.csv", index_col="fiscal_year")


def reference(forecast, w, g, m):
    """Independent route: plain loops; the implied growth is found by bisection, not by the rearranged formula."""
    fcff = list(forecast["fcff"])
    n = len(fcff)
    pv = sum(f / (1 + w) ** k for k, f in enumerate(fcff, start=1))
    last, ebitda, nopat = fcff[-1], float(forecast["ebitda"].iloc[-1]), float(forecast["nopat"].iloc[-1])
    tvs = {"perpetuity_growth": last * (1 + g) / (w - g), "exit_multiple": m * ebitda, "value_neutral": nopat * (1 + g) / w}
    out = {}
    for method, tv in tvs.items():
        lo, hi = -0.99, w - 1e-12
        for _ in range(200):
            mid = (lo + hi) / 2
            if last * (1 + mid) / (w - mid) < tv:
                lo = mid
            else:
                hi = mid
        pv_tv = tv / (1 + w) ** n
        out[method] = {"terminal_value": tv, "pv_terminal": pv_tv, "enterprise_value": pv + pv_tv,
                       "terminal_share": pv_tv / (pv + pv_tv), "implied_growth": (lo + hi) / 2, "implied_multiple": tv / ebitda}
    return out


def table_of(s, forecast, w, g, m, what):
    out = s.call("terminal_comparison", forecast, w, g, m)
    if not isinstance(out, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {type(out).__name__}.")
    return out


def compare_row(out, ref, method, what, columns=COLUMNS):
    if method not in out.index:
        raise CheckFailed(f"`{what}` has no row {method!r}.")
    for column in columns:
        if column not in out.columns:
            raise CheckFailed(f"`{what}` has no column {column!r}.")
        if column == "implied_growth":      # may be solved numerically: the rate policy applies
            expect.close(float(out.loc[method, column]), float(ref[method][column]), kind="rate",
                         what=f'{what}.loc["{method}", "{column}"]')
            continue
        expect.close(float(out.loc[method, column]), float(ref[method][column]), rel=1e-8, tol=1e-9,
                     what=f'{what}.loc["{method}", "{column}"]')


BKL_WHAT = "terminal_comparison(forecast, 0.144, 0.05, 10.4)"


@check(
    "Three methods in order, six columns in order",
    concept="val.terminal_sanity",
    feedback="Index the table by method name, in the order the brief gives, with exactly its six columns.",
)
def shape(s):
    out = table_of(s, bkl_forecast(), 0.144, 0.05, 10.4, BKL_WHAT)
    expect.equal(list(out.index), METHODS, what="list(table.index)")
    expect.equal(list(out.columns), COLUMNS, what="list(table.columns)")


@check(
    "BKL: perpetuity growth",
    concept="val.terminal_growth",
    feedback="The final FCFF grown once over WACC minus growth, discounted by the number of forecast years, plus the "
    "present value of the forecast's own FCFF, the first year one year away.",
)
def perpetuity(s):
    ref = reference(bkl_forecast(), 0.144, 0.05, 10.4)
    compare_row(table_of(s, bkl_forecast(), 0.144, 0.05, 10.4, BKL_WHAT), ref, "perpetuity_growth", BKL_WHAT)


@check(
    "BKL: the committee's exit multiple",
    concept="val.exit_multiple",
    feedback="The multiple times the final year's EBITDA is a value at the end of the forecast: discount it by the "
    "length of the forecast, not one year more.",
)
def exit_row(s):
    ref = reference(bkl_forecast(), 0.144, 0.05, 10.4)
    compare_row(table_of(s, bkl_forecast(), 0.144, 0.05, 10.4, BKL_WHAT), ref, "exit_multiple", BKL_WHAT)


@check(
    "BKL: value-neutral growth",
    concept="val.terminal_sanity",
    feedback="When new capital earns exactly the WACC, the terminal value is next year's NOPAT, the final NOPAT grown "
    "once, divided by the WACC: growth adds nothing beyond that first year.",
)
def neutral_row(s):
    ref = reference(bkl_forecast(), 0.144, 0.05, 10.4)
    compare_row(table_of(s, bkl_forecast(), 0.144, 0.05, 10.4, BKL_WHAT), ref, "value_neutral", BKL_WHAT)


@check(
    "The perpetuity row implies its own growth rate",
    category="numerical",
    concept="val.terminal_sanity",
    feedback="Translating the perpetuity terminal value back into growth must return the growth it was built with, "
    "and its implied multiple must be its terminal value over the final EBITDA.",
)
def own_growth(s):
    out = table_of(s, bkl_forecast(), 0.144, 0.05, 10.4, BKL_WHAT)
    expect.close(float(out.loc["perpetuity_growth", "implied_growth"]), 0.05, kind="rate", what='table.loc["perpetuity_growth", "implied_growth"]')


@check(
    "Growth at or above the WACC raises ValueError",
    category="edge",
    concept="val.terminal_growth",
    feedback="With terminal growth at or above the WACC there is no finite perpetuity: refuse before computing.",
)
def guard(s):
    expect.raises(ValueError, s.fn("terminal_comparison"), bkl_forecast(), 0.05, 0.05, 10.4,
                  what="terminal_comparison(forecast, 0.05, 0.05, 10.4)")


@check("The forecast is not changed", category="quality", concept="val.explicit_forecast")
def no_mutation(s):
    s.expect_no_mutation("terminal_comparison", bkl_forecast(), 0.144, 0.05, 10.4)


@check(
    "FINDINGS: the draft's share and growth, and a verdict",
    concept="val.terminal_sanity",
    feedback="Report the exit-multiple row's terminal share and implied growth as your table gives them, and name the "
    "method whose terminal value assumes something the rand economy cannot deliver.",
)
def findings(s):
    found = s.findings({"terminal_share_exit": "number", "implied_growth_exit": "number",
                        "least_defensible": tuple(METHODS), "reason": "text"})
    ref = reference(bkl_forecast(), 0.144, 0.05, 10.4)["exit_multiple"]
    expect.close(found["terminal_share_exit"], ref["terminal_share"], tol=0.0005, what='FINDINGS["terminal_share_exit"]')
    expect.close(found["implied_growth_exit"], ref["implied_growth"], tol=0.0005, what='FINDINGS["implied_growth_exit"]')
    expect.true(found["least_defensible"] == "exit_multiple",
                "`FINDINGS[\"least_defensible\"]`: compare each row's implied growth with what the rand economy can "
                "sustain for ever, about 5% in nominal terms.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.exit_multiple",
    feedback="A hidden case uses a three-year forecast for another company, a different WACC, growth and multiple, "
    "and a forecast table indexed by position with extra columns. Use the final row and the number of rows, and "
    "read only the columns you need.",
)
def hidden_forecast(s):
    forecast = pd.DataFrame({"revenue": [500.0, 530.0, 556.5], "ebitda": [80.0, 86.0, 91.0], "nopat": [45.0, 49.0, 52.0],
                             "fcff": [30.0, 34.0, 38.5], "note": ["a", "b", "c"]})
    ref = reference(forecast, 0.095, 0.03, 8.0)
    out = table_of(s, forecast, 0.095, 0.03, 8.0, "terminal_comparison on a hidden case")
    for method in METHODS:
        compare_row(out, ref, method, "terminal_comparison on a hidden case")
