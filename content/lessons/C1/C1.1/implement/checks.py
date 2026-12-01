from qcheck import check, expect

CLOSES = {"2026-06-11": 30.39, "2026-06-12": 30.21, "2026-06-15": 15.16, "2026-06-16": 14.73}


def reference_total(closes, dividends, start, end):
    days = [d for d in sorted(closes) if start <= d <= end]
    growth = 1.0
    for a, b in zip(days, days[1:]):
        growth *= (closes[b] + dividends.get(b, 0.0)) / closes[a]
    return growth - 1


@check("Closes before the ex-date are divided by the ratio", concept="fin.corporate_actions",
       feedback="Only dates before the ex-date are in old shares. The ex-date's close is already in new shares.")
def adjusts(s):
    adjusted = s.call("split_adjusted", dict(CLOSES), "2026-06-15", 2)
    expect.true(isinstance(adjusted, dict), "`split_adjusted(...)` should return a dict.")
    expect.equal(sorted(adjusted), sorted(CLOSES), what="the dates in split_adjusted(...)")
    expect.close(adjusted["2026-06-11"], 15.195, kind="closed_form", what="split_adjusted(...)['2026-06-11']")
    expect.close(adjusted["2026-06-12"], 15.105, kind="closed_form", what="split_adjusted(...)['2026-06-12']")


@check("The ex-date and later closes are left as printed", category="edge", concept="fin.corporate_actions")
def ex_date_kept(s):
    adjusted = s.call("split_adjusted", dict(CLOSES), "2026-06-15", 2)
    expect.close(adjusted["2026-06-15"], 15.16, kind="closed_form", what="split_adjusted(...)['2026-06-15']")
    expect.close(adjusted["2026-06-16"], 14.73, kind="closed_form", what="split_adjusted(...)['2026-06-16']")


@check("Any ratio works: 3-for-2 and a 1-for-10 reverse split", concept="fin.corporate_actions",
       feedback="Divide by the ratio whatever it is. A reverse split has a ratio below one, so old prices rise.")
def ratios(s):
    three_for_two = s.call("split_adjusted", {"2026-01-05": 45.0, "2026-01-06": 30.4}, "2026-01-06", 1.5)
    expect.close(three_for_two["2026-01-05"], 30.0, kind="closed_form", what="split_adjusted({...}, '2026-01-06', 1.5)['2026-01-05']")
    reverse = s.call("split_adjusted", {"2026-03-02": 0.42, "2026-03-03": 4.31}, "2026-03-03", 0.1)
    expect.close(reverse["2026-03-02"], 4.2, kind="closed_form", what="split_adjusted({...}, '2026-03-03', 0.1)['2026-03-02']")


@check("A split outside the history adjusts everything or nothing", category="edge", concept="fin.corporate_actions")
def outside(s):
    after_all = s.call("split_adjusted", dict(CLOSES), "2026-07-01", 2)
    expect.close(after_all["2026-06-16"], 14.73 / 2, kind="closed_form", what="split_adjusted(..., '2026-07-01', 2)['2026-06-16']")
    before_all = s.call("split_adjusted", dict(CLOSES), "2026-01-01", 2)
    expect.close(before_all["2026-06-11"], 30.39, kind="closed_form", what="split_adjusted(..., '2026-01-01', 2)['2026-06-11']")


@check("The input dict is not changed", category="quality", concept="py.dicts",
       feedback="Build a new dict. Editing the caller's prices in place silently changes every other report that uses them.")
def no_mutation(s):
    s.expect_no_mutation("split_adjusted", dict(CLOSES), "2026-06-15", 2)


@check("With no dividends, total return is the price return", concept="fin.total_return")
def no_dividends(s):
    adjusted = {"2026-06-11": 15.195, "2026-06-12": 15.105, "2026-06-15": 15.16, "2026-06-16": 14.73}
    s.expect_call("total_return", adjusted, {}, "2026-06-11", "2026-06-16", returns=14.73 / 15.195 - 1, tol=1e-12)


@check("Dividends are reinvested on their ex-date", concept="fin.total_return",
       feedback="Each day's factor is (close plus that day's dividend) divided by the previous close; the factors multiply. Adding the dividends up at the end ignores reinvestment.")
def reinvested(s):
    closes = {"2026-01-05": 50.0, "2026-01-06": 49.0, "2026-01-07": 50.5, "2026-01-08": 51.0}
    dividends = {"2026-01-06": 1.0}
    expected = (49.0 + 1.0) / 50.0 * 50.5 / 49.0 * 51.0 / 50.5 - 1
    s.expect_call("total_return", closes, dividends, "2026-01-05", "2026-01-08", returns=expected, tol=1e-12)


@check("Dividends on the start date or outside the window are ignored", category="edge", concept="fin.total_return",
       feedback="A buyer at the start date's close has already missed a dividend that went ex that day, and dividends after the end date are not part of the period.")
def window(s):
    closes = {"2026-02-02": 20.0, "2026-02-03": 19.6, "2026-02-04": 20.2, "2026-02-05": 20.5}
    dividends = {"2026-02-02": 0.5, "2026-02-04": 0.3, "2026-02-05": 0.4, "2025-12-01": 0.2}
    expected = reference_total(closes, {"2026-02-04": 0.3}, "2026-02-02", "2026-02-04")
    s.expect_call("total_return", closes, dividends, "2026-02-02", "2026-02-04", returns=expected, tol=1e-12)


@check("Hidden check", hidden=True, category="correctness", concept="fin.total_return",
       feedback="Check two things: dates must be taken in time order, and every dividend in the window counts once, on its ex-date, inside that day's factor.")
def hidden(s):
    closes = {"2026-04-07": 8.31, "2026-04-01": 8.12, "2026-04-03": 8.40, "2026-04-02": 8.25, "2026-04-06": 8.05, "2026-04-08": 8.20}
    dividends = {"2026-04-03": 0.12, "2026-04-07": 0.05}
    expected = reference_total(closes, dividends, "2026-04-01", "2026-04-08")
    s.expect_call("total_return", closes, dividends, "2026-04-01", "2026-04-08", returns=expected, tol=1e-12)
