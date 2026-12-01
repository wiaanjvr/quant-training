import csv
import math
from pathlib import Path

import pandas as pd
from qcheck import CheckFailed, check, expect, short

RESTATED = ["ebitda_reported", "ebitda_restated", "cfo_reported", "cfo_restated", "cfi_reported", "cfi_restated",
            "fcf_reported", "fcf_restated"]
FIELDS = {"dso_change": "number", "dpo_change": "number", "capitalisation_rate_2025": "number", "one_off_gain": "number",
          "headline_ebitda_growth": "number", "underlying_ebitda_growth": "number", "revenue_growth": "number",
          "buybacks_total": "number",
          "verdict": ("headlines are fair", "headlines overstate the business", "cannot tell"), "summary": "text"}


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




def labels_of(s):
    return {"income": s.var("INCOME_LABELS"), "balance": s.var("BALANCE_LABELS"), "cash_flow": s.var("CASH_FLOW_LABELS")}


def parsed(s, folder):
    labels = labels_of(s)
    return (reference_parse(Path(folder) / "income_statement.csv", labels["income"]),
            reference_parse(Path(folder) / "balance_sheet.csv", labels["balance"]),
            reference_parse(Path(folder) / "cash_flow.csv", labels["cash_flow"]))


def reference_restated(s, folder):
    inc, _, cf = parsed(s, folder)
    out = {}
    for y in sorted(inc["revenue_m"]):
        dev = cf["capitalised_development_m"][y]
        fcf = cf["cash_from_operations_m"][y] + cf["capital_expenditure_m"][y] + dev
        out[y] = {"ebitda_reported": inc["ebitda_m"][y], "ebitda_restated": inc["ebitda_m"][y] + dev,
                  "cfo_reported": cf["cash_from_operations_m"][y], "cfo_restated": cf["cash_from_operations_m"][y] + dev,
                  "cfi_reported": cf["cash_from_investing_m"][y], "cfi_restated": cf["cash_from_investing_m"][y] - dev,
                  "fcf_reported": fcf, "fcf_restated": fcf}
    return out


def reference_findings(s, folder="filings"):
    inc, bal, cf = parsed(s, folder)
    def dso(y): return bal["receivables_m"][y] * 365 / inc["revenue_m"][y]
    def dpo(y): return bal["payables_m"][y] * 365 / inc["cost_of_sales_m"][y]
    def und(y): return inc["ebitda_m"][y] - inc["other_operating_income_m"][y] + cf["capitalised_development_m"][y]
    cap = -cf["capitalised_development_m"][2025]
    return {
        "dso_change": dso(2025) - dso(2021),
        "dpo_change": dpo(2025) - dpo(2021),
        "capitalisation_rate_2025": cap / (inc["operating_expenses_m"][2025] + cap),
        "one_off_gain": inc["other_operating_income_m"][2025],
        "headline_ebitda_growth": inc["ebitda_m"][2025] / inc["ebitda_m"][2024] - 1,
        "underlying_ebitda_growth": und(2025) / und(2024) - 1,
        "revenue_growth": inc["revenue_m"][2025] / inc["revenue_m"][2024] - 1,
        "buybacks_total": -sum(cf["shares_issued_repurchased_m"].values()),
    }


def restated_of(s, folder="filings", what='restate_expensed(load_filings("filings"))'):
    table = s.call("restate_expensed", s.call("load_filings", folder))
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(sorted(table.columns) == sorted(RESTATED), f"`{what}` should have the columns {RESTATED}; it has {list(table.columns)}.")
    return table


def compare_restated(s, table, folder, what, columns=RESTATED):
    expected = reference_restated(s, folder)
    expect.true([int(y) for y in table.index] == sorted(expected), f"`{what}` should be indexed by the fiscal years {sorted(expected)}.")
    for y, row in expected.items():
        for c in columns:
            expect.close(float(table.loc[y, c]), row[c], tol=1e-9, what=f"{what}.loc[{y}, {c!r}]")


# ---- checks ------------------------------------------------------------------------------------------


@check("Development expensed: EBITDA and operating cash flow fall, investing cash flow rises", concept="fin.three_statement_model",
       feedback="Capitalised development is negative in the cash flow statement. Expensing it subtracts the spending from "
       "EBITDA and from operating cash flow, and removes it from investing cash flow.")
