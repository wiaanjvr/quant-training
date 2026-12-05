import numpy as np
import pandas as pd

from qcheck import check, expect, short

ROWS = pd.read_csv("base_snapshot.csv")
FX = pd.read_csv("fx_snapshot.csv")


def local_reference(rows):
    p_weight = rows.groupby("sector", sort=True)["portfolio_weight"].sum()
    b_weight = rows.groupby("sector", sort=True)["benchmark_weight"].sum()
    p_return = rows.assign(value=rows["portfolio_weight"] * rows["portfolio_local_return"]).groupby("sector", sort=True)["value"].sum() / p_weight
    b_return = rows.assign(value=rows["benchmark_weight"] * rows["benchmark_local_return"]).groupby("sector", sort=True)["value"].sum() / b_weight
    total_b = float(b_weight @ b_return)
    return pd.DataFrame(
        {
            "allocation": (p_weight - b_weight) * (b_return - total_b),
            "selection": b_weight * (p_return - b_return),
            "interaction": (p_weight - b_weight) * (p_return - b_return),
        }
    )


def reference(rows, fx):
    rates = fx.set_index("currency")
    fx_return = rates["end_usd_per_unit"] / rates["start_usd_per_unit"] - 1
    p_base = (1 + rows["portfolio_local_return"].to_numpy(float)) * (
        1 + rows["currency"].map(fx_return).to_numpy(float)
    ) - 1
    b_base = (1 + rows["benchmark_local_return"].to_numpy(float)) * (
        1 + rows["currency"].map(fx_return).to_numpy(float)
    ) - 1
    effects = local_reference(rows)
    currency = {}
    for sector in sorted(rows["sector"].unique()):
        ix = (rows["sector"] == sector).to_numpy()
        local_active = np.dot(rows.loc[ix, "portfolio_weight"], rows.loc[ix, "portfolio_local_return"]) - np.dot(
            rows.loc[ix, "benchmark_weight"], rows.loc[ix, "benchmark_local_return"]
        )
        base_active = np.dot(rows.loc[ix, "portfolio_weight"], p_base[ix]) - np.dot(
            rows.loc[ix, "benchmark_weight"], b_base[ix]
        )
        currency[sector] = base_active - local_active
    effects["currency"] = pd.Series(currency)
    return (
        float(np.dot(rows["portfolio_weight"], p_base)),
        float(np.dot(rows["benchmark_weight"], b_base)),
        effects,
        fx_return.sort_index(),
    )


def result(s, rows, fx, label):
    got = s.call("base_attribution", rows, fx)
    required = {"portfolio_return", "benchmark_return", "active_return", "effects", "fx_returns"}
    expect.true(
        isinstance(got, dict) and required <= set(got),
        f"`base_attribution({label})` should return portfolio_return, benchmark_return, active_return, effects and "
        f"fx_returns; it returned {short(got)}.",
    )
    p, b, effects, fx_returns = reference(rows, fx)
    expect.close(got["portfolio_return"], p, kind="closed_form", what=f"base_attribution({label}) portfolio return")
    expect.close(got["benchmark_return"], b, kind="closed_form", what=f"base_attribution({label}) benchmark return")
    expect.close(got["active_return"], p - b, kind="closed_form", what=f"base_attribution({label}) active return")
    got_fx = got["fx_returns"]
    expect.true(isinstance(got_fx, pd.Series) and list(got_fx.index) == list(fx_returns.index),
                f"`base_attribution({label})['fx_returns']` should be a Series indexed by currency in sorted order; "
                f"it is {short(got_fx)}.")
    for currency in fx_returns.index:
        expect.close(float(got_fx.loc[currency]), float(fx_returns.loc[currency]), kind="closed_form",
                     what=f"base_attribution({label}) {currency} FX return")
    got_effects = got["effects"]
    expect.true(
        isinstance(got_effects, pd.DataFrame)
        and list(got_effects.index) == sorted(rows["sector"].unique())
        and list(got_effects.columns) == ["allocation", "selection", "interaction", "currency"],
        f"`base_attribution({label})['effects']` should have every sector and all four effects; it is {short(got_effects)}.",
    )
    for sector in effects.index:
        for column in effects.columns:
            expect.close(float(got_effects.loc[sector, column]), float(effects.loc[sector, column]), kind="closed_form",
                         what=f"base_attribution({label}) {sector} {column}")
    expect.close(float(got_effects.to_numpy(float).sum()), p - b, kind="closed_form",
                 what=f"base_attribution({label}) four effects sum")
    return got


@check("The Marchand quarter in USD", concept="port.brinson_attribution",
       feedback="First reproduce the three local Brinson effects. Then convert each holding by compounding local and FX "
       "returns, and assign the residual of base active less local active to currency.")
