import csv
import math
from pathlib import Path

import pandas as pd
from qcheck import CheckFailed, check, expect, short

SCREEN = ["revenue_growth", "ebitda_growth", "operating_profit_growth", "net_income_growth", "eps_growth"]
DOSSIER = ["revenue_growth", "ebitda_growth", "dso", "dpo", "capitalisation_rate", "one_off_gain", "underlying_ebitda",
           "underlying_ebitda_growth", "fcf_conversion", "buybacks"]
NAN = math.nan


# ---- independent references --------------------------------------------------------------------------

def cell_to_thousands(text):
    text = text.strip()
    if text in ("", "-"):
        return 0
    digits = int(text.replace(",", "").replace("(", "").replace(")", ""))
    return -digits if text.startswith("(") else digits


def reference_parse(path, labels):
    """{column: {year: millions}} using integer thousands, so that nothing depends on float parsing."""
    with open(path, newline="", encoding="utf-8") as handle:
        lines = list(csv.reader(handle))
    for i, row in enumerate(lines):
        if len(row) > 2 and row[1] == "Note":
            years = [int(y) for y in row[2:]]
            body = lines[i + 1:]
            break
    out = {}
    for row in body:
        if len(row) > 2 and row[0] in labels:
            column, sign = labels[row[0]]
            out[column] = {y: sign * cell_to_thousands(c) / 1000 for y, c in zip(years, row[2:])}
    return out


def labels_of(s):
    return {"income": s.var("INCOME_LABELS"), "balance": s.var("BALANCE_LABELS"), "cash_flow": s.var("CASH_FLOW_LABELS")}


FILENAMES = {"income": "income_statement.csv", "balance": "balance_sheet.csv", "cash_flow": "cash_flow.csv"}


def statements_of(s, folder="filings", what='load_filings("filings")'):
    st = s.call("load_filings", folder)
    expect.true(isinstance(st, dict) and set(st) >= {"income", "balance", "cash_flow"},
                f"`{what}` should return a dict with 'income', 'balance' and 'cash_flow'; it returned {short(st)}.")
    for key, table in st.items():
        expect.true(isinstance(table, pd.DataFrame) and table.index.name == "fiscal_year",
                    f"`{what}[{key!r}]` should be a DataFrame indexed by fiscal_year.")
    return st


def compare_statements(s, st, folder, what):
    labels = labels_of(s)
    for key, name in FILENAMES.items():
        expected = reference_parse(Path(folder) / name, labels[key])
        table = st[key]
        years = sorted(next(iter(expected.values())))
        expect.true([int(y) for y in table.index] == years, f"`{what}[{key!r}]` should have the years {years}, sorted; it has {list(table.index)}.")
        expect.true(sorted(table.columns) == sorted(expected), f"`{what}[{key!r}]` should have the columns {sorted(expected)}; it has {sorted(table.columns)}.")
        for column, values in expected.items():
            for year, value in values.items():
                got = float(table.loc[year, column])
                if abs(got - value) > 1e-9:
                    raise CheckFailed(f"`{what}[{key!r}].loc[{year}, {column!r}]` should be {value!r}, but it is {got!r}.")


FILING_INCOME = [("Revenue", 1), ("Cost of sales", -1), ("Gross profit", 1), ("Operating expenses", -1),
                 ("Other operating income", 1), ("EBITDA", 1), ("Depreciation and amortisation", -1), ("Impairment", -1),
                 ("Operating profit", 1), ("Finance costs", -1), ("Profit before tax", 1), ("Taxation", -1), ("Profit for the year", 1)]


