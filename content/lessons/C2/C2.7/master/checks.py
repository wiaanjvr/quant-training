import csv
import math
import statistics
from datetime import date

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

MOVER_COLUMNS = ["fiscal_year", "sector", "latest", "baseline", "own_change", "sector_change", "relative_change"]
NAN = math.nan


# ---- an independent reference in plain Python --------------------------------------------------------


def known_year(iso):
    """The firm's rule, on an ISO date string: FY t is known from 1 March of t + 1."""
    year, month, day = (int(part) for part in str(iso)[:10].split("-"))
    return year - 1 if (month, day) >= (3, 1) else year - 2


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def div(top, bottom):
    return top / bottom if bottom > 0 else NAN


def reference_measures(measure):
    bal = {(r["ticker"], int(r["fiscal_year"])): r for r in rows("balance_sheet.csv")}
    out = {}
    for r in rows("income_statement.csv"):
        key = (r["ticker"], int(r["fiscal_year"]))
        b = bal[key]
        revenue = float(r["revenue_m"])
        invested = float(b["total_equity_m"]) + float(b["short_term_debt_m"]) + float(b["long_term_debt_m"]) - float(b["cash_m"])
        pre_tax = float(r["pre_tax_income_m"])
        t = float(r["tax_expense_m"]) / pre_tax if pre_tax > 0 else 0.0
        out[key] = {
            "gross_margin": div(float(r["gross_profit_m"]), revenue),
            "operating_margin": div(float(r["operating_profit_m"]), revenue),
            "net_margin": div(float(r["net_income_m"]), revenue),
            "roic": div(float(r["operating_profit_m"]) * (1 - t), invested),
        }[measure]
    return out


def reference_monitor(as_of, measure="operating_margin"):
    year = known_year(as_of)
    values = {k: v for k, v in reference_measures(measure).items() if k[1] <= year}
    sectors = {r["ticker"]: r["sector"] for r in rows("securities.csv") if r["sector"] not in ("Financials", "Real Estate", "Utilities")}
    table = {}
    for t, sector in sectors.items():
        latest = values.get((t, year), NAN)
        earlier = [v for (tt, y), v in values.items() if tt == t and y < year and not math.isnan(v)]
        baseline = sum(earlier) / len(earlier) if earlier else NAN
        table[t] = {"fiscal_year": year, "sector": sector, "latest": latest, "baseline": baseline, "own_change": latest - baseline}
    for row in table.values():
        peers = [r["own_change"] for r in table.values() if r["sector"] == row["sector"] and not math.isnan(r["own_change"])]
        row["sector_change"] = statistics.median(peers) if peers else NAN
        row["relative_change"] = row["own_change"] - row["sector_change"]
    defined = sorted((t for t in table if not math.isnan(table[t]["relative_change"])), key=lambda t: (-abs(table[t]["relative_change"]), t))
    return defined + sorted(t for t in table if math.isnan(table[t]["relative_change"])), table


def reference_pe(income, balance, prices, ticker):
    """income/balance/prices: lists of dicts with string or number values. Returns [(iso date, pe)] sorted."""
    ni = {int(r["fiscal_year"]): float(r["net_income_m"]) for r in income if r["ticker"] == ticker}
    sh = {int(r["fiscal_year"]): float(r["shares_year_end_m"]) for r in balance if r["ticker"] == ticker}
    out = []
    for r in sorted((r for r in prices if r["ticker"] == ticker), key=lambda r: str(r["date"])[:10]):
        year = known_year(r["date"])
        if year in ni and year in sh and ni[year] > 0:
            out.append((str(r["date"])[:10], float(r["close"]) * sh[year] / ni[year]))
        else:
            out.append((str(r["date"])[:10], NAN))
    return out


# ---- helpers -----------------------------------------------------------------------------------------


def frames():
    income = pd.read_csv("income_statement.csv")
    balance = pd.read_csv("balance_sheet.csv")
    securities = pd.read_csv("securities.csv")
    coverage = securities[~securities["sector"].isin(["Financials", "Real Estate", "Utilities"])]
    return income, balance, coverage


def monitor_of(s, as_of, what, **kwargs):
    income, balance, coverage = frames()
    table = s.call("monitor_as_of", income, balance, coverage, as_of, **kwargs)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.columns) == MOVER_COLUMNS, f"`{what}` should have the columns {MOVER_COLUMNS}; it has {list(table.columns)}.")
    return table


