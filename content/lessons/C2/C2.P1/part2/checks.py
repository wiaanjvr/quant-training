import csv
import math
import shutil
import statistics
from pathlib import Path

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

RATIOS = ["revenue_growth", "gross_margin", "ebitda_margin", "net_margin", "asset_turnover", "equity_multiplier", "roe",
          "roic", "net_debt_to_ebitda", "interest_cover", "fcf_margin", "earnings_cover", "accrual_ratio"]
FIN_BLANK = {"gross_margin", "ebitda_margin", "roic", "net_debt_to_ebitda", "interest_cover", "fcf_margin", "accrual_ratio"}
METRICS = ["net_margin", "roe", "roic", "net_debt_to_ebitda", "fcf_margin", "pe", "pb", "ev_ebitda"]
FILES = ["securities.csv", "prices.csv", "income_statement.csv", "balance_sheet.csv", "cash_flow.csv"]
NAN = math.nan


# ---- an independent reference in plain Python --------------------------------------------------------


def rows(folder, name):
    with open(Path(folder) / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def div(top, bottom):
    if top is None or bottom is None or math.isnan(top) or math.isnan(bottom) or bottom <= 0:
        return NAN
    return top / bottom


def statements(folder="."):
    out = {}
    for key, name in [("inc", "income_statement.csv"), ("bal", "balance_sheet.csv"), ("cf", "cash_flow.csv")]:
        out[key] = {(r["ticker"], int(r["fiscal_year"])): {k: float(v) for k, v in r.items() if k.endswith("_m") or k in ("eps_basic", "dividend_per_share")}
                    for r in rows(folder, name)}
    out["sector"] = {r["ticker"]: r["sector"] for r in rows(folder, "securities.csv")}
    return out


def nopat(i):
    t = i["tax_expense_m"] / i["pre_tax_income_m"] if i["pre_tax_income_m"] > 0 else 0.0
    return i["operating_profit_m"] * (1 - t)


def reference_ratios(ticker, data):
    years = sorted(y for t, y in data["inc"] if t == ticker)
    fin = data["sector"][ticker] == "Financials"
    out = {}
    for y in years:
        i, b, c = data["inc"][(ticker, y)], data["bal"][(ticker, y)], data["cf"][(ticker, y)]
        prev_i, prev_b = data["inc"].get((ticker, y - 1)), data["bal"].get((ticker, y - 1))
        net_debt = b["short_term_debt_m"] + b["long_term_debt_m"] - b["cash_m"]
        row = {
            "revenue_growth": i["revenue_m"] / prev_i["revenue_m"] - 1 if prev_i else NAN,
            "gross_margin": div(i["gross_profit_m"], i["revenue_m"]),
            "ebitda_margin": div(i["ebitda_m"], i["revenue_m"]),
            "net_margin": div(i["net_income_m"], i["revenue_m"]),
            "asset_turnover": div(i["revenue_m"], b["total_assets_m"]),
            "equity_multiplier": div(b["total_assets_m"], b["total_equity_m"]),
            "roe": div(i["net_income_m"], b["total_equity_m"]),
            "roic": div(nopat(i), b["total_equity_m"] + net_debt),
            "net_debt_to_ebitda": div(net_debt, i["ebitda_m"]),
            "interest_cover": div(i["operating_profit_m"], i["interest_expense_m"]),
            "fcf_margin": div(c["free_cash_flow_m"], i["revenue_m"]),
            "earnings_cover": div(i["eps_basic"], i["dividend_per_share"]),
            "accrual_ratio": div(i["net_income_m"] - c["cash_from_operations_m"], (b["total_assets_m"] + prev_b["total_assets_m"]) / 2) if prev_b else NAN,
        }
        if fin:
            row.update({k: NAN for k in FIN_BLANK})
        out[y] = row
    return out


def known_year(iso):
    y, m, d = (int(p) for p in iso[:10].split("-"))
    return y - 1 if (m, d) >= (3, 1) else y - 2


def reference_peers(ticker, folder="."):
    data = statements(folder)
    prices = rows(folder, "prices.csv")
    last = max(r["date"] for r in prices)
    close = {r["ticker"]: float(r["close"]) for r in prices if r["date"] == last}
    year = known_year(last)
    sector = data["sector"][ticker]
    peers = sorted(t for t, s in data["sector"].items() if s == sector)
    table = {}
    for t in peers:
        i, b, c = data["inc"].get((t, year)), data["bal"].get((t, year)), data["cf"].get((t, year))
        if i is None or b is None or c is None or t not in close:
            table[t] = {m: NAN for m in METRICS}
            continue
        mcap = close[t] * b["shares_year_end_m"]
        net_debt = b["short_term_debt_m"] + b["long_term_debt_m"] - b["cash_m"]
        row = {"net_margin": div(i["net_income_m"], i["revenue_m"]), "roe": div(i["net_income_m"], b["total_equity_m"]),
               "roic": div(nopat(i), b["total_equity_m"] + net_debt), "net_debt_to_ebitda": div(net_debt, i["ebitda_m"]),
               "fcf_margin": div(c["free_cash_flow_m"], i["revenue_m"]), "pe": div(mcap, i["net_income_m"]),
               "pb": div(mcap, b["total_equity_m"]), "ev_ebitda": div(mcap + net_debt, i["ebitda_m"])}
        if sector == "Financials":
            row.update(roic=NAN, net_debt_to_ebitda=NAN, fcf_margin=NAN, ev_ebitda=NAN)
        table[t] = row
    out = {}
    for m in METRICS:
        values = [table[t][m] for t in peers if not math.isnan(table[t][m])]
        median = statistics.median(values) if values else NAN
        out[m] = {"company": table[ticker][m], "sector_median": median, "difference": table[ticker][m] - median}
    return out


# ---- helpers -----------------------------------------------------------------------------------------


def same(got, want, label):
    if math.isnan(want):
        expect.true(math.isnan(got), f"`{label}` should be NaN (undefined); it is {got!r}.")
    else:
        expect.close(got, want, tol=1e-9, rel=1e-9, what=label)


def ratios_of(s, ticker):
    company = s.call("load_company", ticker)
    table = s.call("ratios", company)
    what = f"ratios(load_company({ticker!r}))"
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.columns) == RATIOS, f"`{what}` should have the columns {RATIOS}; it has {list(table.columns)}.")
    expect.true(table.index.name == "fiscal_year" and [int(y) for y in table.index] == list(range(2021, 2026)),
                f"`{what}` should be indexed by fiscal_year 2021 to 2025.")
    return table


