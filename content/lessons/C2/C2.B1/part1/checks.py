import csv
import math
from pathlib import Path

import pandas as pd
from qcheck import CheckFailed, check, expect, short

IDENTITIES = ["ebitda", "balance_sheet", "operating_cash_flow", "net_income_tie", "cash_roll", "cash_tie", "opening_cash"]


# ---- an independent reference parser (the csv module and integer arithmetic) ---------------------------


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


def verify_of(s, st, what):
    out = s.call("verify", st)
    expect.true(isinstance(out, list), f"`{what}` should return a list of strings; it returned {short(out)}.")
    return [str(x) for x in out]


# ---- checks ------------------------------------------------------------------------------------------


@check("The figures are in millions", concept="ds.data_cleaning",
       feedback="The filing prints thousands of pounds; the firm's statements are in millions. Revenue of a mid-sized "
       "software company is a few hundred million.")
def units(s):
    st = statements_of(s)
    expect.close(float(st["income"]["revenue_m"].max()), 313.23, tol=1e-9, what='load_filings("filings")["income"]["revenue_m"].max()')


@check("The years line up with their figures", concept="se.debugging",
       feedback="The header lists the years in the order the figures are printed. Whatever you do to the years must keep "
       "each year next to its own column of figures.")
def years(s):
    st = statements_of(s)
    revenue = st["income"]["revenue_m"]
    expect.true([int(y) for y in revenue.index] == [2021, 2022, 2023, 2024, 2025], f"The income statement should run from FY2021 to FY2025; it has {list(revenue.index)}.")
    expect.true(float(revenue.loc[2025]) > float(revenue.loc[2021]),
                f"Brightwater grew: FY2025 revenue should exceed FY2021's, but the parser gives {float(revenue.loc[2025])!r} against {float(revenue.loc[2021])!r}.")


@check("Brackets are negatives: costs positive, outflows negative", concept="ds.data_cleaning",
       feedback="A figure printed in brackets is negative. Costs are printed in brackets and the label tables flip them "
       "to positive amounts; cash outflows are printed in brackets and stay negative.")
def signs(s):
    st = statements_of(s)
    expect.true(bool((st["income"]["cost_of_sales_m"] > 0).all()), "Cost of sales should be positive in every year.")
    expect.true(bool((st["cash_flow"]["capital_expenditure_m"] < 0).all()), "Capital expenditure should be negative (an outflow) in every year.")


@check("Every figure exact to the thousand", concept="ds.data_cleaning",
       feedback="Each figure is the filing's number of thousands, negated if in brackets, times the label's sign, divided "
       "by 1,000. Section headings and blank rows have no figures.")
def exact(s):
    compare_statements(s, statements_of(s), "filings", 'load_filings("filings")')


@check("verify: Brightwater's filings articulate", concept="se.assertions",
       feedback="Every identity holds in the parsed filings, so `verify` should return an empty list. If it does not, one "
       "identity reads the wrong line, statement or year.")
def articulates(s):
    failures = verify_of(s, statements_of(s), 'verify(load_filings("filings"))')
    expect.true(failures == [], f"`verify(load_filings(\"filings\"))` should be []; it is {failures}.")


@check("verify names each broken identity and year", concept="se.assertions",
       feedback="Change one figure and only the identities that use it should be listed, as 'identity FYyyyy', in the "
       "order of the table and then by year.")
def broken(s):
    st = statements_of(s)
    cf = st["cash_flow"].copy()
    cf.loc[2023, "cash_end_m"] = cf.loc[2023, "cash_end_m"] + 1.0
    bal = st["balance"].copy()
    bal.loc[2021, "total_liabilities_m"] = bal.loc[2021, "total_liabilities_m"] - 0.001
    failures = verify_of(s, {"income": st["income"], "balance": bal, "cash_flow": cf}, "verify(edited_statements)")
    want = ["balance_sheet FY2021", "cash_roll FY2023", "cash_tie FY2023"]
    expect.true(failures == want, f"`verify` on statements with two figures changed should return {want}; it returned {failures}.")


@check("Hidden check", hidden=True, category="edge", concept="ds.data_cleaning",
       feedback="A hidden company's filings print the years oldest first, put the lines in a different order, add section "
       "headings and blank rows, and use dashes for zero. The parser must follow the header, not assume a layout.")
def other_layout(s):
    folder = invented_filings("deliveries/corvedale", [2022, 2023, 2024, 2025])
    st = statements_of(s, folder, "load_filings(hidden_folder)")
    compare_statements(s, st, folder, "load_filings(hidden_folder)")
    failures = verify_of(s, st, "verify(load_filings(hidden_folder))")
    expect.true(failures == [], f"The hidden company's filings articulate, so `verify` should return []; it returned {failures}.")


@check("Hidden check", hidden=True, category="correctness", concept="se.assertions",
       feedback="A hidden filing does not articulate in its latest year. `verify` must report exactly the identities that "
       "break, in order, whatever the layout of the filing.")
def other_break(s):
    folder = invented_filings("deliveries/corvedale_broken", [2025, 2024, 2023], break_cash=True)
    st = statements_of(s, folder, "load_filings(hidden_folder)")
    failures = verify_of(s, st, "verify(load_filings(hidden_folder))")
    expect.true(failures == ["cash_roll FY2025", "cash_tie FY2025"], "The hidden filing breaks two identities in one year; `verify` did not report exactly those.")
