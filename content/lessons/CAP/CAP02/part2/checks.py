"""CAP02 part 2 checks. Assembled from the author's checks_common.py and checks_part2.py."""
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

# ---- part 2: analytics ------------------------------------------------------------------------------
RATIO_COLUMNS = ["revenue_growth", "gross_margin", "ebitda_margin", "underlying_ebitda_margin", "operating_margin",
                 "underlying_operating_margin", "net_margin", "roe", "roic", "net_debt", "net_debt_to_ebitda",
                 "interest_cover", "fcf_margin", "eps", "underlying_eps", "dps"]
FINANCIALS_UNDEFINED = ["gross_margin", "ebitda_margin", "underlying_ebitda_margin", "operating_margin",
                        "underlying_operating_margin", "roic", "net_debt", "net_debt_to_ebitda", "interest_cover",
                        "fcf_margin"]
PEER_COLUMNS = ["sector", "price_date", "fiscal_year", "close", "market_cap", "net_debt", "enterprise_value", "pe",
                "underlying_pe", "pb", "ev_ebitda"]
VOCABULARY = ["receivables_build", "inventory_build", "payables_stretch", "rising_accruals", "capitalising_more",
              "one_off_gain", "one_off_charge", "restated_down"]
_SECURITIES = pd.read_csv(ROOT / "securities.csv").set_index("ticker")


