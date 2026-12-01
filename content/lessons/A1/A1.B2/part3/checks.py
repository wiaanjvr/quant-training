import copy
import csv
import json
import re
from pathlib import Path

from qcheck import CheckFailed, check, expect

# The clean holdings file for the real export: account, ticker, market value in US dollars, weight.
EXPECTED_HOLDINGS = """
VH-1001,ALD,797160.00,0.072246
VH-1001,CGP,2200640.00,0.199443
VH-1001,DNP,185403.00,0.016803
VH-1001,EMW,1435720.00,0.130119
VH-1001,FNM,930722.40,0.084351
VH-1001,GRB,2059020.00,0.186608
VH-1001,KMP,998070.00,0.090455
VH-1001,NGB,1724225.00,0.156266
VH-1001,SLP,702952.32,0.063708
VH-1003,ASE,1532342.40,0.193633
VH-1003,BSA,880230.00,0.111229
VH-1003,HBR,1686108.60,0.213063
VH-1003,IRA,1015630.00,0.128339
VH-1003,MSG,113406.19,0.014330
VH-1003,RVD,1474456.80,0.186318
VH-1003,VRC,665100.00,0.084045
VH-1003,WRH,546375.00,0.069042
VH-1004,BMH,1205325.00,0.131795
VH-1004,FEL,1048875.00,0.114689
VH-1004,GWC,1149390.72,0.125679
VH-1004,LKD,608800.00,0.066569
VH-1004,MDO,1236937.20,0.135252
VH-1004,MMU,1162560.00,0.127119
VH-1004,OKG,1747160.00,0.191042
VH-1004,THB,902800.00,0.098716
VH-1004,YRP,83573.63,0.009138
VH-1005,ABE,936480.00,0.116720
VH-1005,AMM,76476.29,0.009532
VH-1005,CPM,1014060.32,0.126389
VH-1005,CRA,541674.80,0.067513
VH-1005,HRL,1275651.20,0.158993
VH-1005,PNF,1585150.00,0.197568
VH-1005,QLN,458360.00,0.057129
VH-1005,SLH,897747.12,0.111893
VH-1005,STC,1237699.80,0.154263
""".split()

EXPECTED_REJECTS = [
    ["7", "VH-1001", "HLX", "10000", "12.50", "USD", "125000.00", "unknown ticker"],
    ["12", "VH-1001", "LDR", "15000", "0.00", "USD", "0.00", "non-positive price"],
    ["16", "VH-1003", "", "5000", "10.00", "USD", "50000.00", "missing ticker"],
    ["19", "VH-1003", "tmh", "-5000", "39.45", "USD", "-197250.00", "non-positive quantity"],
    ["22", "VH-1003", "BRE", "100000", "6.23", "GBP", "#N/A", "bad market value"],
    ["27", "VH-1005", " grb ", "40000", "10.80", "USD", "432000.00", "currency mismatch"],
    ["31", "VH-1005", "KGN", "4000", "216.51", "ZAR", "860640.00", "market value break"],
    ["34", "VH-1005", "JNF", "0", "132.57", "USD", "0.00", "non-positive quantity"],
    ["39", "VH-1004", "KSC", "n/a", "164.90", "USD", "0.00", "bad quantity"],
    ["42", "VH-1004", "ARDM", "3000", "", "USD", "312450.00", "bad price"],
    ["46", "VH-1004", "MMU", "24000", "48.44", "USD", "1162560.00", "duplicate position"],
    ["49", "", "KSC", "3000", "164.90", "USD", "494700.00", "missing account"],
]

EXPECTED_SUMMARY = {
    "rows_read": 47,
    "accepted": 35,
    "rejected": 12,
    "balanced": True,
    "reasons": {
        "unknown ticker": 1, "non-positive price": 1, "missing ticker": 1, "non-positive quantity": 2,
        "bad market value": 1, "currency mismatch": 1, "market value break": 1, "bad quantity": 1,
        "bad price": 1, "duplicate position": 1, "missing account": 1,
    },
    "accounts": {"VH-1001": 11033912.72, "VH-1003": 7913648.99, "VH-1005": 8023299.53, "VH-1004": 9145421.55},
    "total_market_value_usd": 36116282.79,
}
SUMMARY_KEYS = list(EXPECTED_SUMMARY)

