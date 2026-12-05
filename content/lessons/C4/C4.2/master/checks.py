import numpy as np
import pandas as pd

from qcheck import check, expect, short

_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
TARGETS = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
LOCAL = _nav[list(TARGETS.index)].pct_change().iloc[1:]
_rand = 1 / _fx["ZAR"]
CURRENCY = pd.DataFrame({f: (_rand / _rand.shift(1) - 1).reindex(LOCAL.index) for f in TARGETS.index})
ENDS = list(LOCAL.index.to_series().groupby([LOCAL.index.year, LOCAL.index.month]).max())
FIELDS = {"total": "number", "market": "number", "currency": "number",
          "largest": ("MWEI", "HAEF", "SGBE", "KGLD"), "statement": "text"}


def reference(local, currency, targets, dates):
    """Money bookkeeping: each holding's client-currency money, its gains split as they are earned."""
    resets = set(pd.to_datetime(list(dates)))
    start = targets.reindex(local.columns).astype(float)
    money = start.copy()
    market = pd.Series(0.0, index=local.columns)
    fx_part = pd.Series(0.0, index=local.columns)
    for d in local.index:
        r_l, r_c = local.loc[d], currency.loc[d]
        r_b = (1 + r_l) * (1 + r_c) - 1
        market += money * r_l
        fx_part += money * (r_b - r_l)
        money = money * (1 + r_b)
        if d in resets:
            money = start * money.sum()
    return pd.DataFrame({"market": market, "currency": fx_part}), money.sum() - 1


