import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["free_cash_flow_m", "tax_rate", "fcff_m", "fcfe_m"]


# The correct functions, independent of whatever the player's file now holds.
def ok_tax_rate(pre_tax_income, tax_expense):
    return 0.0 if pre_tax_income <= 0 else tax_expense / pre_tax_income


def ok_free_cash_flow(cash_from_operations, capital_expenditure, capitalised_development):
    return cash_from_operations + capital_expenditure + capitalised_development


def ok_fcff(fcf, interest_expense, t):
    return fcf + interest_expense * (1 - t)


def ok_fcfe(fcf, net_borrowing):
    return fcf + net_borrowing


CORRECT = {"tax_rate": ok_tax_rate, "free_cash_flow": ok_free_cash_flow, "fcff": ok_fcff, "fcfe": ok_fcfe}


def bad_capex(cash_from_operations, capital_expenditure, capitalised_development):
    return cash_from_operations - capital_expenditure - capitalised_development


def bad_development(cash_from_operations, capital_expenditure, capitalised_development):
    return cash_from_operations + capital_expenditure


def bad_no_shield(fcf, interest_expense, t):
    return fcf + interest_expense


def bad_minus_interest(fcf, interest_expense, t):
    return fcf - interest_expense * (1 - t)


def bad_minus_borrowing(fcf, net_borrowing):
    return fcf - net_borrowing


def bad_tax_on_loss(pre_tax_income, tax_expense):
    return tax_expense / pre_tax_income


def sound(s):
    outcomes = s.run_tests(CORRECT)
    return {name for name, passed, _ in outcomes if passed}, outcomes


def expect_caught(s, name, faulty, fault):
    good, outcomes = sound(s)
    if not good:
        name0, _, message = outcomes[0]
        raise CheckFailed(f"None of your tests passes against Dev's functions (`{name0}`: {message}), so none of them "
                          "can tell a correct function from a faulty one.")
    caught = [t for t, passed, _ in s.run_tests({**CORRECT, name: faulty}) if t in good and not passed]
    if not caught:
        raise CheckFailed(f"Your tests all pass against a `{name}` that {fault}. No test notices.")


def rows(name, ticker):
    with open(name, encoding="utf-8", newline="") as handle:
        return {int(r["fiscal_year"]): r for r in csv.DictReader(handle) if r["ticker"] == ticker}


def reference(files, ticker):
    inc, flows = rows(files[0], ticker), rows(files[1], ticker)
    out = {}
    for year in sorted(set(inc) & set(flows)):
        i, f = inc[year], flows[year]
        fcf = float(f["cash_from_operations_m"]) + float(f["capital_expenditure_m"]) + float(f["capitalised_development_m"])
        pti, tax = float(i["pre_tax_income_m"]), float(i["tax_expense_m"])
        t = tax / pti if pti > 0 else 0.0
        out[year] = {"free_cash_flow_m": fcf, "tax_rate": t,
                     "fcff_m": fcf + float(i["interest_expense_m"]) * (1 - t),
                     "fcfe_m": fcf + float(f["net_borrowing_m"])}
    return out


def pack(s, files, ticker, shuffle=False):
    income, flows = pd.read_csv(files[0]), pd.read_csv(files[1])
    if shuffle:
        income, flows = income.sample(frac=1.0, random_state=4), flows.sample(frac=1.0, random_state=5)
    what = f'cash_flow_pack(income, cash_flow, "{ticker}")'
    try:
        result = s.fn("cash_flow_pack")(income, flows, ticker)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(result.columns)}.")
    want = reference(files, ticker)
    expect.equal([int(y) for y in result.index], list(want), what=f"list({what}.index)")
    for year in want:
        for column in COLUMNS:
            got = float(result.loc[year, column])
            if math.isnan(got) or abs(got - want[year][column]) > 1e-9 * max(1.0, abs(want[year][column])):
                raise CheckFailed(f"`{what}` gives {column} = {got!r} in {year}; it should be {want[year][column]!r}.")


LINNET = ("linnet_income_statement.csv", "linnet_cash_flow.csv")
UNIVERSE = ("income_statement.csv", "cash_flow.csv")


@check("At least four tests, all passing against Dev's functions", category="quality", concept="se.unit_tests",
       feedback="A test is a function whose name starts with `test_`. A test that fails against correct code is "
       "asserting something untrue: check the expected value by hand, and compare floats within a tolerance.")
def tests_pass(s):
    good, outcomes = sound(s)
    expect.true(len(outcomes) >= 4, f"There are {len(outcomes)} test functions; the brief asks for at least four.")
    failing = [(n, m) for n, passed, m in outcomes if not passed]
    if failing:
        name, message = failing[0]
        raise CheckFailed(f"`{name}` fails against Dev's functions ({message}). A test that fails on correct code "
                          "is asserting something that is not true.")


@check("Your tests catch a capex sign error and missing capitalised development", concept="fin.free_cash_flow",
       feedback="Test `free_cash_flow` with a negative capex and a non-zero capitalised development, as filed, "
       "and an expected value you worked out by hand. With either of them zero, some mistakes are invisible.")
def catches_fcf(s):
    expect_caught(s, "free_cash_flow", bad_capex, "subtracts the (already negative) investment lines")
    expect_caught(s, "free_cash_flow", bad_development, "leaves out capitalised development")


@check("Your tests catch FCFF without the tax shield, and FCFF subtracting interest", concept="fin.free_cash_flow",
       feedback="Test `fcff` with non-zero interest and a tax rate strictly between 0 and 1. With a tax rate of "
       "zero, adding the whole interest bill is correct and the missing shield cannot be seen.")
def catches_fcff(s):
    expect_caught(s, "fcff", bad_no_shield, "adds back the whole interest bill, forgetting the tax it saved")
    expect_caught(s, "fcff", bad_minus_interest, "subtracts the after-tax interest instead of adding it back")


@check("Your tests catch FCFE subtracting borrowing", concept="fin.free_cash_flow",
       feedback="Test `fcfe` with non-zero net borrowing: new debt is cash available to shareholders this year, "
       "so it is added.")
def catches_fcfe(s):
    expect_caught(s, "fcfe", bad_minus_borrowing, "subtracts net borrowing")


@check("Your tests catch a tax rate divided by a loss", category="edge", concept="se.unit_tests",
       feedback="Test `tax_rate` in a year with no pre-tax profit, zero or negative, where the right answer is "
       "0.0. A faulty version divides anyway: by zero, or by a negative number.")
def catches_tax(s):
    expect_caught(s, "tax_rate", bad_tax_on_loss, "divides by pre-tax income even when there is no pre-tax profit")


@check("Linnet's cash flow page", concept="fin.free_cash_flow",
       feedback="Merge the ticker's income statement and cash flow statement on fiscal_year. FCF uses the cash "
       "flow statement; the tax rate and interest come from the income statement; FCFE adds net borrowing.")
def linnet_pack(s):
    pack(s, LINNET, "LNT")


@check("A loss-making company's page: a tax rate of 0.0", category="edge", concept="fin.free_cash_flow",
       feedback="In a year without pre-tax profit there is no tax shield, so the tax rate is 0.0 and FCFF adds "
       "back all the interest. Filter both tables to the ticker before merging, and index the result by fiscal "
       "year, oldest first, whatever order the rows arrive in.")
def loss_maker(s):
    pack(s, UNIVERSE, "HXR", shuffle=True)
    pack(s, UNIVERSE, "HLD", shuffle=True)
