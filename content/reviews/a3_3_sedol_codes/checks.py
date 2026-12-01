import csv
from pathlib import Path

import pandas as pd

from qcheck import CheckFailed, check, expect, short

PATH = "instrument_list.csv"


def rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load(s, path, what):
    try:
        frame = s.fn("load_instruments")(path)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(frame, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(frame)}.")
    for column in ["ticker", "name", "listed", "lot_size"]:
        if column not in frame.columns:
            raise CheckFailed(f"`{what}` has no column `{column}`; its columns are {list(frame.columns)}.")
    return frame


@check(
    "Every SEDOL is the index, as seven-character text",
    concept="ds.pandas_io",
    feedback="`read_csv` decides a column of digits is a number and drops the leading zeros. "
    "`dtype={\"sedol\": str}` says it is text; `index_col=\"sedol\"` makes it the index.",
)
def codes(s):
    frame = load(s, PATH, f'load_instruments("{PATH}")')
    expected = [row["sedol"] for row in rows(PATH)]
    expect.equal([str(code) for code in frame.index], expected, what="the SEDOLs in the index, as text")
    expect.true(all(isinstance(code, str) for code in frame.index), "The SEDOLs in the index should be text, not numbers.")
    expect.equal(frame.loc["0263494", "ticker"], "BWS", what='load_instruments(...).loc["0263494", "ticker"]')


@check(
    "Listing dates are real dates, read day first, and lot sizes are integers",
    concept="ds.pandas_io",
    feedback="`parse_dates=[\"listed\"]` with `dayfirst=True` reads 09/01/1990 as 9 January. `thousands=\",\"` "
    "lets `read_csv` read \"2,500\" as the number 2500 instead of leaving the column as text.",
)
def types(s):
    frame = load(s, PATH, f'load_instruments("{PATH}")')
    expect.true("datetime64" in str(frame["listed"].dtype), f"`listed` should hold dates, but its dtype is {frame['listed'].dtype}.")
    expect.true("int" in str(frame["lot_size"].dtype), f"`lot_size` should hold integers, but its dtype is {frame['lot_size'].dtype}.")
    expected = {row["sedol"]: row for row in rows(PATH)}
    for code, listed, lot in zip(frame.index, frame["listed"], frame["lot_size"]):
        day, month, year = expected[str(code)]["listed"].split("/")
        expect.equal(listed.strftime("%Y-%m-%d"), f"{year}-{month}-{day}", what=f"the listing date of {code}")
        expect.equal(int(lot), int(expected[str(code)]["lot_size"].replace(",", "")), what=f"the lot size of {code}")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_io",
    feedback="A hidden list has a SEDOL made only of zeros and digits, listing dates whose day is above 12 "
    "and below it, and no lot size large enough to need a comma. The same three instructions read it "
    "correctly: SEDOL as text, dates day first, commas as thousands separators.",
)
def another_list(s):
    Path("hidden_list.csv").write_text(
        "sedol,ticker,name,listed,lot_size\n0000417,HXA,Hexam Ales,05/11/1999,250\n0912003,KLD,Kildare Docks,23/03/2004,100\n",
        encoding="utf-8",
    )
    frame = load(s, "hidden_list.csv", "load_instruments(...)")
    expect.equal(list(frame.index), ["0000417", "0912003"], what="the SEDOLs")
    expect.equal([d.strftime("%Y-%m-%d") for d in frame["listed"]], ["1999-11-05", "2004-03-23"], what="the listing dates")