HOLDINGS_HEADER = ["account", "ticker", "quantity", "price", "currency", "market_value_usd", "weight"]
REJECTS_HEADER = ["line", "account", "ticker", "quantity", "price", "currency", "market_value", "reason"]
RUN = 'run_ingestion("positions.csv", "universe.csv", "fx_rates.json", out_dir)'

WEIGHTS = (
    "A weight is a holding's value divided by the total value of its own account, both in US dollars. "
    "The total has to be known before any weight can be computed, so this takes two passes: one to "
    "add up each account, one to divide."
)
OUTPUT = (
    "Read the description of the output files again: the header, the order of the rows, and how each "
    "number is written. Amounts carry exactly two decimal places and weights exactly six, so that the "
    "file is the same on every machine."
)

_runs = {}


def holding(account, ticker, market_value_usd, currency="USD"):
    """A clean record, as part 2 produces it."""
    return {
        "account": account,
        "ticker": ticker,
        "quantity": 100.0,
        "price": market_value_usd / 100.0,
        "currency": currency,
        "market_value": market_value_usd,
        "market_value_usd": market_value_usd,
    }


def reject(line, reason):
    return {"line": line, "account": "VH-1001", "ticker": "ALD", "quantity": "n/a", "price": "66.43",
            "currency": "USD", "market_value": "0.00", "reason": reason}


def expect_summary(summary, expected, label):
    if summary is None:
        raise CheckFailed(f"`{label}` returned None. It must return the summary dict.")
    expect.is_type(summary, dict, what=label)
    missing = [key for key in SUMMARY_KEYS if key not in summary]
    extra = [key for key in summary if key not in SUMMARY_KEYS]
    expect.true(not missing, f"The summary from `{label}` is missing these keys: {missing}.")
    expect.true(not extra, f"The summary from `{label}` has keys the specification does not list: {extra}.")
    for key in ["rows_read", "accepted", "rejected", "balanced", "reasons"]:
        expect.equal(summary[key], expected[key], what=f'{label}["{key}"]')
    expect.is_type(summary["balanced"], bool, what=f'{label}["balanced"]')
    expect.is_type(summary["accounts"], dict, what=f'{label}["accounts"]')
    expect.equal(sorted(summary["accounts"]), sorted(expected["accounts"]), what=f'the accounts in {label}["accounts"]')
    for account, value in expected["accounts"].items():
        expect.close(summary["accounts"][account], value, tol=1e-6, what=f'{label}["accounts"]["{account}"]')
    expect.close(summary["total_market_value_usd"], expected["total_market_value_usd"], tol=1e-6,
                 what=f'{label}["total_market_value_usd"]')


def run_real(s):
    """Run the whole load once on the real files, into a fresh folder."""
    if "real" not in _runs:
        folder = Path("checked_output")
        try:
            summary = s.call("run_ingestion", "positions.csv", "universe.csv", "fx_rates.json", str(folder))
        except CheckFailed as failure:
            _runs["real"] = failure
        else:
            _runs["real"] = (summary, folder)
    if isinstance(_runs["real"], CheckFailed):
        raise _runs["real"]
    return _runs["real"]


def read_table(path, header, name):
    expect.true(path.exists(), f"`{RUN}` did not create `{name}` in the output folder.")
    with open(path, newline="", encoding="utf-8") as handle:
        table = list(csv.reader(handle))
    table = [row for row in table if row]
    expect.true(len(table) >= 1, f"`{name}` is empty. It needs a header line even when it has no rows.")
    expect.equal(table[0], header, what=f"the header of {name}")
    return table[1:]


