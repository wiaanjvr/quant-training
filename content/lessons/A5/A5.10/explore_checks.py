from qcheck import check, expect


def size(value):
    """A count given as a number, or as the rows of a DataFrame or list."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    try:
        return len(value)
    except TypeError:
        return None


@check("the stale threshold lowered until a genuine run appears")
def e1(s):
    runs = s.var("runs")
    tickers = set(getattr(runs, "ticker", []))
    expect.true("QWL" in tickers and "HVU" in tickers, "set `MIN_DAYS = 3` and run: `runs` should then list two tickers")


@check("the missing rows counted against a calendar")
def e2(s):
    expect.true(size(s.var("missing")) == 15, "`missing` should hold the 15 (weekday, ticker) pairs with no line, or their count")


@check("the feed reconciled with the firm's own prices")
def e3(s):
    expect.true(size(s.var("breaks")) == 138, "`breaks` should hold the 138 lines whose close differs from firm.prices by more than 0.005, or their count")
