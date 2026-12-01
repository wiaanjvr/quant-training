import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["net_income_m", "non_cash_items_m", "change_in_working_capital_m", "cash_from_operations_m",
           "investment_in_assets_m", "free_cash_flow_m", "acquisitions_and_disposals_m", "financing_m",
           "net_change_in_cash_m"]
LINNET = ("linnet_income_statement.csv", "linnet_balance_sheet.csv", "linnet_cash_flow.csv")
UNIVERSE = ("income_statement.csv", "balance_sheet.csv", "cash_flow.csv")


def reference(path, ticker):
    """{year: {column: value}} from the cash flow statement's lines, by plain Python."""
    with open(path, encoding="utf-8", newline="") as handle:
        rows = {int(r["fiscal_year"]): {k: float(v) for k, v in r.items() if k not in ("ticker", "currency")}
                for r in csv.DictReader(handle) if r["ticker"] == ticker}
    out = {}
    for year in sorted(rows):
        f = rows[year]
        ni, nc, wc = f["net_income_m"], f["depreciation_amortisation_m"] + f["impairment_m"] + f["other_non_cash_m"], f["change_in_working_capital_m"]
        cfo = ni + nc + wc
        inv = f["capital_expenditure_m"] + f["capitalised_development_m"]
        ad = f["acquisitions_m"] + f["disposals_m"]
        fin = f["net_borrowing_m"] + f["shares_issued_repurchased_m"] + f["dividends_paid_m"]
        out[year] = dict(zip(COLUMNS, [ni, nc, wc, cfo, inv, cfo + inv, ad, fin, cfo + inv + ad + fin]))
    return out


def tables(files, shuffle=False):
    frames = [pd.read_csv(name) for name in files]
    if shuffle:
        frames = [f.sample(frac=1.0, random_state=20 + i) for i, f in enumerate(frames)]
    return frames


def run(s, frames, ticker, what=None):
    what = what or f'reconcile(income, balance, cash_flow, "{ticker}")'
    try:
        result = s.fn("reconcile")(*frames, ticker)
    except CheckFailed:
        raise
    except AssertionError as exc:
        raise CheckFailed(f"`{what}` raised AssertionError ({exc}), but these statements tie.", raised="AssertionError") from None
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(result.columns)}.")
    return result, what


def same(result, what, path, ticker):
    want = reference(path, ticker)
    expect.equal([int(y) for y in result.index], list(want), what=f"list({what}.index)")
    for year in want:
        for column in COLUMNS:
            got = float(result.loc[year, column])
            if math.isnan(got) or abs(got - want[year][column]) > 1e-6:
                raise CheckFailed(f"`{what}` gives {column} = {got!r} in {year}; it should be {round(want[year][column], 6)!r}.")