@check("add_weights gives each holding its share of its own account", concept="fin.portfolio_weights", feedback=WEIGHTS)
def weights_basic(s):
    holdings = [
        holding("VH-1001", "ALD", 600_000.0),
        holding("VH-1003", "RVD", 250_000.0, "EUR"),
        holding("VH-1001", "NGB", 300_000.0),
        holding("VH-1001", "STC", 100_000.0, "GBP"),
        holding("VH-1003", "KSC", 750_000.0),
    ]
    weighted = s.call("add_weights", holdings)
    expect.is_type(weighted, list, what="add_weights(holdings)")
    expect.equal(len(weighted), 5, what="len(add_weights(holdings))")
    for record in weighted:
        expect.true(isinstance(record, dict) and "weight" in record, "Every record from `add_weights` needs a `weight`.")
    expect.equal([record["ticker"] for record in weighted], ["ALD", "RVD", "NGB", "STC", "KSC"], what="the order of add_weights(holdings)")
    expect.seq_close([record["weight"] for record in weighted], [0.6, 0.25, 0.3, 0.1, 0.75], what="the weights from add_weights(holdings)")
    expect.equal(weighted[1]["market_value_usd"], 250_000.0, what='add_weights(holdings)[1]["market_value_usd"]')


@check(
    "add_weights returns new records and leaves the holdings unchanged",
    category="edge",
    concept="py.dicts",
    feedback="Build a new dict for each holding (`dict(record)` copies one) and add the weight to the "
    "copy. The holdings you were given are someone else's data. An account with a single holding has "
    "a weight of exactly 1.0, and no holdings give an empty list.",
)
def weights_pure(s):
    holdings = [holding("VH-1004", "KSC", 494_700.0), holding("VH-1005", "ALD", 120_000.0), holding("VH-1005", "NGB", 360_000.0)]
    weighted = s.expect_no_mutation("add_weights", holdings)
    expect.is_type(weighted, list, what="add_weights(holdings)")
    expect.true(
        all(new is not old for new, old in zip(weighted, holdings)),
        "`add_weights` returned the very records it was given. Return new dicts.",
    )
    expect.seq_close([record["weight"] for record in weighted], [1.0, 0.25, 0.75], what="the weights from add_weights(holdings)")
    expect.equal(s.call("add_weights", []), [], what="add_weights([])")


@check(
    "reconcile counts the rows, the reasons and the value of each account, and says whether the load balances",
    concept="py.dicts",
    feedback="Count the reasons with a dict, add up `market_value_usd` per account, and round only the "
    "finished totals. `balanced` is the control that nothing was dropped and nothing was invented: "
    "accepted plus rejected must equal the rows read. Compute it from the three lists you are given; "
    "a summary that always says True is not a control.",
)
def reconcile_summary(s):
    rows = [{"line": number} for number in range(2, 9)]
    holdings = [
        holding("VH-1001", "ALD", 600_000.0),
        holding("VH-1003", "RVD", 250_000.5, "EUR"),
        holding("VH-1001", "NGB", 300_000.25),
        holding("VH-1003", "KSC", 750_000.0),
    ]
    rejects = [reject(4, "bad quantity"), reject(6, "unknown ticker"), reject(7, "bad quantity")]
    summary = s.call("reconcile", rows, holdings, rejects)
    expect_summary(
        summary,
        {
            "rows_read": 7, "accepted": 4, "rejected": 3, "balanced": True,
            "reasons": {"bad quantity": 2, "unknown ticker": 1},
            "accounts": {"VH-1001": 900_000.25, "VH-1003": 1_000_000.5},
            "total_market_value_usd": 1_900_000.75,
        },
        "reconcile(rows, holdings, rejects)",
    )
    lost = s.call("reconcile", rows, holdings[:2], rejects[:1])
    expect.is_type(lost, dict, what="reconcile(rows, holdings, rejects)")
    expect.equal(
        lost.get("balanced"),
        False,
        what='reconcile(rows, holdings, rejects)["balanced"] when 7 rows became 2 holdings and 1 reject',
    )


@check("run_ingestion loads the real files and returns the reconciliation summary", concept="py.csv_json")
def run_summary(s):
    summary, folder = run_real(s)
    expect_summary(summary, EXPECTED_SUMMARY, RUN)
    path = folder / "summary.json"
    expect.true(path.exists(), f"`{RUN}` did not create `summary.json` in the output folder.")
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise CheckFailed(f"`summary.json` is not valid JSON: {error}") from None
    expect_summary(saved, EXPECTED_SUMMARY, "the contents of summary.json")