def compare_monitor(table, as_of, what, measure="operating_margin"):
    order, expected = reference_monitor(as_of, measure)
    years = set(int(y) for y in table["fiscal_year"])
    want_year = expected[order[0]]["fiscal_year"]
    expect.true(years == {want_year},
                f"On {as_of} the latest fiscal year known is FY{want_year}, but `{what}` reports fiscal_year {sorted(years)}.")
    got = [str(t) for t in table.index]
    expect.true(sorted(got) == sorted(order), f"`{what}` should have one row per company given; it has {len(got)} rows.")
    for t in order:
        for c in MOVER_COLUMNS[2:]:
            want, value = expected[t][c], float(table.loc[t, c])
            label = f"{what}.loc[{t!r}, {c!r}]"
            if math.isnan(want):
                expect.true(math.isnan(value), f"`{label}` should be NaN; it is {value!r}.")
            else:
                expect.close(value, want, tol=1e-12, rel=1e-9, what=label)
    expect.true(got == order, f"`{what}` should be ordered by the size of the relative change: the first five should be "
                f"{order[:5]}, but they are {got[:5]}.")


def pe_of(s, income, balance, prices, ticker, what):
    series = s.call("pe_as_known", income, balance, prices, ticker)
    expect.true(isinstance(series, pd.Series), f"`{what}` should return a Series; it returned {short(series)}.")
    expect.true(series.name == "pe", f"The Series should be named 'pe'; it is named {series.name!r}.")
    expect.true(isinstance(series.index, pd.DatetimeIndex) and series.index.name == "date",
                f"`{what}` should be indexed by a DatetimeIndex named `date`; its index is {type(series.index).__name__} named {series.index.name!r}.")
    return series


def compare_pe(series, expected, what):
    dates = [d.strftime("%Y-%m-%d") for d in series.index]
    expect.true(dates == [d for d, _ in expected],
                f"`{what}` should have one value per date on which the ticker has a close, sorted; it has {len(dates)} "
                f"(expected {len(expected)}), starting {dates[:2]}.")
    got = series.to_numpy(dtype=float)
    want = np.array([v for _, v in expected], dtype=float)
    bad = ~((np.isnan(got) & np.isnan(want)) | np.isclose(got, want, rtol=1e-9, atol=1e-12))
    if bad.any():
        i = int(np.argmax(bad))
        raise CheckFailed(f"`{what}` on {dates[i]} should be {float(want[i])!r}, but it is {float(got[i])!r}.")


# ---- checks ------------------------------------------------------------------------------------------


@check("The monitor today knows FY2025, with the same figures and order as before", concept="fin.peer_comparison",
       feedback="On 30 October 2026 FY2025 is the latest year known. The rest of the table is the previous challenge's "
       "monitor: own history, sector median change, relative change, ordered by its size.")
def monitor_today(s):
    compare_monitor(monitor_of(s, "2026-10-30", "monitor_as_of(..., '2026-10-30')"), "2026-10-30", "monitor")


@check("On 27 February 2026 the monitor does not know FY2025", concept="fin.point_in_time_fundamentals",
       feedback="FY2025 accounts are published on 1 March 2026. On the Friday before, the latest year known is FY2024, "
       "and FY2025 must play no part at all: not as the latest year, not in the baseline.")
def monitor_before(s):
    compare_monitor(monitor_of(s, "2026-02-27", "monitor_as_of(..., '2026-02-27')"), "2026-02-27", "monitor")


@check("Dates as date objects and Timestamps, and another measure", concept="fin.point_in_time_fundamentals",
       feedback="`pd.Timestamp(as_of)` turns a string, a date or a Timestamp into one type. The measure is a "
       "parameter: ROIC uses the same machinery as the margins.")
def monitor_types(s):
    compare_monitor(monitor_of(s, date(2026, 3, 2), "monitor_as_of(..., date(2026, 3, 2), 'roic')", measure="roic"),
                    "2026-03-02", "monitor", "roic")
    compare_monitor(monitor_of(s, pd.Timestamp("2026-02-27"), "monitor_as_of(..., Timestamp('2026-02-27'))"), "2026-02-27", "monitor")


@check("Tarn Steel's P/E as it was known each day", concept="fin.point_in_time_fundamentals",
       feedback="On each date use the latest fiscal year published by then: its net income and its year-end shares. "
       "The year before 1 March is two years back, not one.")
def pe_trs(s):
    income, balance, prices = pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv"), pd.read_csv("prices.csv")
    series = pe_of(s, income, balance, prices, "TRS", "pe_as_known(income, balance, prices, 'TRS')")
    expected = reference_pe(rows("income_statement.csv"), rows("balance_sheet.csv"), rows("prices.csv"), "TRS")
    compare_pe(series, expected, "pe_as_known(..., 'TRS')")


