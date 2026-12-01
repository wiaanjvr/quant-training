import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["dividend_yield", "earnings_cover", "fcf_cover_all_years", "payouts_cover_all_years", "flag"]
NAN = float("nan")


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def price_series():
    return pd.Series({r["ticker"]: float(r["close"]) for r in rows("prices.csv") if r["date"] == "2026-10-30"})


def reference(min_yield, last_year=None, prices=None):
    """Ordered list of (ticker, {column: value}) by plain Python."""
    prices = price_series() if prices is None else prices
    sector = {r["ticker"]: r["sector"] for r in rows("securities.csv")}
    income = [r for r in rows("income_statement.csv") if last_year is None or int(r["fiscal_year"]) <= last_year]
    latest = max(int(r["fiscal_year"]) for r in income)
    totals = {}
    for r in rows("cash_flow.csv"):
        if last_year is not None and int(r["fiscal_year"]) > last_year:
            continue
        t = totals.setdefault(r["ticker"], [0.0, 0.0, 0.0])
        issued = float(r["shares_issued_repurchased_m"])
        t[0] += float(r["free_cash_flow_m"])
        t[1] += -float(r["dividends_paid_m"])
        t[2] += -issued if issued < 0 else 0.0
    out = []
    for r in income:
        if int(r["fiscal_year"]) != latest or sector[r["ticker"]] == "Financials":
            continue
        ticker, dps = r["ticker"], float(r["dividend_per_share"])
        y = dps / float(prices[ticker])
        if y < min_yield:
            continue
        eps = float(r["net_income_m"]) / float(r["shares_weighted_m"])
        fcf, dividends, buy_backs = totals[ticker]
        fcf_cover = fcf / dividends if dividends > 0 else NAN
        payouts_cover = fcf / (dividends + buy_backs) if dividends + buy_backs > 0 else NAN
        if dps == 0:
            flag = "no dividend"
        elif fcf_cover < 1:
            flag = "dividend not covered"
        elif payouts_cover < 1:
            flag = "payouts not covered"
        else:
            flag = "covered"
        out.append((ticker, {"dividend_yield": y, "earnings_cover": eps / dps if dps > 0 else NAN,
                             "fcf_cover_all_years": fcf_cover, "payouts_cover_all_years": payouts_cover, "flag": flag}))
    out.sort(key=lambda item: (-item[1]["dividend_yield"], item[0]))
    return out


def tables(shuffle=False, last_year=None):
    frames = [pd.read_csv(n) for n in ("income_statement.csv", "cash_flow.csv", "securities.csv")]
    if last_year is not None:
        frames[0] = frames[0][frames[0]["fiscal_year"] <= last_year]
        frames[1] = frames[1][frames[1]["fiscal_year"] <= last_year]
    if shuffle:
        frames = [f.sample(frac=1.0, random_state=60 + i) for i, f in enumerate(frames)]
    return frames


def run(s, min_yield, frames=None, prices=None, what=None):
    frames = frames or tables()
    prices = price_series() if prices is None else prices
    what = what or f"income_screen(income, cash_flow, securities, prices, {min_yield})"
    try:
        result = s.fn("income_screen")(*frames, prices, min_yield)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(result.columns)}.")
    return result, what


def same(result, what, want, columns=COLUMNS):
    tickers = [t for t, _ in want]
    got_tickers = [str(t) for t in result.index]
    if got_tickers != tickers:
        missing = [t for t in tickers if t not in got_tickers]
        extra = [t for t in got_tickers if t not in tickers]
        detail = f" Missing: {missing}." if missing else ""
        detail += f" Not expected: {extra}." if extra else ""
        raise CheckFailed(f"`{what}` should list {len(tickers)} companies, highest yield first, starting {tickers[:3]}; it "
                          f"lists {len(got_tickers)}, starting {got_tickers[:3]}.{detail}")
    for ticker, values in want:
        for column in columns:
            got, expected = result.loc[ticker, column], values[column]
            if column == "flag":
                expect.equal(str(got), expected, what=f'{what}.loc["{ticker}", "flag"]')
                continue
            got = float(got)
            if math.isnan(expected):
                if not math.isnan(got):
                    raise CheckFailed(f"`{what}` gives {column} = {got!r} for {ticker}; it should be NaN.")
            elif math.isnan(got) or abs(got - expected) > 1e-9 * max(1.0, abs(expected)):
                raise CheckFailed(f"`{what}` gives {column} = {got!r} for {ticker}; it should be {expected!r}.")


