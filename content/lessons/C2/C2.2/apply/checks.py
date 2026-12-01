import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

LINES = ["cash_m", "receivables_m", "inventory_m", "other_current_assets_m", "total_current_assets_m",
         "property_plant_equipment_m", "intangible_assets_m", "other_non_current_assets_m", "total_assets_m",
         "payables_m", "short_term_debt_m", "other_current_liabilities_m", "total_current_liabilities_m",
         "long_term_debt_m", "other_non_current_liabilities_m", "total_liabilities_m",
         "share_capital_m", "retained_earnings_m", "total_equity_m"]

# Lowther Offices (a property company: no inventory, no intangibles) from v1/finance, FY2023 to FY2025, as the
# same broker would export it.
LOWTHER = {
    "cash_m": [186.23, 361.48, 207.86],
    "receivables_m": [173.58, 179.69, 193.74],
    "inventory_m": [0.0, 0.0, 0.0],
    "other_current_assets_m": [108.99, 112.82, 121.65],
    "total_current_assets_m": [468.8, 653.99, 523.25],
    "property_plant_equipment_m": [65375.65, 66465.32, 66225.03],
    "intangible_assets_m": [0.0, 0.0, 0.0],
    "other_non_current_assets_m": [3440.83, 3498.18, 3485.53],
    "total_assets_m": [69285.28, 70617.49, 70233.81],
    "payables_m": [78.6, 81.37, 87.73],
    "short_term_debt_m": [6758.04, 6962.61, 6757.52],
    "other_current_liabilities_m": [256.4, 236.78, 256.9],
    "total_current_liabilities_m": [7093.04, 7280.76, 7102.15],
    "long_term_debt_m": [28953.67, 29830.15, 28951.44],
    "other_non_current_liabilities_m": [491.57, 453.95, 492.52],
    "total_liabilities_m": [36538.28, 37564.86, 36546.11],
    "share_capital_m": [9789.09, 9962.08, 10113.76],
    "retained_earnings_m": [22957.91, 23090.55, 23573.94],
    "total_equity_m": [32747.0, 33052.63, 33687.7],
}


def lowther_sheet():
    return pd.DataFrame(LOWTHER, index=pd.Index([2023, 2024, 2025], name="fiscal_year"))[LINES]


def write_export(path, sheet, repeat=None, conflict=None, dash_zero=True):
    """Write a sheet in the broker's layout: title line, lines down the side, FY columns, commas."""
    years = list(sheet.index)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write("Broker research export. Millions.\n")
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["line"] + [f"FY{y}" for y in years])
        for line in LINES:
            cells = ["-" if (dash_zero and v == 0) else f"{v:,.2f}" for v in sheet[line]]
            name = f" {line.upper()} " if line == "receivables_m" else line
            writer.writerow([name] + cells)
            if line == repeat:
                writer.writerow([line] + cells)
            if line == conflict:
                writer.writerow([line] + [f"{v + 100:,.2f}" for v in sheet[line]])


def broker_reference():
    """The broker's file read with the csv module: {line: [values for 2021..2025]}."""
    with open("mersey_grid_broker.csv", encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))[2:]
    return {name.strip().lower(): [float(v.replace(",", "")) for v in values] for name, *values in rows}


def read(s, path, what=None):
    what = what or f'read_broker_export("{path}")'
    try:
        sheet = s.fn("read_broker_export")(path)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(sheet, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(sheet)}.")
    return sheet


def shape(sheet, years, what):
    if list(sheet.index) and isinstance(sheet.index[0], str):
        raise CheckFailed(f"The index of `{what}` holds text ({sheet.index[0]!r}); it should hold the years as integers.")
    expect.equal([int(y) for y in sheet.index], years, what=f"list({what}.index)")
    expect.equal(sheet.index.name, "fiscal_year", what=f"{what}.index.name")
    expect.equal([str(c) for c in sheet.columns], LINES, what=f"list({what}.columns)")
    bad = [c for c in sheet.columns if not pd.api.types.is_float_dtype(sheet[c])]
    expect.true(not bad, f"Column {bad[0] if bad else ''} of `{what}` is not numeric (dtype {sheet[bad[0]].dtype if bad else ''}). "
                "Every figure should be a float.")


def check_result(s, sheet, what):
    """('ok', None) if check_balance_sheet returned, ('assert', message) if it raised AssertionError."""
    try:
        s.fn("check_balance_sheet")(sheet)
    except AssertionError as exc:
        return "assert", str(exc)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` should raise AssertionError or nothing, but it raised {type(exc).__name__}: {exc}",
                          raised=type(exc).__name__) from None
    return "ok", None


def expect_assert(s, sheet, column, year, what):
    kind, message = check_result(s, sheet, what)
    if kind == "ok":
        raise CheckFailed(f"`{what}` returned without complaint, but a total in {year} does not equal its parts.")
    expect.true(column in message and str(year) in message,
                f"`{what}` raised AssertionError, but its message ({message!r}) should name {column} and {year}.")


def our_msg():
    """Mersey Grid from the firm's own balance_sheet.csv is not in this workspace: rebuild it from the broker's
    reference figures, with the one transposed figure corrected."""
    ref = broker_reference()
    sheet = pd.DataFrame(ref, index=pd.Index([2021, 2022, 2023, 2024, 2025], name="fiscal_year"))[LINES]
    sheet.loc[2023, "total_liabilities_m"] = 39883.01
    return sheet


@check("Five years down the side, nineteen lines across, every figure a float", concept="fin.balance_sheet",
       feedback="Skip the title line, read the figures as text, clean them, convert them, then transpose so that "
       "each year is a row. `FY2021` becomes the integer 2021, and the index is named `fiscal_year`.")
def layout(s):
    shape(read(s, "mersey_grid_broker.csv"), [2021, 2022, 2023, 2024, 2025], 'read_broker_export("mersey_grid_broker.csv")')


@check("Every figure as the broker wrote it", concept="ds.data_cleaning",
       feedback="A figure such as \"45,606.64\" is text until the comma is removed. Converting with "
       "`pd.to_numeric` after `.str.replace(\",\", \"\")` keeps every digit; reading it any other way loses "
       "thousands or fails.")
