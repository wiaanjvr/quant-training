from qcheck import check, expect

RAW_TOTAL = 1_222_728_145.15  # every currency added as if it were one
USD_TOTAL = 491_670_604.90  # converted at the rates of 30 October 2026
FANNED_USD = 1_472_792_567.26  # converted, then multiplied by the 2026 fee rows
FANNED_RAW = 3_665_965_188.02  # the same join on the unconverted values
MULTI_CURRENCY_FAMILIES = 23


def numbers(s):
    if s.result is None:
        return []
    return [v for row in s.result.rows for v in row if isinstance(v, (int, float)) and not isinstance(v, bool)]


def column_sums(s):
    """The total of each numeric column of the last result."""
    if s.result is None or not s.result.rows:
        return []
    sums = []
    for index in range(len(s.result.columns)):
        values = [row[index] for row in s.result.rows]
        numeric = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if numeric and len(numeric) == len([v for v in values if v is not None]):
            sums.append(sum(numeric))
    return sums


def near(values, target, tol=1.0):
    return any(abs(v - target) <= tol for v in values)


@check("One grand total across every currency")
def e1(s):
    expect.true(
        s.result is not None and len(s.result) == 1 and near(numbers(s), RAW_TOTAL),
        "Return a single row whose total is SUM(h.market_value) over every holding.",
    )


@check("The holdings converted to US dollars before adding")
def e2(s):
    expect.true(near(column_sums(s), USD_TOTAL), "Sum market_value times the 30 October rate, with USD at 1.0.")


@check("The fee join multiplies the total")
def e3(s):
    sums = column_sums(s)
    expect.true(near(sums, FANNED_USD) or near(sums, FANNED_RAW), "Join the 2026 FEE transactions to the holdings.")


@check("Families with holdings in more than one currency, filtered with HAVING")
def e4(s):
    expect.true(
        s.result is not None and s.sql_uses("having") and len(s.result) == MULTI_CURRENCY_FAMILIES,
        "Group by family and keep groups with HAVING COUNT(DISTINCT a.currency) > 1.",
    )