def marchands(s):
    got = result(s, ROWS, FX, "base_snapshot, fx_snapshot")
    expect.close(got["portfolio_return"], 0.03212217489859224, kind="closed_form",
                 what="Marchand USD portfolio return")
    expect.close(got["benchmark_return"], 0.02554499681857941, kind="closed_form",
                 what="Marchand USD benchmark return")


@check("The four effects close exactly", concept="port.contribution",
       feedback="The currency line is not an estimate or a rounding plug: by sector it is active base return less active "
       "local return, including the local-by-FX cross term.")
def totals(s):
    got = result(s, ROWS, FX, "base_snapshot, fx_snapshot")
    total = got["effects"].sum()
    expect.close(float(total["allocation"]), 0.0023, tol=1e-12, what="base attribution allocation")
    expect.close(float(total["selection"]), 0.002883333333333, tol=1e-12, what="base attribution selection")
    expect.close(float(total["interaction"]), 0.002516666666667, tol=1e-12, what="base attribution interaction")
    expect.close(float(total["currency"]), -0.00112282191998717, tol=1e-12, what="base attribution currency")


@check("Currency conversion keeps the cross term", category="numerical", concept="fin.fx_return",
       feedback="A base return is (1 + local return)(1 + FX return) - 1. Adding the two returns would omit local times FX.")
def cross_term(s):
    got = result(s, ROWS, FX, "base_snapshot, fx_snapshot")
    gbp = (1.300 / 1.270) - 1
    expect.close(float(got["fx_returns"]["GBP"]), gbp, kind="closed_form", what="GBP FX return")
    bws = 0.04
    expect.close((1 + bws) * (1 + gbp) - 1, bws + gbp + bws * gbp, tol=1e-12,
                 what="BWS base return identity")


@check("USD does not move against USD", category="edge", concept="fin.fx_return",
       feedback="The base currency's FX row is 1 to 1, so its currency return is exactly zero. A changed USD row is invalid "
       "rather than a different base.")
def usd(s):
    got = result(s, ROWS, FX, "base_snapshot, fx_snapshot")
    expect.close(float(got["fx_returns"]["USD"]), 0.0, tol=0, what="USD FX return")
    bad = FX.copy()
    bad.loc[bad["currency"] == "USD", "end_usd_per_unit"] = 1.01
    expect.raises(ValueError, s.fn("base_attribution"), ROWS, bad, what="base_attribution(rows, USD FX that moves)")


@check("Missing and duplicate FX records are refused", category="edge", concept="fin.fx_return",
       feedback="Every currency in the holdings needs exactly one start and end observation. Refuse the data before a "
       "missing value silently becomes a zero or NaN return.")
def missing_fx(s):
    expect.raises(ValueError, s.fn("base_attribution"), ROWS, FX[FX["currency"] != "GBP"],
                  what="base_attribution(rows, fx without GBP)")
    expect.raises(ValueError, s.fn("base_attribution"), ROWS, pd.concat([FX, FX.iloc[[1]]], ignore_index=True),
                  what="base_attribution(rows, fx with duplicate GBP)")


@check("Both tables are left unchanged", category="quality", concept="port.contribution",
       feedback="Make a converted working table from rows; map rates and calculate returns without writing over the files "
       "the caller supplied.")
def no_mutation(s):
    s.expect_no_mutation("base_attribution", ROWS.copy(), FX.copy())


@check("Hidden check", hidden=True, category="edge", concept="fin.fx_return",
       feedback="A hidden single-period table has shuffled rows, reordered currencies and a non-USD base-like cross rate. "
       "The function aligns by currency and sector labels, not row number.")
def hidden_shuffled(s):
    result(
        s,
        ROWS.sample(frac=1, random_state=20261206).reset_index(drop=True),
        FX.sample(frac=1, random_state=20261206).reset_index(drop=True),
        "hidden shuffled tables",
    )


@check("Hidden check", hidden=True, category="numerical", concept="port.portfolio_return",
       feedback="A hidden clean case where the currency falls while local returns rise. Compounding (1 + local)(1 + FX) "
       "may produce a loss even when the local leg is positive; do not use the sum.")
def hidden_cross(s):
    rows = pd.DataFrame(
        [
            ("Equity", "A", "GBP", 0.6, 0.4, 0.03, 0.02),
            ("Equity", "B", "EUR", 0.4, 0.6, 0.05, 0.04),
        ],
        columns=[
            "ticker", "sector", "currency", "portfolio_weight", "benchmark_weight",
            "portfolio_local_return", "benchmark_local_return",
        ],
    )
    fx = pd.DataFrame(
        [("GBP", 1.20, 1.14), ("EUR", 1.08, 0.98), ("USD", 1.0, 1.0)],
        columns=["currency", "start_usd_per_unit", "end_usd_per_unit"],
    )
    result(s, rows, fx, "hidden falling-currency case")
