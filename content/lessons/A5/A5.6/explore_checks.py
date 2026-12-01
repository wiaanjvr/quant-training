from qcheck import check, expect


def _value(s, sql):
    rows = s.query(sql).rows
    return rows[0][0] if rows else None


@check("the update anomaly: one company, two sectors")
def e1(s):
    sectors = _value(s, "SELECT COUNT(DISTINCT sector) FROM coverage_sheet WHERE ticker = 'KMP'")
    expect.true(sectors is not None and sectors > 1, "update Kimber's sector on one row of `coverage_sheet` only")


@check("the primary key refused a second KMP")
def e2(s):
    message = (s.error or {}).get("message", "")
    expect.true(
        "constraint failed" in message and "companies" in message,
        "insert a second company with the ticker KMP into `companies`",
    )


@check("with foreign keys off, a result for a company that does not exist")
def e3(s):
    orphans = _value(s, "SELECT COUNT(*) FROM results WHERE ticker NOT IN (SELECT ticker FROM companies)")
    expect.true(orphans, "turn foreign keys off, then insert a result for a ticker that is not in `companies`")


@check("the figure as known before the restatement")
def e4(s):
    result = s.result
    expect.true(result is not None and len(result) > 0, "run the point-in-time query")
    lowered = [c.lower() for c in result.columns]
    expect.true("net_income_m" in lowered, "keep the `net_income_m` column in the point-in-time query")
    values = [row[lowered.index("net_income_m")] for row in result.rows]
    expect.true(341.95 in values and 303.31 not in values, "change the date in the point-in-time query to one before 4 November 2025")