def figures(s):
    sheet = read(s, "mersey_grid_broker.csv")
    ref = broker_reference()
    for line in LINES:
        if line not in sheet.columns:
            raise CheckFailed(f"There is no column {line!r}. Line names should be stripped and in lower case.")
        expect.seq_close([float(v) for v in sheet[line]], ref[line], tol=1e-9, what=f'read_broker_export(...)["{line}"]')


@check("The page-break repeat is one line, and untidy names are tidied", category="edge", concept="ds.data_cleaning",
       feedback="Normalise names first (`.str.strip().str.lower()`), then drop rows that are exact repeats. The "
       "repeated `total_current_liabilities_m` and the spaced, capitalised `Long_Term_Debt_m` should each end "
       "up as one ordinary column.")
def repeats_and_names(s):
    sheet = read(s, "mersey_grid_broker.csv")
    expect.equal(len(sheet.columns), 19, what='len(read_broker_export("mersey_grid_broker.csv").columns)')
    expect.true("long_term_debt_m" in sheet.columns and "intangible_assets_m" in sheet.columns,
                "Columns `long_term_debt_m` and `intangible_assets_m` should exist once their names are tidied.")


@check("The broker's sheet fails, naming total_liabilities_m in 2023", concept="se.assertions",
       feedback="Compute each total from its parts and assert that no year differs by more than 0.005, in the "
       "order the brief gives. The first identity to fail is the one to report.")
def broker_fails(s):
    sheet = read(s, "mersey_grid_broker.csv")
    expect_assert(s, sheet, "total_liabilities_m", 2023, "check_balance_sheet(broker sheet)")


@check("A sheet that balances passes quietly, and is not changed", concept="fin.balance_sheet",
       feedback="When every identity holds, `check_balance_sheet` should simply return. Rounding to two decimals "
       "makes sums differ from totals by tiny amounts, which is why the tolerance is 0.005, not zero.")
def balanced_passes(s):
    sheet = our_msg()
    before = sheet.copy(deep=True)
    kind, message = check_result(s, sheet, "check_balance_sheet(corrected sheet)")
    expect.true(kind == "ok", f"`check_balance_sheet` rejected a balance sheet that balances: {message!r}.")
    expect.true(sheet.equals(before) and list(sheet.columns) == LINES, "`check_balance_sheet` changed the table it was given.")


@check("The script runs to the end and reports what it found", category="quality", concept="se.assertions",
       feedback="Call `check_balance_sheet` on the broker's sheet inside `try` / `except AssertionError` and "
       "print the message, so that the finding reaches the reader instead of stopping the script.")
def reports(s):
    found = any("2023" in line and "total_liabilities_m" in line for line in s.stdout.splitlines())
    expect.true(found, "Your script's output should report the failed identity, total_liabilities_m in 2023, "
                "on one line: print the AssertionError's message.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.data_cleaning",
    feedback="A hidden export is a company with no inventory, written as `-`, over a different span of years, "
    "with another line name in capitals and spaces. A dash is a zero, the years come from the header, and the "
    "same checks then pass.",
)
def dash_export(s):
    sheet = lowther_sheet()
    write_export("lowther_broker.csv", sheet, repeat="payables_m")
    got = read(s, "lowther_broker.csv", "read_broker_export(...)")
    shape(got, [2023, 2024, 2025], "read_broker_export(...)")
    for line in LINES:
        expect.seq_close([float(v) for v in got[line]], [float(v) for v in sheet[line]], tol=1e-9, what=line)
    kind, message = check_result(s, got, "check_balance_sheet(...)")
    expect.true(kind == "ok", "rejected a sheet that balances")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.data_cleaning",
    feedback="A hidden export repeats a line with different figures. Neither copy can be trusted over the "
    "other, so reading it must raise ValueError rather than keep one of them.",
)
def conflict(s):
    write_export("conflict_broker.csv", lowther_sheet(), conflict="long_term_debt_m", dash_zero=False)
    try:
        result = s.fn("read_broker_export")("conflict_broker.csv")
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"raised {type(exc).__name__}", raised=type(exc).__name__) from None
    raise CheckFailed(f"returned {short(result)}")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.assertions",
    feedback="A hidden sheet has a mistyped figure that breaks a different identity, in a different year; "
    "another breaks only the last one, assets against liabilities plus equity. Check all six, in order, and "
    "name the total and the year of the first failure.",
)
def other_failures(s):
    sheet = lowther_sheet()
    sheet.loc[2025, "retained_earnings_m"] += 1.0
    expect_assert(s, sheet, "total_equity_m", 2025, "check_balance_sheet(...)")
    sheet = lowther_sheet()
    sheet.loc[2024, ["total_equity_m", "share_capital_m"]] += 5.0
    expect_assert(s, sheet, "total_assets_m", 2024, "check_balance_sheet(...)")