@check("holdings.csv lists the 35 clean holdings by account and ticker", concept="py.files", feedback=OUTPUT)
def holdings_file(s):
    _, folder = run_real(s)
    table = read_table(folder / "holdings.csv", HOLDINGS_HEADER, "holdings.csv")
    expect.equal(len(table), 35, what="the number of rows in holdings.csv")
    found = [(row[0], row[1]) for row in table]
    wanted = [tuple(line.split(",")[:2]) for line in EXPECTED_HOLDINGS]
    expect.equal(sorted(found), sorted(wanted), what="the (account, ticker) pairs in holdings.csv")
    expect.equal(found, wanted, what="the order of (account, ticker) in holdings.csv")
    by_key = {(row[0], row[1]): row for row in table}
    row = by_key[("VH-1001", "ALD")]
    expect.close(float(row[2]), 12000.0, tol=1e-6, what="the quantity of VH-1001 ALD in holdings.csv")
    expect.close(float(row[3]), 66.43, tol=1e-6, what="the price of VH-1001 ALD in holdings.csv")
    expect.equal(row[4], "USD", what="the currency of VH-1001 ALD in holdings.csv")
    expect.equal(by_key[("VH-1001", "SLP")][4], "EUR", what="the currency of VH-1001 SLP in holdings.csv")


@check(
    "holdings.csv values every holding in US dollars and weights it within its account",
    category="numerical",
    concept="py.fstrings",
    feedback=OUTPUT + " " + WEIGHTS,
)
def holdings_values(s):
    _, folder = run_real(s)
    table = read_table(folder / "holdings.csv", HOLDINGS_HEADER, "holdings.csv")
    by_key = {(row[0], row[1]): row for row in table}
    totals = {}
    for line in EXPECTED_HOLDINGS:
        account, ticker, value, weight = line.split(",")
        expect.true((account, ticker) in by_key, f"holdings.csv has no row for {account} {ticker}.")
        row = by_key[(account, ticker)]
        expect.true(
            re.fullmatch(r"\d+\.\d{2}", row[5]) is not None,
            f"market_value_usd for {account} {ticker} is written as {row[5]!r}. Write amounts with exactly two decimal places.",
        )
        expect.true(
            re.fullmatch(r"\d\.\d{6}", row[6]) is not None,
            f"weight for {account} {ticker} is written as {row[6]!r}. Write weights as decimals with exactly six decimal places.",
        )
        expect.close(float(row[5]), float(value), tol=0.011, what=f"market_value_usd of {account} {ticker} in holdings.csv")
        expect.close(float(row[6]), float(weight), tol=1.5e-6, what=f"weight of {account} {ticker} in holdings.csv")
        totals[account] = totals.get(account, 0.0) + float(row[6])
    for account, total in totals.items():
        expect.close(total, 1.0, tol=0.00002, what=f"the sum of the weights of {account} in holdings.csv")