@check("The step on 1 March 2024, and no P/E while a loss is the latest news", category="edge",
       concept="fin.point_in_time_fundamentals",
       feedback="29 February 2024 still belongs to FY2022; 1 March 2024 brings FY2023. While the latest known year is "
       "a loss, the P/E is undefined.")
def pe_step(s):
    income, balance, prices = pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv"), pd.read_csv("prices.csv", parse_dates=["date"])
    series = pe_of(s, income, balance, prices, "TRS", "pe_as_known(income, balance, prices, 'TRS')")
    expect.close(float(series.loc["2024-02-29"]), 9.60 * 172.2882 / 429.59, rel=1e-9, what="pe.loc['2024-02-29']")
    expect.close(float(series.loc["2024-03-01"]), 9.28 * 162.1273 / 73.96, rel=1e-9, what="pe.loc['2024-03-01']")
    window = series.loc["2025-03-03":"2026-02-27"]
    expect.true(len(window) > 200 and bool(window.isna().all()),
                "From 3 March 2025 to 27 February 2026 the latest known year is FY2024, a loss: every P/E should be NaN.")


@check("The inputs are not changed", category="quality", concept="fin.point_in_time_fundamentals",
       feedback="Work on copies: do not add columns to `prices` or convert its dates in place.")
def no_mutation(s):
    income, balance, prices = pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv"), pd.read_csv("prices.csv")
    s.expect_no_mutation("pe_as_known", income, balance, prices, "TRS")
    s.expect_no_mutation("monitor_as_of", *frames(), "2026-02-27")


@check("Hidden check", hidden=True, category="edge", concept="fin.point_in_time_fundamentals",
       feedback="Hidden dates sit on either side of publication days: the last day of February, a 1 March that falls "
       "on a weekend, and a leap day. On each, only years published on or before that date may be used.")
def monitor_boundaries(s):
    for as_of in ["2025-02-28", "2025-03-01", "2024-02-29", "2023-03-01"]:
        compare_monitor(monitor_of(s, as_of, "monitor_as_of(...) on a hidden date"), as_of, "monitor")


@check("Hidden check", hidden=True, category="edge", concept="fin.point_in_time_fundamentals",
       feedback="A hidden price file is unsorted, holds other tickers, and has dates around several publication days, "
       "including one whose known year is missing from the statements and one whose known year was a loss.")
def pe_invented(s):
    income = [{"ticker": "QQQ", "fiscal_year": y, "net_income_m": v} for y, v in [(2021, 40.0), (2022, -8.0), (2023, 50.0), (2024, 60.0)]]
    income.append({"ticker": "RRR", "fiscal_year": 2023, "net_income_m": 999.0})
    balance = [{"ticker": "QQQ", "fiscal_year": y, "shares_year_end_m": v} for y, v in [(2021, 10.0), (2022, 12.0), (2023, 12.5), (2024, 11.0)]]
    balance.append({"ticker": "RRR", "fiscal_year": 2023, "shares_year_end_m": 1.0})
    days = ["2024-03-01", "2023-02-28", "2027-03-01", "2025-03-03", "2024-02-29", "2023-03-01", "2025-02-28", "2026-02-27", "2026-03-02"]
    prices = [{"date": d, "ticker": "QQQ", "close": 20.0 + i} for i, d in enumerate(days)]
    prices += [{"date": d, "ticker": "RRR", "close": 5.0} for d in days[:4]]
    series = pe_of(s, pd.DataFrame(income), pd.DataFrame(balance), pd.DataFrame(prices), "QQQ", "pe_as_known(...) on a hidden file")
    compare_pe(series, reference_pe(income, balance, prices, "QQQ"), "pe_as_known(...) on a hidden file")


@check("Hidden check", hidden=True, category="correctness", concept="fin.point_in_time_fundamentals",
       feedback="Hidden cases compute the known P/E for other companies across the whole price history, including a "
       "company whose share count changed every year.")
def pe_others(s):
    income, balance, prices = pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv"), pd.read_csv("prices.csv")
    inc_rows, bal_rows, px_rows = rows("income_statement.csv"), rows("balance_sheet.csv"), rows("prices.csv")
    for ticker in ["SBT", "GRB", "HLD"]:
        series = pe_of(s, income, balance, prices, ticker, f"pe_as_known(..., {ticker!r})")
        compare_pe(series, reference_pe(inc_rows, bal_rows, px_rows, ticker), f"pe_as_known(..., {ticker!r})")
