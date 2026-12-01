from qcheck import check, expect


def plan_text(s):
    """The detail column of the last query, if the last query was an EXPLAIN QUERY PLAN."""
    if s.result is None or "detail" not in [c.lower() for c in s.result.columns]:
        return ""
    return " | ".join(str(value) for value in s.result.column("detail"))


def index_columns(s, table):
    rows = s.query(
        "SELECT m.name, ii.name FROM sqlite_master AS m, pragma_index_info(m.name) AS ii "
        "WHERE m.type = 'index' AND m.tbl_name = ? ORDER BY m.name, ii.seqno",
        (table,),
    ).rows
    found = {}
    for name, column in rows:
        found.setdefault(name, []).append(column)
    return found


def ticker_index(s):
    return any(cols[:2] == ["ticker", "date"] for cols in index_columns(s, "prices").values())


@check("An index on (ticker, date) turned the date-only search into a ticker search")
def e1(s):
    expect.true(ticker_index(s), "an index on prices (ticker, date) should exist")
    expect.true("ticker=?" in plan_text(s), "the plan should search by ticker")


@check("A function on the column stopped the index being used")
def e2(s):
    expect.true(ticker_index(s), "an index on prices (ticker, date) should exist")
    expect.true("upper(ticker" in " ".join(s.source.lower().split()), "the query should use upper(ticker)")
    plan = plan_text(s)
    expect.true(plan and "ticker=?" not in plan, "the plan should no longer search by ticker")


@check("A covering index answered the query without reading the table")
def e3(s):
    plan = plan_text(s)
    expect.true("COVERING INDEX" in plan and "ticker=?" in plan, "the plan should use a covering index on ticker")


@check("dbstat showed what the index costs in storage")
def e4(s):
    expect.true(s.result is not None and "dbstat" in s.source.lower(), "the last query should read dbstat")
    names = {str(row[0]) for row in s.result.rows}
    created = set(index_columns(s, "prices")) - {"sqlite_autoindex_prices_1"}
    expect.true(bool(created & names), "the result should list your index")
