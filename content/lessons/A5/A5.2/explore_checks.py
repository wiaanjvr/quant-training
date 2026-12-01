import re

from qcheck import check, expect

NOT_HELD = {"ALD", "BSA", "EMW", "IRA", "JNF", "KSC", "LDR", "LKD", "MMU", "NGB", "PNF", "QLN", "THB"}
NEVER_TRADED = {"BSA", "EMW", "IRA", "JNF", "LDR", "LKD", "QLN"}


def _clean(statement):
    text = re.sub(r"--[^\n]*|/\*.*?\*/", " ", statement, flags=re.S)
    return re.sub(r"\s+", " ", text).strip().lower()


def _sql(s):
    return " ; ".join(_clean(st) for st in s.statements)


def _first_column(s):
    return {row[0] for row in s.result.rows} if s.result is not None and s.result.rows else set()


@check("An inner join dropped the dollar positions")
def e1(s):
    sql = _sql(s)
    expect.true(s.result is not None and len(s.result) > 0, "Run a SELECT that returns rows.")
    expect.true(re.search(r"\bjoin fx_rates\b", sql) is not None, "Join fx_rates.")
    expect.true(re.search(r"\b(left|full)( outer)? join fx_rates\b", sql) is None, "Use an inner join to fx_rates.")
    currencies = {c for c in s.result.column("currency")}
    expect.true("USD" not in currencies and len(s.result) < 28, "The dollar rows should have gone.")


@check("Joining on half a key multiplied the rows")
def e2(s):
    expect.true(s.result is not None, "Run a SELECT.")
    expect.true("fx_rates" in _sql(s), "Join fx_rates.")
    expect.true(len(s.result) > 1000, "The result should have thousands of rows.")


@check("Found the USD securities ACC0041 does not hold")
def e3(s):
    sql = _sql(s)
    expect.true("left join" in sql and "is null" in sql, "Use a LEFT JOIN and test for IS NULL.")
    expect.true(_first_column(s) == NOT_HELD and len(s.result) == len(NOT_HELD), "Return the 13 securities, ticker first.")


@check("Found the USD securities ACC0041 has never traded")
def e4(s):
    sql = _sql(s)
    expect.true("not exists" in sql, "Use NOT EXISTS.")
    expect.true(_first_column(s) == NEVER_TRADED and len(s.result) == len(NEVER_TRADED), "Return the seven securities, ticker first.")