def compare_ratios(s, ticker, data, columns=RATIOS):
    table = ratios_of(s, ticker)
    expected = reference_ratios(ticker, data)
    for y, row in expected.items():
        for c in columns:
            same(float(table.loc[y, c]), row[c], f"ratios(load_company({ticker!r})).loc[{y}, {c!r}]")
    return table


def peers_of(s, ticker, folder=".", what=None):
    what = what or f"peer_table({ticker!r})"
    table = s.call("peer_table", ticker, folder)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.index) == METRICS and table.index.name == "metric",
                f"`{what}` should be indexed by `metric`: {METRICS}; its index is {list(table.index)} named {table.index.name!r}.")
    expect.true(list(table.columns) == ["company", "sector_median", "difference"],
                f"`{what}` should have the columns ['company', 'sector_median', 'difference']; it has {list(table.columns)}.")
    return table


def compare_peers(s, ticker, folder=".", what=None):
    table = peers_of(s, ticker, folder, what)
    for m, row in reference_peers(ticker, folder).items():
        for c, want in row.items():
            same(float(table.loc[m, c]), want, f"{what or 'peer_table(' + repr(ticker) + ')'}.loc[{m!r}, {c!r}]")


def delivery(name, last_date):
    folder = Path("deliveries") / name
    folder.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        shutil.copy(f, folder / f)
    prices = pd.read_csv(folder / "prices.csv")
    prices[prices["date"] <= last_date].to_csv(folder / "prices.csv", index=False)
    return str(folder)


