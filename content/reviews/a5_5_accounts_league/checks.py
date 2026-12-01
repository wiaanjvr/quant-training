import sqlite3

import pandas as pd

from qcheck import CheckFailed, check, expect

COLUMNS = ["adviser", "client", "accounts", "place"]
# Camille's own clients, counted and ranked by hand.
CAMILLE = [
    ("Camille Laurent", "Hartwell Family Office", 3, 1),
    ("Camille Laurent", "Okafor Family Trust", 3, 1),
    ("Camille Laurent", "Lindqvist Foundation", 2, 3),
    ("Camille Laurent", "Marchetti Family Office", 2, 3),
    ("Camille Laurent", "Vale Charitable Foundation", 1, 5),
]


def reference(s):
    connection = sqlite3.connect(s.reference_path)
    try:
        clients = pd.read_sql_query("SELECT client_id, name AS client, adviser FROM clients", connection)
        accounts = pd.read_sql_query("SELECT client_id FROM accounts", connection)
    finally:
        connection.close()
    counts = accounts.groupby("client_id").size().rename("accounts").reset_index()
    table = clients.merge(counts, on="client_id")
    table["place"] = table.groupby("adviser")["accounts"].rank(method="min", ascending=False).astype(int)
    table = table.sort_values(["adviser", "place", "client"])
    return [(str(r.adviser), str(r.client), int(r.accounts), int(r.place)) for r in table.itertuples()]


def mine(s):
    if s.result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    names = [c.lower() for c in s.result.columns]
    expect.true(names == COLUMNS, f"Your result has the columns ({', '.join(s.result.columns)}); Camille asked for ({', '.join(COLUMNS)}).")
    return [tuple(row) for row in s.result.rows]


@check("Camille's own clients, ranked by hand", concept="sql.window_ranking",
       feedback="Two families with three accounts share first place, so the next family is third: `RANK()`, "
       "partitioned by adviser, ordered by the count from most to fewest.")
def camille(s):
    rows = [row for row in mine(s) if row[0] == "Camille Laurent"]
    expect.equal(rows, CAMILLE, what="the rows for Camille Laurent's clients")


@check("Every adviser's clients, ranked separately", concept="sql.window_ranking",
       feedback="Places restart at 1 for each adviser, which takes `PARTITION BY adviser`. Equal counts share a "
       "place and the next is skipped.")
def every_adviser(s):
    got, want = mine(s), reference(s)
    expect.equal(len(got), len(want), what="the number of clients in your result")
    places = {(row[0], row[1]): row[3] for row in got}
    for adviser, client, accounts, place in want:
        expect.true(
            places.get((adviser, client)) == place,
            f"{client} ({adviser}, {accounts} accounts) has place {places.get((adviser, client))}; it should be {place}.",
        )


@check("The whole table, in the requested order", concept="sql.window_ranking",
       feedback="Order by adviser, then place, then client name. The ORDER BY inside OVER ranks; only the "
       "query's own ORDER BY sorts the result.")
def ordered(s):
    s.expect_result(rows=reference(s), columns=COLUMNS, ordered=True)