def _div(top, bottom):
    top, bottom = np.asarray(top, dtype=float), np.asarray(bottom, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(bottom > 0, top / np.where(bottom > 0, bottom, 1.0), np.nan)


def ref_ratios(ticker, folder=".", as_of=None):
    ref = ref_load(ticker, folder, as_of)
    v, years = ref["values"], ref["years"]["income"]

    def col(statement, field):
        return np.array([v[(statement, field, y)] for y in years])

    revenue = col("income", "revenue_m")
    ooi, imp = col("income", "other_operating_income_m"), col("income", "impairment_m")
    u_ebitda = col("income", "ebitda_m") - ooi
    u_op = col("income", "operating_profit_m") + imp - ooi
    u_ni = col("income", "net_income_m") + (imp - ooi) * 0.75
    pre, tax = col("income", "pre_tax_income_m"), col("income", "tax_expense_m")
    rates = [t / p for t, p in zip(tax, pre) if p > 0]
    t_star = float(np.median(rates)) if rates else 0.0
    net_debt = col("balance", "short_term_debt_m") + col("balance", "long_term_debt_m") - col("balance", "cash_m")
    equity = col("balance", "total_equity_m")
    previous = np.concatenate([[np.nan], revenue[:-1]])
    out = {
        "revenue_growth": _div(revenue, previous) - 1,
        "gross_margin": _div(col("income", "gross_profit_m"), revenue),
        "ebitda_margin": _div(col("income", "ebitda_m"), revenue),
        "underlying_ebitda_margin": _div(u_ebitda, revenue),
        "operating_margin": _div(col("income", "operating_profit_m"), revenue),
        "underlying_operating_margin": _div(u_op, revenue),
        "net_margin": _div(col("income", "net_income_m"), revenue),
        "roe": _div(col("income", "net_income_m"), equity),
        "roic": _div(u_op * (1 - t_star), equity + net_debt),
        "net_debt": net_debt,
        "net_debt_to_ebitda": _div(net_debt, u_ebitda),
        "interest_cover": _div(u_op, col("income", "interest_expense_m")),
        "fcf_margin": _div(col("cash_flow", "free_cash_flow_m"), revenue),
        "eps": _div(col("income", "net_income_m"), col("income", "shares_weighted_m")),
        "underlying_eps": _div(u_ni, col("income", "shares_weighted_m")),
        "dps": col("income", "dividend_per_share"),
    }
    table = pd.DataFrame(out, index=pd.Index(years, name="fiscal_year"))
    if _SECURITIES.loc[ticker, "sector"] == "Financials":
        table[FINANCIALS_UNDEFINED] = np.nan
    return table


def ref_peers(folder=".", as_of=None):
    prices = pd.read_csv(Path(folder) / "prices.csv")
    if as_of is not None:
        prices = prices[prices["date"] <= str(as_of)[:10]]
    date = prices["date"].max()
    closes = prices[prices["date"] == date].set_index("ticker")["close"]
    rows = {}
    for ticker in companies_in(folder):
        ref = ref_load(ticker, folder, date)
        v = ref["values"]
        y = max(ref["years"]["income"])
        g = lambda st, f: v[(st, f, y)]  # noqa: E731
        u_ebitda = g("income", "ebitda_m") - g("income", "other_operating_income_m")
        u_ni = g("income", "net_income_m") + (g("income", "impairment_m") - g("income", "other_operating_income_m")) * 0.75
        mcap = float(closes[ticker]) * g("balance", "shares_year_end_m")
        nd = g("balance", "short_term_debt_m") + g("balance", "long_term_debt_m") - g("balance", "cash_m")
        financial = _SECURITIES.loc[ticker, "sector"] == "Financials"
        ev = np.nan if financial else mcap + nd
        rows[ticker] = {"sector": _SECURITIES.loc[ticker, "sector"], "price_date": date, "fiscal_year": y,
                        "close": float(closes[ticker]), "market_cap": mcap, "net_debt": np.nan if financial else nd,
                        "enterprise_value": ev, "pe": float(_div(mcap, g("income", "net_income_m"))),
                        "underlying_pe": float(_div(mcap, u_ni)), "pb": float(_div(mcap, g("balance", "total_equity_m"))),
                        "ev_ebitda": np.nan if financial else float(_div(ev, u_ebitda))}
    return pd.DataFrame.from_dict(rows, orient="index")[PEER_COLUMNS]


def _ratios(s, ticker, folder=".", as_of=None):
    company = player_load(s, ticker, folder, as_of)
    table = s.call("ratios", company)
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`ratios(load_company({ticker!r}))` should return a DataFrame, but it returned {short(table)}.")
    if list(table.columns) != RATIO_COLUMNS:
        raise CheckFailed(f"`ratios(...)` should have exactly the columns {RATIO_COLUMNS}, in order; it has {list(table.columns)}.")
    return table


def _compare_ratios(s, ticker, folder=".", as_of=None):
    mine, expected = _ratios(s, ticker, folder, as_of), ref_ratios(ticker, folder, as_of)
    expect.equal([int(y) for y in mine.index], [int(y) for y in expected.index], what=f"ratios({ticker}).index")
    for column in RATIO_COLUMNS:
        for year in expected.index:
            a, b = mine.loc[year, column], expected.loc[year, column]
            if pd.isna(b):
                if pd.notna(a):
                    raise CheckFailed(f"{ticker} {column} FY{year} should be undefined (NaN), but it is {short(a)}.")
                continue
            if pd.isna(a) or not np.isfinite(float(a)) or abs(float(a) - b) > 1e-6 * max(1.0, abs(b)):
                shown = f"{float(a):.8g}" if pd.notna(a) else "NaN"
                raise CheckFailed(f"{ticker} {column} FY{year} is {shown}; research's definition gives {b:.8g}.")


def _peers(s, folder=".", as_of=None):
    kwargs = {} if as_of is None else {"as_of": as_of}
    table = s.call("peer_table", str(folder), **kwargs)
    if not isinstance(table, pd.DataFrame) or list(table.columns) != PEER_COLUMNS:
        raise CheckFailed(f"`peer_table()` should return a DataFrame with exactly the columns {PEER_COLUMNS}.")
    return table


def _compare_peers(mine, expected):
    expect.equal(sorted(map(str, mine.index)), sorted(expected.index), what="the tickers in peer_table()")
    for ticker in expected.index:
        for column in PEER_COLUMNS:
            a, b = mine.loc[ticker, column], expected.loc[ticker, column]
            if column in ("sector", "price_date"):
                if (str(a)[:10] if column == "price_date" else str(a)) != str(b):
                    raise CheckFailed(f"peer_table: {ticker} {column} is {short(a)}, expected {b}.")
                continue
            if pd.isna(b):
                if pd.notna(a):
                    raise CheckFailed(f"peer_table: {ticker} {column} should be undefined (NaN), but it is {short(a)}.")
                continue
            if pd.isna(a) or abs(float(a) - float(b)) > 1e-6 * max(1.0, abs(float(b))):
                shown = f"{float(a):.8g}" if pd.notna(a) else "NaN"
                raise CheckFailed(f"peer_table: {ticker} {column} is {shown}; research's definition gives {float(b):.8g}.")


def _review(s, ticker, folder=".", as_of=None):
    company = player_load(s, ticker, folder, as_of)
    found = s.call("quality_review", company)
    if not isinstance(found, pd.DataFrame) or list(found.columns)[:3] != ["problem", "fiscal_year", "measure"]:
        raise CheckFailed(f"`quality_review(load_company({ticker!r}))` should return a DataFrame with the columns "
                          f"problem, fiscal_year and measure; it returned {short(found)}.")
    unknown = sorted(set(found["problem"]) - set(VOCABULARY))
    if unknown:
        raise CheckFailed(f"quality_review raised problems outside research's vocabulary: {unknown}.")
    if found["measure"].isna().any():
        raise CheckFailed(f"{ticker}: every problem needs a `measure`, the number that shows it.")
    return {(str(r.problem), int(r.fiscal_year)) for r in found.itertuples()}


@check("Brightwater's ratios follow research's definitions", category="numerical", concept="fin.margins",
       feedback="Each ratio is defined once in the brief. Balances are year-end; underlying figures take the one-off "
                "items out; the tax rate for ROIC is the normalised rate, not the year's.")
def brightwater_ratios(s):
    _compare_ratios(s, "BWS")
    company = player_load(s, "TMH")
    s.expect_no_mutation("ratios", company)


@check("One-off items are taken out of the underlying figures", concept="fin.one_offs",
       feedback="Underlying EBITDA removes other operating income; underlying operating profit also adds back "
                "impairment; underlying net income adjusts net income by the same items after 25% tax.")
def one_offs(s):
    sbt = _ratios(s, "SBT")
    expect.true(sbt.loc[2025, "eps"] < 0 < sbt.loc[2025, "underlying_eps"],
                "Sable's FY2025 loss comes from a write-down: its reported EPS should be negative and its underlying "
                f"EPS positive. You have {short(sbt.loc[2025, 'eps'])} and {short(sbt.loc[2025, 'underlying_eps'])}.")
    _compare_ratios(s, "SBT")
    _compare_ratios(s, "HXR")
    bws = _ratios(s, "BWS")
    expect.close(bws.loc[2025, "underlying_ebitda_margin"], (106.86 - 6.60) / 313.23, kind="closed_form",
                 what="BWS underlying_ebitda_margin FY2025 (without the Ledgerline gain)")


@check("Net cash is negative net debt, and makes enterprise value smaller", concept="fin.net_debt",
       feedback="Net debt is borrowings less cash; a company with more cash than debt has negative net debt, and its "
                "enterprise value is less than its market capitalisation.")
def net_cash(s):
    bws = _ratios(s, "BWS")
    expect.close(bws.loc[2025, "net_debt"], 9.23 + 28.49 - 143.87, kind="money", what="BWS net_debt FY2025")
    expect.close(bws.loc[2025, "net_debt_to_ebitda"], (9.23 + 28.49 - 143.87) / (106.86 - 6.60), kind="closed_form",
                 what="BWS net_debt_to_ebitda FY2025 (negative: net cash)")
    peers = _peers(s)
    row = peers.loc["BWS"]
    expect.true(row["enterprise_value"] < row["market_cap"],
                "Brightwater holds net cash, so its enterprise value should be below its market capitalisation.")


@check("Every company's multiples on the latest close, from the accounts known that day", category="numerical",
       concept="val.ev_ebitda",
       feedback="Market capitalisation is the close times year-end shares; enterprise value adds net debt; each multiple "
                "is undefined when its denominator is not positive, and the EV-based ones for Financials.")
def peer_values(s):
    _compare_peers(_peers(s), ref_peers())


@check("Losses leave earnings multiples undefined, never negative", category="edge", concept="val.multiple_pitfalls",
       feedback="A P/E on a loss is not a cheap price: it is undefined. The same holds for any ratio on a negative "
                "EBITDA or negative equity.")
def negative_earnings(s):
    peers = _peers(s)
    for ticker in ["HLD", "ELB"]:
        for column in ["pe", "underlying_pe", "ev_ebitda"]:
            expect.true(pd.isna(peers.loc[ticker, column]),
                        f"{ticker} lost money and its EBITDA is negative: its {column} should be NaN, not {short(peers.loc[ticker, column])}.")
    expect.true(pd.isna(peers.loc["LDR", "pe"]) and pd.notna(peers.loc["LDR", "ev_ebitda"]),
                "Lindisfarne made a net loss on a positive EBITDA: its P/E is undefined, its EV/EBITDA is not.")
    _compare_ratios(s, "HLD")
    _compare_ratios(s, "ELB")


@check("Banks and insurers: what the template makes meaningless is left undefined", hidden=True, category="edge",
       concept="val.multiple_pitfalls",
       feedback="For Financials, every measure resting on cost of sales, EBITDA, operating profit before interest, "
                "debt or free cash flow is undefined; net margin, ROE, P/E and P/B remain.")
def financials(s):
    for ticker in ["GRB", "IRA"]:
        _compare_ratios(s, ticker)
    peers = _peers(s)
    for ticker in ["GRB", "IRA", "KSC", "THB"]:
        expect.true(pd.isna(peers.loc[ticker, "enterprise_value"]) and pd.notna(peers.loc[ticker, "pb"]),
                    f"{ticker}: enterprise value should be undefined for a bank or insurer, and P/B defined.")


@check("Every company's ratios", hidden=True, category="numerical", concept="fin.roic",
       feedback="Check the companies that are unusual: net cash, losses, write-downs, restated years and figures "
                "corrected for their sign.")
def every_company(s):
    for ticker in companies_in():
        _compare_ratios(s, ticker)


@check("Multiples on a past date use the accounts and the price known then", hidden=True, category="edge",
       concept="fin.point_in_time_fundamentals",
       feedback="On a date before 1 March 2026 the latest accounts are FY2024, as first published; a restatement "
                "printed later cannot be known yet.")
def peers_point_in_time(s):
    mine = _peers(s, ".", "2026-02-20")
    expect.true(set(int(x) for x in mine["fiscal_year"]) == {2024}, "On 20 February 2026 every company's latest known year is FY2024.")
    _compare_peers(mine, ref_peers(".", "2026-02-20"))


@check("Every planted earnings-quality problem is found", concept="fin.red_flags",
       feedback="Each problem compares the latest year with the company's own history, or reads the issues the loader "
                "reported. A threshold must be low enough to see a real problem and high enough to ignore noise.")
def planted_found(s):
    plan = manifest()["earnings_quality"]["planted_latest"]
    missed = []
    for ticker in sorted({p["ticker"] for p in plan}):
        found = _review(s, ticker)
        for p in plan:
            if p["ticker"] == ticker and (p["problem"], p["fiscal_year"]) not in found:
                missed.append(f"{ticker} {p['problem']} FY{p['fiscal_year']}")
    expect.true(not missed, f"quality_review missed {len(missed)} planted problem(s): {', '.join(missed)}.")


@check("No flood of false alarms across the forty", concept="fin.red_flags",
       feedback="Most companies in the delivery have no problem at all. A flag raised on noise teaches the committee "
                "to ignore flags, and a restatement that moves no profit is not a quality problem.")
def no_flood(s):
    eq = manifest()["earnings_quality"]
    planted = {(p["ticker"], p["problem"]) for p in eq["planted_latest"]}
    unassessed = {(p["ticker"], p["problem"]) for p in eq["unassessed_latest"]}
    false = []
    for ticker in companies_in():
        for problem, year in _review(s, ticker):
            if (ticker, problem) not in planted | unassessed:
                false.append(f"{ticker} {problem}")
            if _SECURITIES.loc[ticker, "sector"] == "Financials" and problem in VOCABULARY[:4]:
                raise CheckFailed(f"{ticker} is a bank or insurer, which has no trade working capital or meaningful "
                                  f"accruals in the template, but quality_review raised {problem}.")
    for p in eq["not_problems"]:
        expect.true(not any(f == f"{p['ticker']} {p['problem']}" for f in false),
                    f"{p['ticker']} restated figures without changing its profit, but quality_review raised {p['problem']}.")
    expect.true(len(false) <= 2, f"quality_review raised {len(false)} problems research did not plant "
                                 f"(at most 2 allowed): {', '.join(false[:6])}.")


@check("On a past date, problems are found in the figures known then", hidden=True, category="edge",
       concept="fin.point_in_time_fundamentals",
       feedback="Before a restatement, the original figures were all anyone had. Run on them, the review should see "
                "what they showed at the time.")
def quality_point_in_time(s):
    for p in manifest()["earnings_quality"]["planted_as_of_2025_06_30"]:
        found = _review(s, p["ticker"], ".", "2025-06-30")
        expect.true((p["problem"], p["fiscal_year"]) in found,
                    f"On 30 June 2025, {p['ticker']}'s latest accounts showed a problem the review did not raise.")
        expect.true(not any(prob == "restated_down" for prob, _ in found),
                    f"On 30 June 2025 nothing about {p['ticker']} had been restated yet.")


def _plant(rows, chart, edits, labels=None):
    for statement, field, delta in edits:
        rows = add_to(rows, chart, statement, field, 2025, delta, report="FY2025", label=(labels or {}).get(field))
    return rows


@check("Problems planted elsewhere are found, and only those", hidden=True, category="edge", concept="fin.red_flags",
       feedback="The review must work on any company: sales booked but not collected, a one-off gain, a jump in "
                "capitalised spending. Each should raise its own problem and nothing it does not cause.")
def fresh_plants(s):
    def change(folder):
        x = round(9302.26 * 0.08, 2)       # Selkirk: eight per cent of a year's sales booked and never collected
        edit_filing(folder, "SLH", lambda rows, chart: _plant(rows, chart, [
            ("income", "revenue_m", x), ("income", "gross_profit_m", x), ("income", "ebitda_m", x),
            ("income", "operating_profit_m", x), ("income", "pre_tax_income_m", x), ("income", "net_income_m", x),
            ("balance", "receivables_m", x), ("balance", "total_current_assets_m", x), ("balance", "total_assets_m", x),
            ("balance", "retained_earnings_m", x), ("balance", "total_equity_m", x),
            ("balance", "total_liabilities_and_equity_m", x), ("cash_flow", "net_income_m", x),
            ("cash_flow", "change_in_working_capital_m", -x)]))
        g = round(4438.31 * 0.04, 2)       # Stanmore: a gain on a disposal, four per cent of revenue
        edit_filing(folder, "STC", lambda rows, chart: _plant(rows, chart, [
            ("income", "other_operating_income_m", g), ("income", "ebitda_m", g), ("income", "operating_profit_m", g),
            ("income", "pre_tax_income_m", g), ("income", "net_income_m", g), ("cash_flow", "net_income_m", g),
            ("cash_flow", "other_non_cash_m", -g), ("cash_flow", "disposals_m", g), ("cash_flow", "cash_from_investing_m", g),
            ("cash_flow", "net_change_in_cash_m", g), ("cash_flow", "cash_end_m", g), ("balance", "cash_m", g),
            ("balance", "total_current_assets_m", g), ("balance", "total_assets_m", g), ("balance", "retained_earnings_m", g),
            ("balance", "total_equity_m", g), ("balance", "total_liabilities_and_equity_m", g)],
            {"other_operating_income_m": "Other operating income", "other_non_cash_m": "Other non-cash items",
             "disposals_m": "Proceeds from disposals"}))
        c = round(3927.48 * 0.08, 2)       # Amberley: eight per cent of its costs capitalised for the first time
        edit_filing(folder, "AMM", lambda rows, chart: _plant(rows, chart, [
            ("income", "operating_expenses_m", -c), ("income", "ebitda_m", c), ("income", "operating_profit_m", c),
            ("income", "pre_tax_income_m", c), ("income", "net_income_m", c), ("cash_flow", "net_income_m", c),
            ("cash_flow", "cash_from_operations_m", c), ("cash_flow", "capitalised_development_m", -c),
            ("cash_flow", "cash_from_investing_m", -c), ("balance", "intangible_assets_m", c),
            ("balance", "total_assets_m", c), ("balance", "retained_earnings_m", c), ("balance", "total_equity_m", c),
            ("balance", "total_liabilities_and_equity_m", c)],
            {"capitalised_development_m": "Capitalised development costs"}))
    folder = make_variant("plants", change)
    for ticker in ["SLH", "STC", "AMM"]:
        ref = ref_load(ticker, folder)
        if ref["identity"] or ref["sign_errors"]:
            raise CheckFailed(f"(authoring) the planted delivery for {ticker} does not articulate: {ref['identity']}")
    expected = {"SLH": {"receivables_build", "rising_accruals"}, "STC": {"one_off_gain"}, "AMM": {"capitalising_more"}}
    optional = {"STC": {"rising_accruals"}}
    for ticker, wanted in expected.items():
        # what the player's own review already raises on the company as delivered is not caused by the plant
        before = {problem for problem, year in _review(s, ticker) if year == 2025}
        found = {problem for problem, year in _review(s, ticker, folder) if year == 2025}
        missing = wanted - found
        extra = found - wanted - before - optional.get(ticker, set())
        expect.true(not missing, f"A company with a planted problem was reviewed, and {sorted(missing)} was not raised.")
        expect.true(not extra, f"A company with one planted problem was reviewed, and the review also raised {sorted(extra)}, "
                               "which the plant does not cause.")