# ---- checks ------------------------------------------------------------------------------------------


@check("ratios: thirteen ratios for every year of an ordinary company", concept="fin.margins",
       feedback="Each ratio uses the same year's figures, year-end balances, and the definitions in the brief; last "
       "year's revenue and total assets come from the year before.")
def tmh_ratios(s):
    compare_ratios(s, "TMH", statements())


@check("The DuPont product reproduces ROE", concept="fin.roe_dupont",
       feedback="With year-end assets and equity in both, net margin x asset turnover x equity multiplier equals net "
       "income over total equity exactly.")
def dupont(s):
    for ticker in ["TMH", "GRB", "SLH"]:
        table = ratios_of(s, ticker)
        product = table["net_margin"] * table["asset_turnover"] * table["equity_multiplier"]
        expect.true(bool(np.allclose(product, table["roe"], rtol=1e-9, atol=1e-12)),
                    f"For {ticker}, net_margin x asset_turnover x equity_multiplier should equal roe in every year.")


@check("A bank: seven ratios undefined, the rest computed", concept="fin.leverage_ratios",
       feedback="For Financials, gross and EBITDA margins, ROIC, net debt to EBITDA, interest cover, FCF margin and the "
       "accrual ratio rest on lines the template does not have or that mean nothing for a bank: leave them NaN.")
def bank_ratios(s):
    compare_ratios(s, "GRB", statements())


@check("Every company: no infinities, and the template rule for every bank and insurer", category="edge",
       concept="val.multiple_pitfalls",
       feedback="Guard every denominator: a zero or negative one gives NaN. Loss-makers keep defined margins and ROE "
       "(negative ones); negative EBITDA leaves net debt to EBITDA undefined.")
def all_ratios(s):
    data = statements()
    for ticker in sorted(data["sector"]):
        compare_ratios(s, ticker, data)


@check("peer_table: an ordinary company against its sector", concept="val.ev_ebitda",
       feedback="Use the latest close, the latest fiscal year known on its date, and the median of the defined values "
       "across every company in the sector, the company itself included.")
def peers_tmh(s):
    compare_peers(s, "TMH")


@check("peer_table: a loss-maker and a bank", category="edge", concept="val.pe",
       feedback="A loss-maker has no P/E, but its sector still has a median. For Financials, ROIC, net debt to EBITDA, "
       "FCF margin and EV/EBITDA are undefined for every company, so their medians are undefined too.")
def peers_awkward(s):
    compare_peers(s, "TRS")
    compare_peers(s, "GRB")


@check("An unknown ticker raises ValueError, and the company dict is not changed", category="quality",
       concept="se.assertions",
       feedback="Refuse a ticker that is not in securities.csv. Compute ratios on copies; never add columns to the "
       "statements you were given.")
def unknown_and_mutation(s):
    expect.raises(ValueError, s.fn("peer_table"), "ZZZZ", ".", what="peer_table('ZZZZ')")
    s.expect_no_mutation("ratios", s.call("load_company", "HXR"))


@check("Hidden check", hidden=True, category="edge", concept="fin.point_in_time_fundamentals",
       feedback="A hidden price file ends before the latest accounts were published. On that date the latest known "
       "year is the one before, and every metric, the market caps included, must use it.")
def before_publication(s):
    folder = delivery("february", "2026-02-27")
    for ticker in ["TMH", "HXR"]:
        compare_peers(s, ticker, folder, f"peer_table({ticker!r}, hidden_delivery)")


@check("Hidden check", hidden=True, category="edge", concept="fin.point_in_time_fundamentals",
       feedback="A hidden price file ends on the first trading day after a publication date that fell on a weekend; "
       "the newly published year is known on that day.")
def after_publication(s):
    folder = delivery("march", "2025-03-03")
    for ticker in ["SBT", "PNF"]:
        compare_peers(s, ticker, folder, f"peer_table({ticker!r}, hidden_delivery)")
