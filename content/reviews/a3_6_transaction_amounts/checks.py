import pandas as pd

from qcheck import CheckFailed, check, expect

LEDGER = {"EUR": 20735.69, "GBP": -321723.54, "USD": -277116.5, "ZAR": -2736259.13}


def raw():
    return pd.read_csv("transactions_export.csv")


def cleaned(s):
    result = s.call("clean_transactions", raw())
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`clean_transactions(raw)` should return a DataFrame, but it returned a {type(result).__name__}.")
    if "amount" not in result.columns:
        raise CheckFailed("`clean_transactions(raw)` has no `amount` column.")
    return result


def amount_of(frame, transaction_id):
    rows = frame[frame["transaction_id"] == transaction_id]
    if len(rows) != 1:
        raise CheckFailed(f"`clean_transactions(raw)` should have one row for {transaction_id}; it has {len(rows)}.")
    return float(rows["amount"].iloc[0])


@check(
    "149 transactions, with every amount a number",
    concept="ds.data_cleaning",
    feedback="Five rows appear twice, identical in every column: `drop_duplicates()`. An amount such as "
    "\"USD 79,317.80\" needs its currency code and commas removed before `astype(float)`; the sign stays.",
)
def amounts(s):
    result = cleaned(s)
    expect.equal(len(result), 149, what="len(clean_transactions(raw))")
    expect.true(
        pd.api.types.is_float_dtype(result["amount"]),
        f"`clean_transactions(raw)[\"amount\"]` should be float, but its dtype is {result['amount'].dtype}.",
    )
    expect.close(amount_of(result, "T005893"), 79317.8, what='the amount of T005893 ("USD 79,317.80")')
    expect.close(amount_of(result, "T005907"), -12540380.0, what='the amount of T005907 ("ZAR -12,540,380.00")')
    expect.close(amount_of(result, "T005889"), -76000.0, what='the amount of T005889 ("-76000.00")')


@check(
    "Every fee takes cash out, and the month's net flow matches the ledger in each currency",
    category="numerical",
    concept="ds.data_cleaning",
    feedback="A fee is always a negative cash movement for the account, whichever sign the export gave it: "
    "set the FEE rows to minus their absolute value. Totals are per currency; adding amounts in different "
    "currencies gives a number with no meaning.",
)
def fees_and_totals(s):
    result = cleaned(s)
    fees = result[result["type"] == "FEE"]["amount"]
    expect.true(len(fees) == 72 and bool((fees < 0).all()), f"All 72 fees should be negative; {int((fees >= 0).sum())} are not.")
    expect.close(amount_of(result, "T005968"), -3160.62, what='the amount of fee T005968 ("EUR 3,160.62")')
    totals = result.groupby("currency")["amount"].sum()
    for currency, value in LEDGER.items():
        expect.close(float(totals.get(currency, float("nan"))), value, tol=0.005, what=f"the net {currency} flow")


@check(
    "Two different rows sharing a transaction id fail the contract, and raw is unchanged",
    category="edge",
    concept="se.assertions",
    feedback="After the exact copies are gone, a repeated id means two different transactions with one "
    "number: a fault to report, not to tidy. `assert not frame[\"transaction_id\"].duplicated().any(), "
    "\"...\"` stops the clean-up with a message. Work on a copy so that `raw` keeps its original text.",
)
def contract(s):
    data = raw()
    before = data.copy(deep=True)
    try:
        s.fn("clean_transactions")(data)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`clean_transactions(raw)` raised {type(error).__name__}: {error}") from None
    expect.true(data.equals(before), "`clean_transactions` changed the `raw` table it was given.")
    clash = raw()
    clash.loc[40, "transaction_id"] = clash.loc[41, "transaction_id"]
    try:
        s.fn("clean_transactions")(clash)
    except AssertionError as error:
        expect.true(str(error).strip() != "", "The assert fired, but with no message. Say what is wrong.")
        return
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"With one id on two different rows, `clean_transactions` raised {type(error).__name__}: {error}. It should fail its `assert`.") from None
    raise CheckFailed("With one transaction id on two different rows, `clean_transactions` returned a table. Its `assert` should stop it.")