@check(
    "rejects.csv shows every rejected row as it arrived, with its line and reason",
    concept="py.csv_json",
    feedback="The rejects file is what someone will work from to chase the custodian. It needs the "
    "line number, the six fields exactly as they arrived (not cleaned, not converted) and the reason, "
    "in the order of the original file.",
)
def rejects_file(s):
    _, folder = run_real(s)
    table = read_table(folder / "rejects.csv", REJECTS_HEADER, "rejects.csv")
    expect.equal(len(table), 12, what="the number of rows in rejects.csv")
    expect.equal([row[0] for row in table], [row[0] for row in EXPECTED_REJECTS], what="the line numbers in rejects.csv")
    for found, wanted in zip(table, EXPECTED_REJECTS):
        expect.equal(found, wanted, what=f"the row of rejects.csv for line {wanted[0]}")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.pathlib",
    feedback="A hidden case gives an output folder several levels deep that does not exist yet, as a "
    "`pathlib.Path`, and then runs the load a second time into the same folder. Create the folder and "
    "its parents if they are missing, and write each file afresh: a second run must replace the first, "
    "not add to it.",
)
def output_folder(s):
    folder = Path("loads") / "2026-11-30" / "morning"
    for _ in range(2):
        summary = s.call("run_ingestion", Path("positions.csv"), Path("universe.csv"), Path("fx_rates.json"), folder)
    expect_summary(summary, EXPECTED_SUMMARY, "run_ingestion")
    expect.equal(len(read_table(folder / "holdings.csv", HOLDINGS_HEADER, "holdings.csv")), 35, what="rows")
    expect.equal(len(read_table(folder / "rejects.csv", REJECTS_HEADER, "rejects.csv")), 12, what="rows")
    expect.true((folder / "summary.json").exists(), "summary.json missing")
    expect_summary(json.loads((folder / "summary.json").read_text(encoding="utf-8")), EXPECTED_SUMMARY, "summary.json")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.exceptions",
    feedback="A hidden case runs the load with an input that cannot be trusted: a truncated export, a "
    "rate file with a bad rate, a file that is missing. The error must reach the caller (ValueError or "
    "FileNotFoundError, as in part 1) and no output file may be written. Read and validate everything "
    "before you create anything: a holdings file from half a load is worse than none.",
)
def stops_before_writing(s):
    function = s.fn("run_ingestion")
    lines = Path("positions.csv").read_text(encoding="utf-8").splitlines()
    Path("truncated.csv").write_text("\n".join(lines[:20]) + "\n", encoding="utf-8")
    Path("bad_rates.json").write_text(json.dumps({"base": "USD", "rates": {"USD": 1.0, "GBP": 0, "EUR": 1.084, "ZAR": 0.0552}}), encoding="utf-8")
    attempts = [
        (ValueError, ("truncated.csv", "universe.csv", "fx_rates.json", "failed_a")),
        (ValueError, ("positions.csv", "universe.csv", "bad_rates.json", "failed_b")),
        (FileNotFoundError, ("positions.csv", "universe.csv", "fx_rates_missing.json", "failed_c")),
        (FileNotFoundError, ("positions.csv", "universe_missing.csv", "fx_rates.json", "failed_d")),
    ]
    for error_type, arguments in attempts:
        expect.raises(error_type, function, *arguments)
        folder = Path(arguments[3])
        written = [path.name for path in folder.glob("*")] if folder.exists() else []
        expect.true(not written, "files were written")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="py.float_precision",
    feedback="A hidden case checks the arithmetic at its edges. Totals are rounded to two decimal "
    "places once, at the end: the grand total is the rounded sum of every holding, which is not always "
    "the sum of the rounded account totals. A load in which every row is rejected still balances; it "
    "has no accounts, a total of zero, and a holdings file with a header and no rows.",
)
def totals_and_empty(s):
    holdings = [holding("VH-1001", "ALD", 100.004), holding("VH-1003", "RVD", 200.004), holding("VH-1001", "NGB", 50.0)]
    summary = s.call("reconcile", [{"line": 2}, {"line": 3}, {"line": 4}], holdings, [])
    expect_summary(
        summary,
        {"rows_read": 3, "accepted": 3, "rejected": 0, "balanced": True, "reasons": {},
         "accounts": {"VH-1001": 150.0, "VH-1003": 200.0}, "total_market_value_usd": 350.01},
        "reconcile",
    )
    Path("all_bad.csv").write_text(
        "account,ticker,quantity,price,currency,market_value\n"
        "VH-1001,HLX,10000,12.50,USD,125000.00\n"
        "VH-1001,ALD,n/a,66.43,USD,0.00\n"
        "TRAILER,2\n",
        encoding="utf-8",
    )
    summary = s.call("run_ingestion", "all_bad.csv", "universe.csv", "fx_rates.json", "all_bad_output")
    expect_summary(
        summary,
        {"rows_read": 2, "accepted": 0, "rejected": 2, "balanced": True,
         "reasons": {"unknown ticker": 1, "bad quantity": 1}, "accounts": {}, "total_market_value_usd": 0.0},
        "run_ingestion",
    )
    expect.equal(read_table(Path("all_bad_output") / "holdings.csv", HOLDINGS_HEADER, "holdings.csv"), [], what="rows")
    expect.equal(len(read_table(Path("all_bad_output") / "rejects.csv", REJECTS_HEADER, "rejects.csv")), 2, what="rows")