def synthetic(n, seed, currencies):
    """Local returns and currency moves for holdings in the given currencies ('' = the client's own)."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2025-01-01", periods=n)
    cols = [f"H{i}" for i in range(len(currencies))]
    local = pd.DataFrame(rng.normal(0.0004, 0.011, (n, len(cols))) + rng.normal(0, 0.005, (n, 1)), index=dates, columns=cols)
    moves = {c: rng.normal(0.0, 0.006, n) for c in set(currencies) if c}
    currency = pd.DataFrame({col: moves[c] if c else np.zeros(n) for col, c in zip(cols, currencies)}, index=dates)
    return local, currency


def table(s, local, currency, targets, dates, label):
    got = s.call("attribute", local, currency, targets, dates)
    expect.true(isinstance(got, pd.DataFrame) and {"market", "currency"} <= set(got.columns),
                f"`attribute({label})` should return a DataFrame with columns 'market' and 'currency', but it returned "
                f"{short(got)}.")
    expect.true(list(got.index) == list(local.columns),
                f"`attribute({label})` should be indexed by the holdings in column order {list(local.columns)}; it is "
                f"indexed by {list(got.index)}.")
    return got


def agrees(got, ref, label):
    for col in ("market", "currency"):
        expect.seq_close(got[col].to_numpy(dtype=float), list(ref[col]), tol=1e-10, what=f"attribute({label})['{col}']")


@check("The flagship model for a rand client", concept="port.contribution",
       feedback="Convert each day's return to rand by compounding the local return with the dollar's move against the "
       "rand. Drift and rebalance with the rand returns, and split each day's gain (growth so far x weight x rand "
       "return) into the local part and the rest.")
def flagship(s):
    ref, _ = reference(LOCAL, CURRENCY, TARGETS, ENDS)
    agrees(table(s, LOCAL, CURRENCY, TARGETS, ENDS, "local, currency, targets, month_ends"), ref,
           "local, currency, targets, month_ends")


@check("FINDINGS for the Nkosi trust", concept="port.contribution",
       feedback="FINDINGS should carry the flagship's compound rand return, the sums of the two columns, and the fund "
       "whose market and currency parts together contributed most.")
def findings(s):
    found = s.findings(FIELDS)
    ref, total = reference(LOCAL, CURRENCY, TARGETS, ENDS)
    expect.close(found["total"], total, tol=1e-9, what='FINDINGS["total"]')
    expect.close(found["market"], ref["market"].sum(), tol=1e-9, what='FINDINGS["market"]')
    expect.close(found["currency"], ref["currency"].sum(), tol=1e-9, what='FINDINGS["currency"]')
    expect.true(found["largest"] == ref.sum(axis=1).idxmax(),
                'FINDINGS["largest"]: add each fund\'s market and currency parts and take the largest.')


@check("Every table adds up to the compound return", category="numerical", concept="port.contribution",
       feedback="The market and currency parts of every holding, added together, must equal the compound return in the "
       "client's currency: weight each day's gains by the portfolio's growth up to that morning.")
def adds_up(s):
    local, currency = synthetic(200, 20261214, ["EUR", "GBP", "", "EUR"])
    targets = pd.Series({"H0": 0.3, "H1": 0.2, "H2": 0.4, "H3": 0.1})
    dates = local.index[::63]
    got = table(s, local, currency, targets, dates, "local, currency, targets, quarterly")
    _, total = reference(local, currency, targets, dates)
    expect.close(float(got[["market", "currency"]].to_numpy().sum()), total, tol=1e-10, what="the table's sum")


@check("One day: weight times local return, and weight times the rest", category="edge", concept="fin.fx_return",
       feedback="On a single day, a holding's market part is its weight times its local return, and its currency part "
       "is its weight times (client-currency return minus local return), cross term included.")
def one_day(s):
    local, currency = synthetic(1, 20261215, ["EUR", "GBP"])
    targets = pd.Series({"H1": 0.35, "H0": 0.65})
    got = table(s, local, currency, targets, [], "one_day, ..., []")
    w = targets.reindex(local.columns).to_numpy()
    rl, rc = local.iloc[0].to_numpy(), currency.iloc[0].to_numpy()
    expect.seq_close(got["market"].to_numpy(dtype=float), list(w * rl), tol=1e-13, what="attribute(one_day...)['market']")
    expect.seq_close(got["currency"].to_numpy(dtype=float), list(w * ((1 + rl) * (1 + rc) - 1 - rl)), tol=1e-13,
                     what="attribute(one_day...)['currency']")


@check("Inputs are left unchanged", category="quality", concept="port.portfolio_return",
       feedback="Build new arrays and frames; never write into the returns or targets you were given.")
def no_mutation(s):
    s.expect_no_mutation("attribute", LOCAL.copy(), CURRENCY.copy(), TARGETS.copy(), list(ENDS))


@check("Hidden check", hidden=True, category="edge", concept="fin.fx_return",
       feedback="A hidden portfolio holds some assets in the client's own currency. Their currency part must be zero (to "
       "rounding), and the other holdings' figures must still be right.")
def home_currency(s):
    local, currency = synthetic(150, 20261216, ["", "USD", "", "GBP"])
    targets = pd.Series({"H0": 0.4, "H1": 0.3, "H2": 0.2, "H3": 0.1})
    dates = local.index[20::21]
    got = table(s, local, currency, targets, dates, "hidden portfolio")
    ref, _ = reference(local, currency, targets, dates)
    agrees(got, ref, "hidden portfolio")
    expect.true(abs(float(got.loc["H0", "currency"])) < 1e-12 and abs(float(got.loc["H2", "currency"])) < 1e-12,
                "A holding in the client's own currency shows a currency contribution.")


@check("Hidden check", hidden=True, category="edge", concept="port.contribution",
       feedback="In a hidden period the markets do not move at all and only the currencies do. The whole return is then "
       "currency, and the market column must be zero.")
def currency_only(s):
    local, currency = synthetic(80, 20261217, ["EUR", "GBP", "ZAR"])
    local[:] = 0.0
    targets = pd.Series({"H0": 0.5, "H1": 0.3, "H2": 0.2})
    got = table(s, local, currency, targets, local.index[::20], "hidden portfolio")
    ref, total = reference(local, currency, targets, local.index[::20])
    expect.true(float(np.abs(got["market"].to_numpy(dtype=float)).max()) < 1e-12, "With no market moves, the market column should be zero.")
    expect.close(float(got["currency"].sum()), total, tol=1e-10, what="the currency column's sum")


@check("Hidden check", hidden=True, category="correctness", concept="port.weight_drift",
       feedback="A hidden portfolio has holdings in three currencies, one of which falls sharply, and is rebalanced "
       "irregularly. Drift each weight with its client-currency return, not its local return.")
def multi_currency(s):
    local, currency = synthetic(260, 20261218, ["EUR", "GBP", "ZAR", "", "EUR"])
    local.iloc[100, 2] = -0.35
    targets = pd.Series({"H4": 0.1, "H3": 0.3, "H2": 0.2, "H1": 0.15, "H0": 0.25})
    dates = local.index[[30, 31, 120, 200]]
    ref, _ = reference(local, currency, targets, dates)
    agrees(table(s, local, currency, targets, dates, "hidden portfolio"), ref, "hidden portfolio")