def restated(s):
    compare_restated(s, restated_of(s), "filings", "restated")


@check("Free cash flow is the same either way", concept="fin.three_statement_model",
       feedback="Expensing changes where the cash outflow is recorded, never whether it happens: reported and restated free "
       "cash flow must be equal in every year.")
def fcf_invariant(s):
    table = restated_of(s)
    gap = (table["fcf_restated"] - table["fcf_reported"]).abs().max()
    expect.true(float(gap) < 1e-9, f"Restated free cash flow should equal reported free cash flow in every year; the largest gap is {float(gap)!r}.")
    compare_restated(s, table, "filings", "restated", columns=["fcf_reported", "fcf_restated"])


@check("FINDINGS: working capital, capitalisation and the gain", concept="fin.red_flags",
       feedback="DSO and DPO changes compare FY2025 with FY2021 in days; the capitalisation rate is FY2025's; the gain is "
       "FY2025's other operating income in GBP millions.")
def findings_balance(s):
    found = s.findings(FIELDS)
    want = reference_findings(s)
    for key in ["dso_change", "dpo_change", "capitalisation_rate_2025", "one_off_gain"]:
        expect.close(float(found[key]), want[key], tol=1e-9, rel=1e-9, what=f"FINDINGS[{key!r}]")


@check("FINDINGS: headline, underlying and revenue growth, and buy-backs", concept="fin.one_offs",
       feedback="Growth rates are FY2025 on FY2024, as decimals. Underlying EBITDA takes out the gain and the capitalised "
       "development. Buy-backs are the cash spent on own shares in all five years, as a positive amount.")
def findings_growth(s):
    found = s.findings(FIELDS)
    want = reference_findings(s)
    for key in ["headline_ebitda_growth", "underlying_ebitda_growth", "revenue_growth", "buybacks_total"]:
        expect.close(float(found[key]), want[key], tol=1e-9, rel=1e-9, what=f"FINDINGS[{key!r}]")


@check("FINDINGS reproduce from your own dossier", category="quality", concept="fin.red_flags",
       feedback="Compute every finding from your own functions, so that the note and the analysis cannot drift apart.")
def findings_reproduce(s):
    found = s.findings(FIELDS)
    table = s.call("dossier", s.call("load_filings", "filings"))
    expect.close(float(found["underlying_ebitda_growth"]), float(table.loc[2025, "underlying_ebitda_growth"]), tol=1e-12,
                 what="FINDINGS['underlying_ebitda_growth']")
    expect.close(float(found["dso_change"]), float(table.loc[2025, "dso"] - table.loc[2021, "dso"]), tol=1e-12, what="FINDINGS['dso_change']")


@check("The verdict follows from the figures", concept="val.multiple_pitfalls",
       feedback="Compare the underlying growth with revenue growth and with the headline. When the business underneath grew "
       "more slowly than its sales while the headline grew twice as fast, what do the headlines do?")
def verdict(s):
    found = s.findings(FIELDS)
    want = reference_findings(s)
    expected = "headlines overstate the business" if want["underlying_ebitda_growth"] < want["revenue_growth"] < want["headline_ebitda_growth"] else "cannot tell"
    expect.true(found["verdict"] == expected, f"`FINDINGS['verdict']` does not follow from the growth figures; it is {found['verdict']!r}.")


@check("Hidden check", hidden=True, category="correctness", concept="fin.three_statement_model",
       feedback="The restatement is run on another company's filings. Every column must come from the statements it is "
       "given, and free cash flow must again be unchanged.")
def restated_hidden(s):
    folder = invented_filings("deliveries/corvedale", [2022, 2023, 2024, 2025])
    compare_restated(s, restated_of(s, folder, "restate_expensed(load_filings(hidden_folder))"), folder, "restated")


@check("Hidden check", hidden=True, category="quality", concept="fin.three_statement_model",
       feedback="The restatement must not change the statements it is given: the firm's parsed filings are the record of "
       "what the company reported.")
def restated_no_mutation(s):
    s.expect_no_mutation("restate_expensed", s.call("load_filings", "filings"))