@check("At least 5%: fifteen non-financial companies, highest yield first", concept="fin.dividends",
       feedback="Yield is the latest dividend per share over the price. Leave out Financials, keep yields at or above "
       "the minimum, and sort from the highest yield down, equal yields in ticker order.")
def membership(s):
    result, what = run(s, 0.05)
    same(result, what, reference(0.05), columns=["dividend_yield"])


@check("Earnings cover from the latest year's basic EPS", concept="fin.eps",
       feedback="Basic EPS is net income over the weighted average shares, in the latest fiscal year; earnings cover "
       "divides it by the same year's dividend per share.")
def earnings(s):
    result, what = run(s, 0.05)
    same(result, what, reference(0.05), columns=["earnings_cover"])


@check("Cash covers from the totals of every year", concept="fin.free_cash_flow",
       feedback="Add each company's free cash flow, dividends paid and buy-backs over all the years, then divide the "
       "totals; the average of five yearly covers is a different number. Buy-backs are the negative values of "
       "`shares_issued_repurchased_m`, made positive year by year: a share issue in one year does not cancel a "
       "buy-back in another.")
def cash_covers(s):
    result, what = run(s, 0.05)
    same(result, what, reference(0.05), columns=["fcf_cover_all_years", "payouts_cover_all_years"])


@check("The flags", concept="fin.buybacks",
       feedback="Test in the brief's order: no dividend; free cash flow short of dividends; short of dividends and "
       "buy-backs together; otherwise covered.")
def flags(s):
    result, what = run(s, 0.05)
    same(result, what, reference(0.05), columns=["flag"])


@check("No table passed in is changed", category="quality", concept="ds.pandas_index",
       feedback="Build new tables from the inputs; do not add columns to them or sort them in place.")
def unchanged(s):
    frames = tables()
    prices = price_series()
    before = [f.copy(deep=True) for f in frames] + [prices.copy()]
    run(s, 0.05, frames, prices)
    for name, frame, copy in zip(["income", "cash_flow", "securities", "prices"], frames + [prices], before):
        expect.true(frame.equals(copy), f"`income_screen` changed the `{name}` it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.dividends",
    feedback="A hidden case sets the minimum yield to zero, so companies that pay no dividend appear. Their covers "
    "have nothing to cover (NaN, not infinity or zero) except where buy-backs give the payouts cover a "
    "denominator, and their flag is \"no dividend\".",
)
def zero_minimum(s):
    result, what = run(s, 0.0)
    same(result, what, reference(0.0))


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_index",
    feedback="A hidden case passes every table with its rows shuffled and the prices in a different order, with "
    "prices for tickers that are not in the statements. Line everything up by ticker, never by position.",
)
def shuffled(s):
    prices = price_series()
    prices = pd.concat([prices, pd.Series({"ZZZ": 10.0})]).sample(frac=1.0, random_state=7)
    result, what = run(s, 0.06, tables(shuffle=True), prices, "income_screen(...)")
    same(result, what, reference(0.06))


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.dividends",
    feedback="A hidden case gives statements that end a year earlier. The latest year is whatever the income "
    "statement's latest year is, not 2025, and the cash covers use every year the cash flow statement holds.",
)
def earlier_year(s):
    result, what = run(s, 0.05, tables(last_year=2024), None, "income_screen(...)")
    same(result, what, reference(0.05, last_year=2024))
