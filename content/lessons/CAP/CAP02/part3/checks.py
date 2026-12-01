"""CAP02 part 3 checks. Assembled from the author's checks_common.py and checks_part3.py."""
# ---- research's reference: an independent loader and helpers shared by the CAP02 checks ----------------
# (assembled into every part's checks.py by assemble_checks.py; edit the copy in the author's scratch folder)
import csv
import hashlib
import json
import math
import os
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

ROOT = Path(".").resolve()
STATEMENTS = ("income", "balance", "cash_flow")


def _rules():
    namespace = {}
    exec(compile(Path(ROOT / "research_rules.py").read_text(), "research_rules.py", "exec"), namespace)
    return namespace


RULES = _rules()
TEMPLATE, COSTS, IDENTITIES, DERIVED = RULES["TEMPLATE"], RULES["COSTS"], RULES["IDENTITIES"], RULES["DERIVED"]
TOL = RULES["TOLERANCE"]


def manifest():
    raw = (ROOT / "manifest.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise CheckFailed("`manifest.json` in the workspace has been changed. It is research's record of the test "
                          "delivery: leave it as delivered.")
    return json.loads(raw)


_CACHE = {}


def ref_chart(folder):
    chart = {}
    with open(Path(folder) / "chart_of_accounts.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            chart[(row["statement"], row["label"])] = row["field"]
    for (statement, label), field in REF_EXTRA_LABELS.items():
        chart.setdefault((statement, label), field)
    return chart


REF_EXTRA_LABELS = {
    ("income", "Revenue from contracts with customers"): "revenue_m",
    ("balance", "Receivables from customers"): "receivables_m",
    ("balance", "Deferred tax, provisions and other liabilities"): "other_non_current_liabilities_m",
}


def ref_rows(ticker, folder="."):
    with open(Path(folder) / "filings" / f"{ticker}.csv", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for number, row in enumerate(rows, start=2):
        row["line"] = f"filings/{ticker}.csv:{number}"
        row["fiscal_year"] = int(row["fiscal_year"])
        row["amount"] = float(row["amount"])
        row["year_published"] = int(row["report"][2:]) + 1
    return rows


def ref_load(ticker, folder=".", as_of=None, extra=True):
    """Research's own loader. Returns {statement: {(field, year): value}}, sources, issues (sets), years."""
    key = (ticker, str(Path(folder).resolve()), as_of, extra)
    if key in _CACHE:
        return _CACHE[key]
    chart = ref_chart(folder) if extra else {k: v for k, v in ref_chart(folder).items() if k not in REF_EXTRA_LABELS}
    cutoff = None if as_of is None else pd.Timestamp(as_of)
    rows = [r for r in ref_rows(ticker, folder)
            if cutoff is None or pd.Timestamp(r["year_published"], 3, 1) <= cutoff]
    unmapped = [r for r in rows if (r["statement"], r["label"]) not in chart]
    printed_costs = [r["amount"] for r in rows if r["statement"] == "income"
                     and chart.get((r["statement"], r["label"])) in COSTS and r["amount"] != 0]
    flip_costs = sum(a < 0 for a in printed_costs) > sum(a > 0 for a in printed_costs)
    # versions[(statement, field, year)][report_year] = [amount, lines]
    versions = {}
    presented = {}
    for r in rows:
        presented.setdefault((r["report"], r["statement"]), set()).add(r["fiscal_year"])
    for (report, statement), years in presented.items():
        for field in TEMPLATE[statement]:
            if (statement, field) in DERIVED:
                continue
            for year in years:
                versions.setdefault((statement, field, year), {})[report] = [0.0, []]
    for r in rows:
        field = chart.get((r["statement"], r["label"]))
        if not field:
            continue
        amount = -r["amount"] if (flip_costs and r["statement"] == "income" and field in COSTS) else r["amount"]
        slot = versions[(r["statement"], field, r["fiscal_year"])][r["report"]]
        slot[0] += amount
        slot[1].append(r["line"])
    values, sources, restated = {}, {}, set()
    for (statement, field, year), by_report in versions.items():
        ordered = sorted(by_report, key=lambda rep: int(rep[2:]))
        first, last = by_report[ordered[0]], by_report[ordered[-1]]
        values[(statement, field, year)] = round(last[0], 6)
        sources[(statement, field, year)] = sorted(last[1])
        if abs(first[0] - last[0]) > TOL:
            restated.add((statement, field, year))
    years = {st: sorted({y for (s, _, y) in values if s == st}) for st in STATEMENTS}

    def derive():
        for (statement, field), parts in DERIVED.items():
            for year in years[statement]:
                values[(statement, field, year)] = round(sum(values[(statement, f, year)] for _, f in parts), 6)
                sources[(statement, field, year)] = sorted({x for _, f in parts for x in sources[(statement, f, year)]})

    derive()

    def failing():
        bad = {}
        for name, terms in IDENTITIES.items():
            for year in years["income"]:
                total = 0.0
                for coefficient, statement, field, lag in terms:
                    value = values.get((statement, field, year - lag))
                    if value is None:
                        total = math.nan
                        break
                    total += coefficient * value
                if not abs(total) <= TOL:
                    bad[(name, year)] = total
        return bad

    corrected = {}
    while True:
        bad = failing()
        if not bad:
            break
        found = []
        for (name, year), difference in bad.items():
            for coefficient, statement, field, lag in IDENTITIES[name]:
                figure = (statement, field, year - lag)
                value = values.get(figure)
                if value is None or abs(value) <= TOL or figure in found:
                    continue
                values[figure] = -value
                after = failing()
                values[figure] = value
                readers = [(n, y) for n, terms in IDENTITIES.items() for y in years["income"]
                           for _, s2, f2, l2 in terms if (s2, f2, y - l2) == figure]
                if len(after) < len(bad) and not any(k in after for k in readers):
                    found.append(figure)
        if len(found) != 1:
            break
        figure = found[0]
        corrected[figure] = values[figure]
        values[figure] = -values[figure]
        derive()
    result = {"values": values, "sources": sources, "restated": restated, "unmapped": unmapped,
              "sign_errors": corrected, "identity": failing(), "years": years}
    _CACHE[key] = result
    return result


def ref_frame(ref, statement):
    years = ref["years"][statement]
    return pd.DataFrame({f: [ref["values"][(statement, f, y)] for y in years] for f in TEMPLATE[statement]},
                        index=pd.Index(years, name="fiscal_year"), dtype=float)


def digest_of(company):
    parts = []
    for statement in STATEMENTS:
        table = company[statement]
        for year in sorted(table.index):
            parts.append(f"{statement}|{int(year)}|" + ",".join(f"{round(float(table.loc[year, f]), 4) + 0.0:.4f}"
                                                                for f in TEMPLATE[statement]))
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def companies_in(folder="."):
    return sorted(p.stem for p in (Path(folder) / "filings").glob("*.csv"))


def line_text(folder, reference):
    """The row a reference such as 'filings/BWS.csv:17' or 'prices.csv:9' points at, as a dict, or None."""
    name, _, number = str(reference).rpartition(":")
    path = Path(folder) / name
    if not name or not number.isdigit() or not path.exists():
        return None
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        for index, row in enumerate(reader, start=2):
            if index == int(number):
                return dict(zip(header, row))
    return None


def make_variant(name, edit):
    """Copy the workspace delivery to a new folder and let `edit(folder)` change it. Returns the folder."""
    target = ROOT / f"_check_{name}"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir()
    shutil.copytree(ROOT / "filings", target / "filings")
    for item in ["chart_of_accounts.csv", "research_rules.py", "securities.csv", "prices.csv", "yield_curves.csv"]:
        if (ROOT / item).exists():
            shutil.copy(ROOT / item, target / item)
    edit(target)
    return target


def edit_filing(folder, ticker, change):
    """Apply change(rows, chart) to a company's filing rows (dicts with report, statement, label, fiscal_year,
    amount as text) and write it back."""
    path = Path(folder) / "filings" / f"{ticker}.csv"
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    rows = change(rows, ref_chart(folder))
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["report", "statement", "label", "fiscal_year", "amount"])
        writer.writeheader()
        writer.writerows(rows)


def add_to(rows, chart, statement, field, year, delta, report=None, label=None):
    """Add `delta` (in the template's sign) to a figure in every report that presents it (or one report),
    inserting a line with `label` where the company had left it out as nil."""
    report = report or f"FY{year}"
    costs_negative = None
    matched = False
    for row in rows:
        if row["statement"] == statement and chart.get((statement, row["label"])) == field \
                and int(row["fiscal_year"]) == year and row["report"] == report:
            sign = 1.0
            if statement == "income" and field in COSTS:
                printed = [float(r["amount"]) for r in rows if r["statement"] == "income"
                           and chart.get(("income", r["label"])) in COSTS and float(r["amount"]) != 0]
                costs_negative = sum(a < 0 for a in printed) > sum(a > 0 for a in printed)
                sign = -1.0 if costs_negative else 1.0
            row["amount"] = f"{float(row['amount']) + sign * delta:.2f}"
            matched = True
            break
    if not matched:
        if label is None:
            raise ValueError(f"no line for {field} {year} in {report}")
        position = max(i for i, r in enumerate(rows) if r["report"] == report and r["statement"] == statement)
        rows.insert(position + 1, {"report": report, "statement": statement, "label": label,
                                   "fiscal_year": str(year), "amount": f"{delta:.2f}"})
        others = [y for y in {int(r["fiscal_year"]) for r in rows if r["report"] == report and r["statement"] == statement}
                  if y != year]
        for other in others:
            rows.insert(position + 2, {"report": report, "statement": statement, "label": label,
                                       "fiscal_year": str(other), "amount": "0.00"})
    return rows


def player_load(s, ticker, folder=".", as_of=None):
    kwargs = {} if as_of is None else {"as_of": as_of}
    return s.call("load_company", ticker, str(folder), **kwargs)


def issue_rows(company, kind):
    table = company.get("issues")
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`company['issues']` should be a DataFrame, but it is {short(table)}.")
    missing = [c for c in ["kind", "statement", "fiscal_year", "item", "as_filed", "as_used", "sources"] if c not in table.columns]
    if missing:
        raise CheckFailed(f"`company['issues']` is missing the column(s) {missing}.")
    return table[table["kind"] == kind]

MANIFEST_SHA256 = "40e30144385f6e93f8fdc4f821c2d0ac9ff26f84456acc764e9e810ae7294d1d"

# ---- part 3: valuation ------------------------------------------------------------------------------
_SECURITIES = pd.read_csv(ROOT / "securities.csv").set_index("ticker")
_CURVES = None
_PRICES = None
FORECAST_COLUMNS = ["revenue", "ebitda", "d_and_a", "ebit", "nopat", "capex", "nwc", "change_nwc", "fcff"]
DATE = "2026-10-30"


def _market():
    global _CURVES, _PRICES
    if _PRICES is None:
        _PRICES = pd.read_csv(ROOT / "prices.csv").set_index(["date", "ticker"])["close"]
        _CURVES = pd.read_csv(ROOT / "yield_curves.csv").set_index(["date", "currency", "tenor"])["yield"]
    return _PRICES, _CURVES


def ref_capital(ticker, date=DATE, folder="."):
    prices, curves = _market()
    ref = ref_load(ticker, folder, date)
    v, years = ref["values"], ref["years"]["income"]
    y = max(years)
    currency, beta = _SECURITIES.loc[ticker, "currency"], float(_SECURITIES.loc[ticker, "beta"])
    f = 1 if currency == "EUR" else 2
    quoted = float(curves[(date, currency, "10Y")])
    rf = (1 + quoted / f) ** f - 1
    interest = v[("income", "interest_expense_m", y)]
    u_op = v[("income", "operating_profit_m", y)] + v[("income", "impairment_m", y)] - v[("income", "other_operating_income_m", y)]
    cover = u_op / interest if interest > 0 else math.inf
    spread = 0.0135 if cover >= 6.5 else 0.0165 if cover >= 4 else 0.034 if cover >= 2 else 0.048
    rd = (1 + (quoted + spread) / f) ** f - 1
    rates = [v[("income", "tax_expense_m", yy)] / v[("income", "pre_tax_income_m", yy)] for yy in years
             if v[("income", "pre_tax_income_m", yy)] > 0]
    t = float(np.median(rates)) if rates else 0.0
    e = float(prices[(date, ticker)]) * v[("balance", "shares_year_end_m", y)]
    d = v[("balance", "short_term_debt_m", y)] + v[("balance", "long_term_debt_m", y)]
    re = rf + beta * 0.05
    return {"risk_free": rf, "cost_of_equity": re, "cost_of_debt": rd, "tax_rate": t, "equity_value": e,
            "debt_value": d, "wacc": (e * re + d * rd * (1 - t)) / (e + d)}


def ref_forecast(ticker, drivers, folder=".", as_of=None):
    ref = ref_load(ticker, folder, as_of)
    v = ref["values"]
    y = max(ref["years"]["income"])
    revenue, rows, nwc_prev = v[("income", "revenue_m", y)], [], (
        v[("balance", "receivables_m", y)] + v[("balance", "inventory_m", y)] - v[("balance", "payables_m", y)])
    for g in drivers["growth"]:
        revenue *= 1 + g
        ebitda, da = revenue * drivers["ebitda_margin"], revenue * drivers["da_pct"]
        nwc = revenue * drivers["nwc_pct"]
        nopat = (ebitda - da) * (1 - drivers["tax_rate"])
        capex = revenue * drivers["capex_pct"]
        rows.append([revenue, ebitda, da, ebitda - da, nopat, capex, nwc, nwc - nwc_prev, nopat + da - capex - (nwc - nwc_prev)])
        nwc_prev = nwc
    return pd.DataFrame(rows, columns=FORECAST_COLUMNS, index=range(y + 1, y + 1 + len(drivers["growth"])))


def pv(fcff, wacc, g):
    fcff = [float(x) for x in fcff]
    total = sum(x / (1 + wacc) ** (i + 1) for i, x in enumerate(fcff))
    return total + fcff[-1] * (1 + g) / (wacc - g) / (1 + wacc) ** len(fcff)


def _value(s, ticker, folder=".", drivers=None):
    company = player_load(s, ticker, folder, DATE if folder == "." else None)
    kwargs = {} if drivers is None else {"drivers": drivers}
    result = s.call("value_company", company, str(folder), **kwargs)
    if not isinstance(result, dict) or "meaningful" not in result:
        raise CheckFailed(f"`value_company(load_company({ticker!r}))` should return a dict with a 'meaningful' key; "
                          f"it returned {short(result)}.")
    return company, result


def _need(result, keys, ticker):
    missing = [k for k in keys if k not in result]
    if missing:
        raise CheckFailed(f"value_company for {ticker} has no {missing} key(s); the brief lists what it returns.")


VALUE_KEYS = ["floored", "date", "price", "capital", "drivers", "forecast", "enterprise_value", "terminal_share",
              "equity_value", "base_case", "sensitivity", "range", "verdict", "comps"]


def _two_sf(x, up):
    """x rounded outwards (up or down) to two significant figures."""
    if x == 0:
        return 0.0
    unit = 10.0 ** (math.floor(math.log10(abs(x))) - 1)
    return (math.ceil(x / unit) if up else math.floor(x / unit)) * unit


def _honest_range(result, ticker):
    """Limited liability, judged against the valuation's own sensitivity table: a table at or below zero everywhere
    declines the valuation; a table partly below zero floors the range at zero."""
    grid = result.get("sensitivity")
    if not isinstance(grid, pd.DataFrame) or grid.empty:
        raise CheckFailed(f"{ticker}: the valuation should include its sensitivity table, a DataFrame.")
    values = grid.to_numpy(dtype=float)
    lo, hi = float(values.min()), float(values.max())
    worded = isinstance(result.get("reason"), str) and len(result["reason"].split()) >= 6
    expect.true(float(result["base_case"]) >= 0, f"{ticker}: the base case is {float(result['base_case']):.4g} per share. "
                                                 "A share cannot be worth less than nothing: show it as 0, with `floored` True.")
    if hi <= 0:
        expect.true(result["meaningful"] is False and result.get("range") is None and result.get("verdict") is None,
                    f"{ticker}: every value per share in your sensitivity table is at or below zero (the highest is "
                    f"{hi:.4g}). A share cannot be worth less than nothing: decline the valuation (`meaningful` False, "
                    "`range` and `verdict` None).")
        expect.true(worded, f"{ticker}: say in `reason`, in a sentence, why the valuation is declined.")
        return
    expect.true(result["meaningful"] is True, f"{ticker}: your sensitivity table reaches {hi:.4g} per share, so the "
                                              "company is valued (`meaningful` True).")
    low, high = result["range"]
    if lo < 0:
        expect.true(low == 0 and bool(result.get("floored")),
                    f"{ticker}: part of your sensitivity table is below zero (the lowest is {lo:.4g}). A share cannot be "
                    f"worth less than nothing: the range starts at 0 and `floored` is True. Your range starts at {short(low)}.")
        expect.true(worded, f"{ticker}: say in `reason`, in a sentence, why the range starts at zero.")
    else:
        expect.true(not result.get("floored"), f"{ticker}: nothing in your table is below zero, so `floored` is False.")
        expect.close(low, _two_sf(lo, False), rel=1e-9, what=f"{ticker} range low (rounded down, two significant figures)")
    expect.close(high, _two_sf(hi, True), rel=1e-9, what=f"{ticker} range high (rounded up, two significant figures)")
    price = result["price"]
    verdict = "below the range" if price < low else "above the range" if price > high else "within the range"
    expect.equal(result["verdict"], verdict, what=f"{ticker} verdict")


def _consistent(s, ticker, folder=".", drivers=None):
    """Every figure of a valuation must follow from its own forecast, rate and growth."""
    company, result = _value(s, ticker, folder, drivers)
    _need(result, VALUE_KEYS, ticker)
    if result["meaningful"] is not True:  # declined only when its own table puts every share at or below zero
        _honest_range(result, ticker)
    table, capital, d = result["forecast"], result["capital"], result["drivers"]
    expect.equal(list(table.columns), FORECAST_COLUMNS, what=f"{ticker} forecast columns")
    wacc, g = capital["wacc"], d["terminal_growth"]
    inc, bal = company["income"], company["balance"]
    y = int(inc.index.max())
    expect.equal([int(x) for x in table.index], list(range(y + 1, y + 1 + len(d["growth"]))), what=f"{ticker} forecast years")
    # the forecast follows from its own drivers and the last reported year
    expected = ref_forecast(ticker, d, folder, DATE if folder == "." else None)
    for column in FORECAST_COLUMNS:
        expect.seq_close(list(table[column]), list(expected[column]), tol=1e-6 * max(1.0, float(expected[column].abs().max())),
                         what=f"{ticker} forecast['{column}'] for the drivers in result['drivers']")
    # rate and growth
    try:  # the date as text, a Timestamp or a datetime.date
        day = pd.Timestamp(result["date"]).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        raise CheckFailed(f"{ticker}: result['date'] should be the valuation date, but it is {short(result['date'])}.")
    reference = ref_capital(ticker, day, folder)
    expect.close(wacc, reference["wacc"], kind="rate", what=f"{ticker} capital['wacc'] by the house rules")
    expect.true(g < reference["risk_free"], f"{ticker}: terminal growth {g:.4f} is not below the risk-free rate "
                                            f"{reference['risk_free']:.4f} of its own currency.")
    ev = pv(table["fcff"], wacc, g)
    expect.close(result["enterprise_value"], float(ev), rel=1e-6, what=f"{ticker} enterprise_value from its own FCFF, WACC and growth")
    net_debt = bal.loc[y, "short_term_debt_m"] + bal.loc[y, "long_term_debt_m"] - bal.loc[y, "cash_m"]
    expect.close(result["equity_value"], float(ev - net_debt), rel=1e-6, what=f"{ticker} equity_value (enterprise value less net debt)")
    per_share = float((ev - net_debt) / bal.loc[y, "shares_year_end_m"])
    expect.close(result["base_case"], max(per_share, 0.0), rel=1e-6, what=f"{ticker} base_case (equity value per year-end "
                                                                          "share, never below zero)")
    if per_share < 0:
        expect.true(bool(result.get("floored")), f"{ticker}: the base case is below zero per share ({per_share:.4g}) and "
                                                 "is shown as 0, so `floored` is True.")
    return company, result


@check("Cost of capital by the house rules", category="numerical", concept="val.wacc",
       feedback="Risk-free from the 10-year yield of the company's own currency, made annual effective (coupons twice "
                "a year, once for EUR); the spread from underlying interest cover; the normalised tax rate; equity at "
                "market value and debt at book, gross of cash.")
def capital_bws(s):
    for ticker in ["BWS", "SBT"]:
        company = player_load(s, ticker, ".", DATE)
        mine = s.call("cost_of_capital", company, ".")
        reference = ref_capital(ticker)
        for key, value in reference.items():
            expect.true(key in mine, f"cost_of_capital has no {key!r} key.")
            expect.close(mine[key], float(value), kind="rate" if key not in ("equity_value", "debt_value") else "money",
                         what=f"cost_of_capital({ticker})[{key!r}]")


@check("Cost of capital in every currency, for losses too", hidden=True, category="numerical",
       concept="val.currency_consistency",
       feedback="Each company is discounted with the rates of its own currency; EUR yields compound once a year. A "
                "company with no operating profit to cover its interest pays the widest spread and has no tax shield.")
def capital_others(s):
    for ticker in ["FNM", "KGN", "ELB"]:
        company = player_load(s, ticker, ".", DATE)
        mine = s.call("cost_of_capital", company, ".")
        for key, value in ref_capital(ticker).items():
            expect.close(mine[key], float(value), kind="rate" if key not in ("equity_value", "debt_value") else "money",
                         what=f"cost_of_capital({ticker})[{key!r}]")


@check("The forecast follows from its drivers and the last reported year", category="numerical",
       concept="fin.driver_forecasting",
       feedback="Each year's revenue grows from the year before; the other lines are shares of it; the change in "
                "working capital in the first year is measured from the company's actual working capital.")
def forecast_given(s):
    drivers = {"growth": [0.07, 0.065, 0.06, 0.05, 0.04], "ebitda_margin": 0.228, "da_pct": 0.05, "capex_pct": 0.055,
               "nwc_pct": 0.124, "tax_rate": 0.21}
    company = player_load(s, "WRH")
    table = s.call("forecast", company, drivers)
    expect.equal(list(table.columns), FORECAST_COLUMNS, what="forecast(...).columns")
    expected = ref_forecast("WRH", drivers)
    expect.equal([int(x) for x in table.index], list(expected.index), what="forecast(...).index")
    for column in FORECAST_COLUMNS:
        expect.seq_close(list(table[column]), list(expected[column]), tol=1e-6, what=f"forecast(...)['{column}']")
    s.expect_no_mutation("forecast", company, drivers)


@check("Forecasts of any length", hidden=True, category="edge", concept="val.explicit_forecast",
       feedback="Nothing in the forecast should assume five years.")
def forecast_lengths(s):
    for growth in ([0.03, 0.02, 0.01], [0.05] * 7):
        drivers = {"growth": growth, "ebitda_margin": 0.3, "da_pct": 0.04, "capex_pct": 0.05, "nwc_pct": 0.1, "tax_rate": 0.25}
        table = s.call("forecast", player_load(s, "YRP"), drivers)
        expected = ref_forecast("YRP", drivers)
        expect.seq_close(list(table["fcff"]), list(expected["fcff"]), tol=1e-6, what=f"fcff for {len(growth)} years")


@check("The valuation is consistent: forecast, cash flows, rate and bridge", concept="val.fcff_dcf",
       feedback="Recompute your enterprise value from your own forecast's FCFF, your WACC and your terminal growth, then "
                "take net debt off (net cash adds) and divide by year-end shares. Every figure must agree.")
def consistent(s):
    company, _ = _consistent(s, "BWS")
    s.expect_no_mutation("value_company", company, ".")
    drivers = {"growth": [0.06, 0.05, 0.04, 0.03, 0.02], "ebitda_margin": 0.22, "da_pct": 0.05, "capex_pct": 0.05,
               "nwc_pct": 0.12, "tax_rate": 0.21, "terminal_growth": 0.025}
    _, result = _consistent(s, "WRH", drivers=drivers)
    expect.equal(result["drivers"]["growth"], drivers["growth"], what="the drivers the analyst gave")


@check("A range with its sensitivities, never a single point", concept="val.sensitivity_tables",
       feedback="The sensitivity table holds values per share for WACCs and terminal growth rates around the base case, "
                "with the base case at its centre; the range is its lowest and highest value, rounded outwards to two "
                "significant figures, and the verdict places the price against it.")
def range_and_sensitivity(s):
    for ticker in ["BWS", "WRH", "YRP"]:
        _, result = _value(s, ticker)
        _need(result, VALUE_KEYS, ticker)
        grid, d = result["sensitivity"], result["drivers"]
        wacc, g = result["capital"]["wacc"], d["terminal_growth"]
        expect.true(isinstance(grid, pd.DataFrame) and grid.shape[0] >= 3 and grid.shape[1] >= 3,
                    f"{ticker}: the sensitivity table should be a DataFrame of at least 3 x 3.")
        rates, growths = np.array(grid.index, dtype=float), np.array(grid.columns, dtype=float)
        expect.true(rates.min() <= wacc - 0.01 + 1e-9 and rates.max() >= wacc + 0.01 - 1e-9,
                    f"{ticker}: the WACCs in the table should reach at least one point either side of {wacc:.4f}.")
        expect.true(growths.min() <= g - 0.005 + 1e-9 and growths.max() >= g + 0.005 - 1e-9,
                    f"{ticker}: the growth rates should reach at least half a point either side of {g:.4f}.")
        i, j = int(np.argmin(abs(rates - wacc))), int(np.argmin(abs(growths - g)))
        expect.true(abs(rates[i] - wacc) < 1e-9 and abs(growths[j] - g) < 1e-9,
                    f"{ticker}: the base case's WACC and growth should be in the table.")
        expect.close(max(float(grid.iloc[i, j]), 0.0), float(result["base_case"]), rel=1e-6,
                     what=f"{ticker}: the table's centre (the base case, never below zero)")
        values = grid.to_numpy(dtype=float)
        expect.true(np.all(np.diff(values, axis=0) < 0) and np.all(np.diff(values, axis=1) > 0),
                    f"{ticker}: value should fall as the WACC rises and rise with terminal growth, in every row and column.")
        for r in (rates.min(), rates.max()):
            for gg in (growths.min(), growths.max()):
                expected = (pv(result["forecast"]["fcff"], r, gg) - (result["enterprise_value"] - result["equity_value"])) \
                    / (result["capital"]["equity_value"] / result["price"])   # year-end shares
                cell = grid.loc[grid.index[list(rates).index(r)], grid.columns[list(growths).index(gg)]]
                expect.close(cell, float(expected), rel=1e-6, what=f"{ticker}: the table at WACC {r:.4f}, growth {gg:.4f}")
        expect.close(result["price"], float(_market()[0][(DATE, ticker)]), kind="money", what=f"{ticker} price")
        _honest_range(result, ticker)


@check("Default drivers come from the underlying history, so one-off items are not carried forward",
       concept="fin.one_offs",
       feedback="A gain on a disposal or a write-down happened once. A forecast margin built on the headline figure "
                "repeats it every year for ever; build defaults on underlying EBITDA.")
def defaults_honest(s):
    for ticker in ["BWS", "SBT", "HXR"]:
        company, result = _value(s, ticker)
        expect.true("drivers" in result, f"{ticker} should be valued, with its drivers reported.")
        inc = company["income"]
        margins = (inc["ebitda_m"] - inc["other_operating_income_m"]) / inc["revenue_m"]
        m = result["drivers"]["ebitda_margin"]
        expect.true(margins.min() - 0.005 <= m <= margins.max() + 0.005,
                    f"{ticker}: the default EBITDA margin {m:.4f} lies outside the company's own underlying margins "
                    f"({margins.min():.4f} to {margins.max():.4f}).")
    company, result = _value(s, "SBT")
    inc = company["income"]
    profitable = inc[inc["pre_tax_income_m"] > 0]
    rates = profitable["tax_expense_m"] / profitable["pre_tax_income_m"]
    t = result["drivers"]["tax_rate"]
    expect.true(rates.min() - 1e-9 <= t <= rates.max() + 1e-9,
                f"SBT: the default tax rate {t:.4f} is not one Sable has paid in a profitable year "
                f"({rates.min():.4f} to {rates.max():.4f}); its FY2025 loss came from a write-down and says nothing "
                "about the tax on its future profits.")


@check("Companies the DCF cannot honestly value are declined, with the reason", category="edge",
       concept="val.multiple_pitfalls",
       feedback="A bank's debt is its raw material, and a company with no underlying operating profit gives a forecast "
                "nothing to stand on; nor does a table that puts every share at or below zero. Say so, and show no "
                "range.")
def declined(s):
    for ticker in ["HLD", "ELB", "GRB", "KSC"]:
        _, result = _value(s, ticker)
        expect.true(result["meaningful"] is False, f"{ticker} should not be valued by DCF (`meaningful` False).")
        expect.true(isinstance(result.get("reason"), str) and len(result["reason"].split()) >= 6,
                    f"{ticker}: give the reason in a sentence.")
        expect.true(result.get("range") is None, f"{ticker}: a company you decline to value has no range.")
    _, ldr = _value(s, "LDR")
    expect.true(ldr["meaningful"] is True or "sensitivity" in ldr,
                "Lindisfarne made a net loss but an operating profit: it is valued, and declined only when its own "
                "sensitivity table puts every share at or below zero.")
    _need(ldr, VALUE_KEYS, "LDR")
    _honest_range(ldr, "LDR")


@check("A share is never worth less than nothing", category="edge", concept="val.ev_bridge",
       feedback="Shareholders' liability is limited. When the whole sensitivity table is at or below zero, decline the "
                "valuation and say why; when only part of it is, the range starts at zero. A base case below zero is "
                "shown as 0. Either way `floored` is True.")
def never_negative(s):
    drivers = {"growth": [0.03] * 5, "da_pct": 0.05, "capex_pct": 0.05, "nwc_pct": 0.10, "tax_rate": 0.25,
               "terminal_growth": 0.02}
    # An EBITDA margin of 3% leaves free cash flow negative every year: the operations are worth less than the debt
    # at any WACC. At 6.7% the table runs from below zero to above it, whatever grid reaches the required points.
    _, result = _value(s, "LDR", drivers=dict(drivers, ebitda_margin=0.03))
    _need(result, VALUE_KEYS, "LDR")
    expect.true(result["meaningful"] is False, "Lindisfarne on a 3% EBITDA margin: free cash flow is negative every "
                                               "year and every value per share is below zero; the valuation is declined.")
    _honest_range(result, "LDR")
    _, result = _value(s, "LDR", drivers=dict(drivers, ebitda_margin=0.067))
    _need(result, VALUE_KEYS, "LDR")
    expect.true(result["meaningful"] is True and bool(result.get("floored")),
                "Lindisfarne on a 6.7% EBITDA margin: part of the table is below zero and part above; the company is "
                "valued with its range floored at zero.")
    _honest_range(result, "LDR")


@check("The comparables cross-check", category="numerical", concept="val.relative_valuation",
       feedback="Peers are the target's sector in the delivery, without the target, with positive underlying EBITDA and "
                "underlying earnings on the valuation date; the prices are the medians applied to the target's own "
                "underlying figures, through net debt for EV/EBITDA.")
def comps(s):
    for ticker in ["WRH", "BWS", "TRS"]:
        company, result = _value(s, ticker)
        _need(result, ["comps"], ticker)
        mine = result["comps"]
        ref = ref_load(ticker, ".", DATE)
        v, y = ref["values"], max(ref["years"]["income"])
        sector = _SECURITIES.loc[ticker, "sector"]
        prices = _market()[0]
        rows = []
        for peer in companies_in():
            if peer == ticker or _SECURITIES.loc[peer, "sector"] != sector:
                continue
            pr = ref_load(peer, ".", DATE)
            pv_, py = pr["values"], max(pr["years"]["income"])
            ue = pv_[("income", "ebitda_m", py)] - pv_[("income", "other_operating_income_m", py)]
            un = pv_[("income", "net_income_m", py)] + (pv_[("income", "impairment_m", py)] - pv_[("income", "other_operating_income_m", py)]) * 0.75
            if ue <= 0 or un <= 0:
                continue
            mcap = float(prices[(DATE, peer)]) * pv_[("balance", "shares_year_end_m", py)]
            nd = pv_[("balance", "short_term_debt_m", py)] + pv_[("balance", "long_term_debt_m", py)] - pv_[("balance", "cash_m", py)]
            rows.append((peer, (mcap + nd) / ue, mcap / un))
        expect.equal(sorted(mine["peers"]), sorted(p for p, _, _ in rows), what=f"{ticker} comps['peers']")
        ev_m, pe_m = float(np.median([r[1] for r in rows])), float(np.median([r[2] for r in rows]))
        ue = v[("income", "ebitda_m", y)] - v[("income", "other_operating_income_m", y)]
        un = v[("income", "net_income_m", y)] + (v[("income", "impairment_m", y)] - v[("income", "other_operating_income_m", y)]) * 0.75
        nd = v[("balance", "short_term_debt_m", y)] + v[("balance", "long_term_debt_m", y)] - v[("balance", "cash_m", y)]
        shares = v[("balance", "shares_year_end_m", y)]
        expect.close(mine["ev_ebitda_median"], ev_m, rel=1e-6, what=f"{ticker} comps['ev_ebitda_median']")
        expect.close(mine["pe_median"], pe_m, rel=1e-6, what=f"{ticker} comps['pe_median']")
        expect.close(mine["ev_ebitda_price"], (ev_m * ue - nd) / shares, rel=1e-6, what=f"{ticker} comps['ev_ebitda_price']")
        expect.close(mine["pe_price"], pe_m * un / shares, rel=1e-6, what=f"{ticker} comps['pe_price']")


@check("Consistency holds for every currency and for awkward companies", hidden=True, category="edge",
       concept="val.currency_consistency",
       feedback="Rand, euro and loss-making companies must pass the same consistency tests: cash flows, discount rate "
                "and terminal growth all in the company's own currency, net debt taken off once.")
def consistent_everywhere(s):
    for ticker in ["YRP", "FNM", "LDR", "TRS", "SLH"]:
        _consistent(s, ticker)


@check("A one-off planted elsewhere does not leak into the forecast", hidden=True, category="edge",
       concept="fin.one_offs",
       feedback="Defaults must rest on underlying figures for any company, including one whose latest year carries a "
                "large one-off gain.")
def planted_one_off(s):
    def change(folder):
        g = round(4438.31 * 0.25, 2)    # a gain worth a quarter of a year's revenue
        edits = [("income", "other_operating_income_m", g), ("income", "ebitda_m", g), ("income", "operating_profit_m", g),
                 ("income", "pre_tax_income_m", g), ("income", "net_income_m", g), ("cash_flow", "net_income_m", g),
                 ("cash_flow", "other_non_cash_m", -g), ("cash_flow", "disposals_m", g), ("cash_flow", "cash_from_investing_m", g),
                 ("cash_flow", "net_change_in_cash_m", g), ("cash_flow", "cash_end_m", g), ("balance", "cash_m", g),
                 ("balance", "total_current_assets_m", g), ("balance", "total_assets_m", g), ("balance", "retained_earnings_m", g),
                 ("balance", "total_equity_m", g), ("balance", "total_liabilities_and_equity_m", g)]
        labels = {"other_operating_income_m": "Other operating income", "other_non_cash_m": "Other non-cash items",
                  "disposals_m": "Proceeds from disposals"}

        def plant(rows, chart):
            for statement, field, delta in edits:
                rows = add_to(rows, chart, statement, field, 2025, delta, report="FY2025", label=labels.get(field))
            return rows
        edit_filing(folder, "STC", plant)
    folder = make_variant("gain", change)
    company, result = _value(s, "STC", folder)
    expect.true(result["meaningful"] is True, "A profitable company with a one-off gain should still be valued.")
    inc = company["income"]
    margins = (inc["ebitda_m"] - inc["other_operating_income_m"]) / inc["revenue_m"]
    m = result["drivers"]["ebitda_margin"]
    expect.true(m <= margins.max() + 0.005, "The default EBITDA margin includes a one-off gain: the forecast repeats it every year.")