def write_filing(path, title, lines, years, values):
    """lines: [(label, note)] or headings (label, None); values: {label: [thousands per year in `years` order]}."""
    def show(k):
        return "-" if k == 0 else (f"({abs(k):,})" if k < 0 else f"{k:,}")
    with open(path, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerows([["Corvedale Analytics plc"], [title], ["GBP thousands"], []])
        w.writerow(["", "Note"] + [str(y) for y in years])
        for label, note in lines:
            if note is None:
                w.writerow([label] if label else [])
            else:
                w.writerow([label, note] + [show(k) for k in values[label]])


def invented_filings(folder, years, break_cash=False):
    """A small invented company whose statements articulate (unless asked not to), in another layout."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    n = len(years)
    by_year = {}
    cash = 4_000
    rows = []
    for k, y in enumerate(sorted(years)):
        rev = 50_000 + 4_000 * k
        cogs, opex, ooi = 20_000 + 1_000 * k, 18_000 + 500 * k, (1_500 if k == 1 else 0)
        da, imp, interest = 3_000, (2_000 if k == 2 else 0), 400
        gp = rev - cogs
        ebitda = gp - opex + ooi
        op = ebitda - da - imp
        pbt = op - interest
        tax = pbt // 4 if pbt > 0 else 0
        ni = pbt - tax
        wc = -700 + 100 * k
        cfo = ni + da + imp - ooi + wc
        capex, dev, disp = -3_500, -500 * k, (2_500 if k == 1 else 0)
        cfi = capex + dev + disp
        borrow, buyback, divs = 1_000 - 600 * k, -800, -1_200
        cff = borrow + buyback + divs
        start, end = cash, cash + cfo + cfi + cff
        cash = end
        by_year[y] = dict(rev=rev, cogs=cogs, gp=gp, opex=opex, ooi=ooi, ebitda=ebitda, da=da, imp=imp, op=op, interest=interest,
                          pbt=pbt, tax=tax, ni=ni, wc=wc, cfo=cfo, capex=capex, dev=dev, disp=disp, cfi=cfi, borrow=borrow,
                          buyback=buyback, divs=divs, cff=cff, start=start, end=end + (250 if (break_cash and k == n - 1) else 0), cash=end)
    order = list(years)  # the order the columns are printed in
    inc = {"Revenue": "rev", "Cost of sales": "cogs", "Gross profit": "gp", "Operating expenses": "opex", "Other operating income": "ooi",
           "EBITDA": "ebitda", "Depreciation and amortisation": "da", "Impairment": "imp", "Operating profit": "op",
           "Finance costs": "interest", "Profit before tax": "pbt", "Taxation": "tax", "Profit for the year": "ni"}
    sign = dict(FILING_INCOME)
    values = {label: [sign[label] * by_year[y][key] for y in order] for label, key in inc.items()}
    lines = [(label, "") for label in ["Revenue", "Cost of sales", "Gross profit", "Other operating income", "Operating expenses", "EBITDA",
                                       "Impairment", "Depreciation and amortisation", "Operating profit", "Finance costs",
                                       "Profit before tax", "Taxation", "Profit for the year"]]
    write_filing(folder / "income_statement.csv", "Income statement", lines, order, values)
    # balance sheet: the opening year as well
    first = min(years) - 1
    bal_years = order + [first] if order[0] > order[-1] else [first] + order
    bal = {}
    for y in bal_years:
        c = by_year[y]["cash"] if y in by_year else 4_000
        rec, inv, other, ppe, intang, onca = 9_000, 2_000, 1_000, 30_000, 8_000, 3_000
        tca = c + rec + inv + other
        ta = tca + ppe + intang + onca
        pay, std, ocl, ltd, oncl = 6_000, 2_000, 3_000, 15_000, 4_000
        tcl = pay + std + ocl
        tl = tcl + ltd + oncl
        sc = 10_000
        re = ta - tl - sc
        bal[y] = {"Cash and cash equivalents": c, "Trade receivables": rec, "Inventories": inv,
                  "Prepayments and other current assets": other, "Total current assets": tca,
                  "Property, plant and equipment": ppe, "Intangible assets": intang, "Other non-current assets": onca,
                  "Total assets": ta, "Trade and other payables": pay, "Borrowings due within one year": std,
                  "Other current liabilities": ocl, "Total current liabilities": tcl, "Borrowings due after one year": ltd,
                  "Other non-current liabilities": oncl, "Total liabilities": tl, "Share capital and premium": sc,
                  "Retained earnings": re, "Total equity": ta - tl, "Total liabilities and equity": ta}
    labels = list(bal[bal_years[0]])
    lines = [("Assets", None)] + [(l, "") for l in labels[:9]] + [("", None), ("Liabilities", None)] + [(l, "") for l in labels[9:16]] + [("Equity", None)] + [(l, "") for l in labels[16:]]
    write_filing(folder / "balance_sheet.csv", "Balance sheet", lines, bal_years, {l: [bal[y][l] for y in bal_years] for l in labels})
    cfl = {"Profit for the year": "ni", "Depreciation and amortisation": "da", "Impairment": "imp", "Other non-cash items": None,
           "Movement in working capital": "wc", "Net cash from operating activities": "cfo",
           "Purchase of property, plant and equipment": "capex", "Capitalised development costs": "dev", "Acquisitions": None,
           "Proceeds from disposals": "disp", "Net cash from investing activities": "cfi", "Net borrowing": "borrow",
           "Purchase of own shares": "buyback", "Dividends paid": "divs", "Net cash from financing activities": "cff",
           "Net increase in cash": None, "Cash at the beginning of the year": "start", "Cash at the end of the year": "end"}
    values = {}
    for label, key in cfl.items():
        if label == "Other non-cash items":
            values[label] = [-by_year[y]["ooi"] for y in order]
        elif label == "Net increase in cash":
            values[label] = [by_year[y]["cfo"] + by_year[y]["cfi"] + by_year[y]["cff"] for y in order]
        elif key is None:
            values[label] = [0 for y in order]
        else:
            values[label] = [by_year[y][key] for y in order]
    lines = [("Cash flows from operating activities", None)] + [(l, "") for l in list(cfl)[:6]] + [("", None)] + [(l, "") for l in list(cfl)[6:]]
    write_filing(folder / "cash_flow.csv", "Cash flow statement", lines, order, values)
    return str(folder)




def known_year(iso):
    y, m, d = (int(p) for p in iso.split("-"))
    return y - 1 if (m, d) >= (3, 1) else y - 2


def reference_screen(as_of, sector="Technology"):
    with open("income_statement.csv", encoding="utf-8", newline="") as handle:
        inc = {(r["ticker"], int(r["fiscal_year"])): r for r in csv.DictReader(handle)}
    with open("securities.csv", encoding="utf-8", newline="") as handle:
        tickers = sorted(r["ticker"] for r in csv.DictReader(handle) if r["sector"] == sector)
    year = known_year(as_of)
    out = {}
    for t in tickers:
        now, before = inc[(t, year)], inc[(t, year - 1)]
        row = {}
        for name, col in [("revenue_growth", "revenue_m"), ("ebitda_growth", "ebitda_m"), ("operating_profit_growth", "operating_profit_m"),
                          ("net_income_growth", "net_income_m")]:
            a, b = float(now[col]), float(before[col])
            row[name] = a / b - 1 if b > 0 else NAN
        a = float(now["net_income_m"]) / float(now["shares_weighted_m"])
        b = float(before["net_income_m"]) / float(before["shares_weighted_m"])
        row["eps_growth"] = a / b - 1 if b > 0 else NAN
        out[t] = row
    return out


def reference_dossier(folder, labels):
    inc = reference_parse(Path(folder) / "income_statement.csv", labels["income"])
    bal = reference_parse(Path(folder) / "balance_sheet.csv", labels["balance"])
    cf = reference_parse(Path(folder) / "cash_flow.csv", labels["cash_flow"])
    years = sorted(inc["revenue_m"])
    out = {}
    for k, y in enumerate(years):
        cap = -cf["capitalised_development_m"][y]
        und = inc["ebitda_m"][y] - inc["other_operating_income_m"][y] - cap
        prev = years[k - 1] if k else None
        und_prev = (inc["ebitda_m"][prev] - inc["other_operating_income_m"][prev] + cf["capitalised_development_m"][prev]) if prev else NAN
        out[y] = {
            "revenue_growth": inc["revenue_m"][y] / inc["revenue_m"][prev] - 1 if prev else NAN,
            "ebitda_growth": inc["ebitda_m"][y] / inc["ebitda_m"][prev] - 1 if prev else NAN,
            "dso": bal["receivables_m"][y] * 365 / inc["revenue_m"][y],
            "dpo": bal["payables_m"][y] * 365 / inc["cost_of_sales_m"][y],
            "capitalisation_rate": cap / (inc["operating_expenses_m"][y] + cap),
            "one_off_gain": inc["other_operating_income_m"][y],
            "underlying_ebitda": und,
            "underlying_ebitda_growth": und / und_prev - 1 if prev and und_prev > 0 else NAN,
            "fcf_conversion": (cf["cash_from_operations_m"][y] + cf["capital_expenditure_m"][y] + cf["capitalised_development_m"][y]) / inc["net_income_m"][y],
            "buybacks": -cf["shares_issued_repurchased_m"][y],
        }
    return out


def labels_of(s):
    return {"income": s.var("INCOME_LABELS"), "balance": s.var("BALANCE_LABELS"), "cash_flow": s.var("CASH_FLOW_LABELS")}


# ---- helpers -----------------------------------------------------------------------------------------


def same(got, want, label):
    if math.isnan(want):
        expect.true(math.isnan(got), f"`{label}` should be NaN (undefined); it is {got!r}.")
    else:
        expect.close(got, want, tol=1e-9, rel=1e-9, what=label)


def screen_of(s, as_of, sector="Technology"):
    what = f"headline_screen(income, securities, {as_of!r}" + (f", sector={sector!r})" if sector != "Technology" else ")")
    table = s.call("headline_screen", pd.read_csv("income_statement.csv"), pd.read_csv("securities.csv"), as_of, sector=sector)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(sorted(table.columns) == sorted(SCREEN), f"`{what}` should have the columns {SCREEN}; it has {list(table.columns)}.")
    expected = reference_screen(as_of, sector)
    expect.true([str(t) for t in table.index] == sorted(expected), f"`{what}` should have one row per company in the sector, sorted; it has {list(table.index)}.")
    for t, row in expected.items():
        for c, want in row.items():
            same(float(table.loc[t, c]), want, f"{what}.loc[{t!r}, {c!r}]")
    return table


def dossier_of(s, folder="filings", what='dossier(load_filings("filings"))'):
    table = s.call("dossier", s.call("load_filings", folder))
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(sorted(table.columns) == sorted(DOSSIER), f"`{what}` should have the columns {DOSSIER}; it has {list(table.columns)}.")
    expected = reference_dossier(folder, labels_of(s))
    expect.true([int(y) for y in table.index] == sorted(expected), f"`{what}` should be indexed by the fiscal years {sorted(expected)}.")
    return table, expected


def compare_dossier(table, expected, columns, what):
    for y, row in expected.items():
        for c in columns:
            same(float(table.loc[y, c]), row[c], f"{what}.loc[{y}, {c!r}]")


# ---- checks ------------------------------------------------------------------------------------------


@check("The committee's screen on 12 March 2026", concept="fin.point_in_time_fundamentals",
       feedback="On 12 March 2026 the FY2025 accounts are published, so growth runs from FY2024 to FY2025. EPS growth uses "
       "net income over weighted shares, unrounded; growth from a non-positive figure is undefined.")
def screen_march(s):
    table = screen_of(s, "2026-03-12")
    for c in ["ebitda_growth", "operating_profit_growth", "net_income_growth", "eps_growth"]:
        expect.true(table[c].idxmax() == "BWS", f"On FY2025 figures Brightwater should lead the sector on {c}.")
    expect.true(table["revenue_growth"].rank(ascending=False)["BWS"] == 5, "Brightwater's revenue growth should rank fifth of six.")


@check("The same screen a fortnight earlier", concept="fin.point_in_time_fundamentals",
       feedback="On 27 February 2026 the FY2025 accounts are not yet published. The screen then showed growth from FY2023 "
       "to FY2024, and nothing from FY2025 may enter it.")
def screen_february(s):
    screen_of(s, "2026-02-27")


@check("The dossier: growth, the one-off gain and underlying EBITDA", concept="fin.one_offs",
       feedback="Underlying EBITDA takes the gain out and treats capitalised development as the cost it would be if "
       "expensed: EBITDA minus other operating income minus capitalised development.")
def dossier_earnings(s):
    table, expected = dossier_of(s)
    compare_dossier(table, expected, ["revenue_growth", "ebitda_growth", "one_off_gain", "underlying_ebitda", "underlying_ebitda_growth"], "dossier")
    expect.true(float(table.loc[2025, "underlying_ebitda_growth"]) < float(table.loc[2025, "revenue_growth"]) < float(table.loc[2025, "ebitda_growth"]),
                "In FY2025 underlying EBITDA should grow more slowly than revenue, and revenue more slowly than headline EBITDA.")


@check("The dossier: working capital and capitalisation", concept="fin.red_flags",
       feedback="DSO is trade receivables x 365 / revenue; DPO is trade and other payables x 365 / cost of sales; the "
       "capitalisation rate is capitalised development over operating expenses plus capitalised development.")
def dossier_balance(s):
    table, expected = dossier_of(s)
    compare_dossier(table, expected, ["dso", "dpo", "capitalisation_rate"], "dossier")


@check("The dossier: cash conversion and buy-backs", concept="fin.buybacks",
       feedback="Free cash flow is operating cash flow plus capital expenditure plus capitalised development, both of "
       "which are negative in the cash flow statement; buy-backs are the cash spent on own shares, as a positive amount.")
def dossier_cash(s):
    table, expected = dossier_of(s)
    compare_dossier(table, expected, ["fcf_conversion", "buybacks"], "dossier")


@check("Hidden check", hidden=True, category="edge", concept="fin.point_in_time_fundamentals",
       feedback="Hidden screens run on other dates and other sectors, including one where a company made a loss in the "
       "earlier year, so that its growth is undefined, and a date on which a new year had just been published.")
def screen_hidden(s):
    screen_of(s, "2025-03-03", sector="Materials")
    screen_of(s, "2024-02-29", sector="Energy")


@check("Hidden check", hidden=True, category="correctness", concept="fin.one_offs",
       feedback="The dossier is run on another company's filings, with its own gain, development spending and buy-backs. "
       "Every column must come from the statements it is given.")
def dossier_hidden(s):
    folder = invented_filings("deliveries/corvedale", [2022, 2023, 2024, 2025])
    table, expected = dossier_of(s, folder, "dossier(load_filings(hidden_folder))")
    compare_dossier(table, expected, DOSSIER, "dossier")