def expect_break(s, frames, ticker, column, year, what):
    try:
        result = s.fn("reconcile")(*frames, ticker)
    except AssertionError as exc:
        message = str(exc)
        expect.true(column in message and str(year) in message,
                    f"`{what}` raised AssertionError, but its message ({message!r}) should name {column} and {year}.")
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` should raise AssertionError, but it raised {type(exc).__name__}: {exc}",
                          raised=type(exc).__name__) from None
    raise CheckFailed(f"`{what}` returned {short(result)}, but the statements do not tie.")


def edit(frame, ticker, year, column, delta):
    frame = frame.copy()
    frame.loc[(frame["ticker"] == ticker) & (frame["fiscal_year"] == year), column] += delta
    return frame


@check("Linnet's reconciliation, line by line", concept="fin.cash_flow_statement",
       feedback="Each column is a sum of cash flow lines with their signs as filed. Index by fiscal year, oldest "
       "first, one row per year of the cash flow statement.")
def linnet(s):
    result, what = run(s, tables(LINNET), "LNT")
    expect.close(float(result.loc[2025, "net_change_in_cash_m"]), -21.24, kind="money", what=f"{what}.loc[2025, \"net_change_in_cash_m\"]")
    same(result, what, LINNET[2], "LNT")


@check("Each row adds up, and lands on the balance sheet's change in cash", concept="fin.free_cash_flow",
       feedback="Operating cash is net income plus non-cash items plus working capital; free cash flow adds the "
       "investment in assets; the change in cash adds acquisitions and disposals and financing. The result must "
       "equal this year's balance-sheet cash less last year's.")
def adds_up(s):
    result, what = run(s, tables(LINNET), "LNT")
    cash = {2020: 30.00, 2021: 42.60, 2022: 51.95, 2023: 43.15, 2024: 26.29, 2025: 5.05}
    for year in range(2021, 2026):
        row = result.loc[year]
        expect.close(float(row["cash_from_operations_m"]), float(row["net_income_m"] + row["non_cash_items_m"]
                     + row["change_in_working_capital_m"]), tol=1e-9, what=f"cash_from_operations_m in {year}")
        expect.close(float(row["free_cash_flow_m"]), float(row["cash_from_operations_m"] + row["investment_in_assets_m"]),
                     tol=1e-9, what=f"free_cash_flow_m in {year}")
        expect.close(float(row["net_change_in_cash_m"]), cash[year] - cash[year - 1], kind="money",
                     what=f"net_change_in_cash_m in {year} against the balance sheets")


@check("A real company with buy-backs and share issues: Tamar Homeware", concept="fin.balance_sheet",
       feedback="Tamar Homeware issued shares in some years and bought them back in others. Retained earnings "
       "move by net income, dividends paid and buy-backs only (the negative part of "
       "`shares_issued_repurchased_m`): issues go to share capital. Financing includes all three financing lines.")
def tamar(s):
    result, what = run(s, tables(UNIVERSE), "TMH")
    same(result, what, UNIVERSE[2], "TMH")


@check("An opening cash balance that does not match last year's close is refused", concept="se.assertions",
       feedback="Compare each year's `cash_start_m` with the `cash_m` of the previous year's balance sheet, and "
       "raise AssertionError naming the column and the year.")
def opening_cash(s):
    inc, bal, flows = tables(LINNET)
    flows = edit(flows, "LNT", 2023, "cash_start_m", 1.00)
    flows = edit(flows, "LNT", 2023, "net_change_in_cash_m", -1.00)
    expect_break(s, (inc, bal, flows), "LNT", "cash_start_m", 2023, "reconcile(...) with FY2023's opening cash mistyped")


@check("No table passed in is changed; unknown tickers are refused", category="quality", concept="fin.cash_flow_statement",
       feedback="Filter and index copies. Raise ValueError when the ticker has no statements.")
def unchanged(s):
    frames = tables(UNIVERSE)
    before = [f.copy(deep=True) for f in frames]
    run(s, frames, "CDG")
    for name, frame, copy in zip(["income", "balance", "cash_flow"], frames, before):
        expect.true(frame.equals(copy), f"`reconcile` changed the `{name}` table it was given.")
    try:
        got = s.fn("reconcile")(*frames, "ZZZ")
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f'`reconcile(income, balance, cash_flow, "ZZZ")` should raise ValueError, but it raised '
                          f"{type(exc).__name__}: {exc}") from None
    raise CheckFailed(f'`reconcile(income, balance, cash_flow, "ZZZ")` should raise ValueError, but it returned {short(got)}.')


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.cash_flow_statement",
    feedback="Hidden cases are real companies with acquisitions, disposals, share issues, buy-backs and other "
    "non-cash items, passed with their rows shuffled among all sixty companies. Every line of the cash flow "
    "statement belongs in exactly one column of the reconciliation.",
)
def real_companies(s):
    frames = tables(UNIVERSE, shuffle=True)
    for ticker in ["FEL", "THB", "SBT", "HLD"]:
        result, what = run(s, frames, ticker, "reconcile(...)")
        same(result, what, UNIVERSE[2], ticker)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.assertions",
    feedback="Hidden cases plant the errors a hand-built model makes: retained earnings that do not roll forward, "
    "net borrowing that does not match the change in debt, net income copied wrongly between statements, a "
    "closing cash balance that misses the balance sheet. Each must raise AssertionError naming the first "
    "identity that fails, in the brief's order, and its year.",
)
def planted(s):
    inc, bal, flows = tables(UNIVERSE)
    expect_break(s, (inc, edit(bal, "TMH", 2024, "retained_earnings_m", 13.71), flows), "TMH", "retained_earnings_m", 2024, "reconcile(...)")
    expect_break(s, (inc, bal, edit(flows, "FEL", 2022, "net_borrowing_m", 100.0)), "FEL", "net_borrowing_m", 2022, "reconcile(...)")
    expect_break(s, (edit(inc, "CDG", 2025, "net_income_m", 2.0), bal, flows), "CDG", "net_income_m", 2025, "reconcile(...)")
    expect_break(s, (inc, edit(bal, "MSG", 2025, "cash_m", 0.10), flows), "MSG", "cash_end_m", 2025, "reconcile(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.working_capital",
    feedback="A hidden case mistypes a receivables balance. Working capital is checked against the change between "
    "two balance sheets, so the first year whose change uses the wrong figure must be named. The reconciliation "
    "is built from the cash flow statement's lines, never from its subtotals.",
)
def receivables_and_subtotals(s):
    inc, bal, flows = tables(LINNET)
    expect_break(s, (inc, edit(bal, "LNT", 2022, "receivables_m", 5.0), flows), "LNT", "change_in_working_capital_m", 2022, "reconcile(...)")
    # A wrong operating subtotal breaks the cash roll-forward, which the brief states in subtotals.
    expect_break(s, (inc, bal, edit(flows, "LNT", 2024, "cash_from_operations_m", 3.0)), "LNT", "cash_end_m", 2024, "reconcile(...)")
