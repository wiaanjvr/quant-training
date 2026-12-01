import csv

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["adviser", "families", "accounts"]


def reference(client_rows, account_rows):
    adviser = {row["client_id"]: row["adviser"] for row in client_rows if row["segment"] == "UHNW"}
    families, accounts = {}, {}
    for client, name in adviser.items():
        families[name] = families.get(name, 0) + 1
    for row in account_rows:
        if row["client_id"] in adviser:
            name = adviser[row["client_id"]]
            accounts[name] = accounts.get(name, 0) + 1
    return sorted(((name, families[name], accounts.get(name, 0)) for name in families), key=lambda item: (-item[2], item[0]))


def read_rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def run(s, clients, accounts, what):
    try:
        result = s.fn("uhnw_by_adviser")(clients, accounts)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}; they are {list(result.columns)}.")
    return [(a, int(f), int(n)) for a, f, n in zip(result["adviser"], result["families"], result["accounts"])]


@check(
    "Families counted once each, accounts counted as accounts",
    concept="ds.pandas_merge",
    feedback="Joining families to accounts is one-to-many: a family with three accounts becomes three rows. "
    "Counting rows after the join counts accounts; count distinct `client_id` values (`nunique`) for "
    "families.",
)
def counts(s):
    expected = reference(read_rows("clients.csv"), read_rows("accounts.csv"))
    got = run(s, pd.read_csv("clients.csv"), pd.read_csv("accounts.csv"), "uhnw_by_adviser(clients, accounts)")
    expect.equal(sorted(got), sorted(expected), what="the (adviser, families, accounts) rows")


@check(
    "Only UHNW families, sorted by accounts, ties by adviser",
    concept="ds.pandas_filtering",
    feedback="Filter the clients with `clients[\"segment\"] == \"UHNW\"` before joining, then "
    "`sort_values([\"accounts\", \"adviser\"], ascending=[False, True], ignore_index=True)`.",
)
def order(s):
    expected = reference(read_rows("clients.csv"), read_rows("accounts.csv"))
    got = run(s, pd.read_csv("clients.csv"), pd.read_csv("accounts.csv"), "uhnw_by_adviser(clients, accounts)")
    expect.equal(got, expected, what="the rows, in order")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_merge",
    feedback="A hidden client list has an adviser whose only families are HNW, an UHNW family with a single "
    "account, and two advisers tied on accounts. HNW families do not count at all; ties are broken by the "
    "adviser's name.",
)
def small_book(s):
    clients = pd.DataFrame(
        {
            "client_id": ["C1", "C2", "C3", "C4"],
            "name": ["A", "B", "C", "D"],
            "segment": ["UHNW", "HNW", "UHNW", "UHNW"],
            "base_currency": ["GBP"] * 4,
            "risk_profile": ["balanced"] * 4,
            "onboarded": ["2020-01-01"] * 4,
            "adviser": ["Zed Ward", "Amy Bell", "Amy Bell", "Zed Ward"],
        }
    )
    accounts = pd.DataFrame(
        {
            "account_id": ["A1", "A2", "A3", "A4", "A5", "A6"],
            "client_id": ["C1", "C2", "C2", "C3", "C3", "C4"],
            "account_type": ["trust"] * 6,
            "currency": ["GBP"] * 6,
            "opened": ["2020-01-01"] * 6,
        }
    )
    got = run(s, clients, accounts, "uhnw_by_adviser(...)")
    expect.equal(got, [("Amy Bell", 1, 2), ("Zed Ward", 2, 2)], what="the rows")
