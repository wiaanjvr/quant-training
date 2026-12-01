import re

from qcheck import check, expect


def _clean(statement):
    """A statement in lower case, without comments, with runs of whitespace collapsed."""
    text = re.sub(r"--[^\n]*|/\*.*?\*/", " ", statement, flags=re.S)
    return re.sub(r"\s+", " ", text).strip().lower()


def _statements(s):
    return [_clean(st) for st in s.statements]


@check("Compared a ticker with = NULL and got nothing back")
def e1(s):
    expect.true(s.result is not None, "Run a SELECT.")
    expect.true(any(re.search(r"ticker\s*=\s*null", st) for st in _statements(s)), "Use `ticker = NULL` in WHERE.")
    expect.true(len(s.result) == 0, "The query should return no rows.")


@check("Watched one NULL in a NOT IN list empty the result")
def e2(s):
    expect.true(s.result is not None, "Run a SELECT.")
    expect.true(any(re.search(r"not\s+in\s*\([^)]*\bnull\b", st) for st in _statements(s)), "Put NULL in a NOT IN list.")
    expect.true(len(s.result) == 0, "The query should return no rows.")


@check("Saw WHERE use the column instead of an alias with the same name")
def e3(s):
    expect.true(s.result is not None, "Run a SELECT.")
    expect.true(
        any(re.search(r"as\s+market_value\b.*\bwhere\b.*\bmarket_value\s*>", st) for st in _statements(s)),
        "Alias a computed column as market_value and filter on market_value in WHERE.",
    )
    values = s.result.column("market_value")
    expect.true(bool(values) and all(isinstance(v, (int, float)) for v in values), "The result needs market_value figures.")
    expect.true(max(values) < 1000 and min(values) <= 3, "Some of the values in millions should be at or below 3.")


@check("Sorted before limiting")
def e4(s):
    expect.true(s.result is not None, "Run a SELECT.")
    expect.true(
        any(re.search(r"from clients\b.*\border by onboarded desc\b.*\blimit 5\b", st) for st in _statements(s)),
        "Query clients with ORDER BY onboarded DESC and LIMIT 5.",
    )
    expect.true(len(s.result) == 5 and s.result.rows[0][0] == "C041", "The newest client, C041, should come first.")
