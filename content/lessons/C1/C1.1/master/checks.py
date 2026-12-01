from qcheck import check, expect

DAYS = ["2026-06-10", "2026-06-11", "2026-06-12", "2026-06-15", "2026-06-16", "2026-06-17"]
CLOSES = {
    "PLW": dict(zip(DAYS, [30.63, 30.39, 30.21, 15.16, 14.73, 14.69])),
    "BWS": dict(zip(DAYS, [10.40, 10.47, 10.52, 10.31, 10.44, 10.58])),
    "TRS": dict(zip(DAYS, [9.12, 9.05, 8.97, 8.90, 8.81, 8.86])),
    "STC": dict(zip(DAYS, [10.95, 10.99, 10.90, 10.86, 10.93, 10.97])),
}
SHARES = {"PLW": 18.4, "BWS": 189.7923, "TRS": 165.1755, "STC": 312.4492}
SPLITS = {"PLW": ("2026-06-15", 2)}


def chained_price_index(closes, splits, base):
    """Chain-linked: each day's change is today's sum over yesterday's sum in today's shares."""
    days = sorted(next(iter(closes.values())))
    level, out = base, {days[0]: base}
    for a, b in zip(days, days[1:]):
        k = {t: r for t, (d, r) in splits.items() if d == b}
        level *= sum(closes[t][b] for t in closes) / sum(closes[t][a] / k.get(t, 1) for t in closes)
        out[b] = level
    return out


def adjusted_cap_index(closes, shares, splits, base):
    """Back-adjusted prices times the final share counts: the same caps, computed another way."""
    days = sorted(next(iter(closes.values())))
    final = {t: shares[t] * (splits[t][1] if t in splits and days[0] < splits[t][0] <= days[-1] else 1) for t in closes}

    def adjusted(t, d):
        if t in splits and days[0] < splits[t][0] <= days[-1] and d < splits[t][0]:
            return closes[t][d] / splits[t][1]
        return closes[t][d]

    caps = {d: sum(adjusted(t, d) * final[t] for t in closes) for d in days}
    return {d: base * caps[d] / caps[days[0]] for d in days}


def copy(closes):
    return {t: dict(v) for t, v in closes.items()}


def close_dicts(actual, expected, what):
    expect.true(isinstance(actual, dict), f"`{what}` should return a dict from date to level.")
    expect.equal(sorted(actual), sorted(expected), what=f"the dates in {what}")
    for day, level in expected.items():
        expect.close(actual[day], level, kind="closed_form", what=f"{what}['{day}']")


@check("Capitalisation weights", concept="fin.equity",
       feedback="A company's weight is its market cap (price times shares in issue) over the total of all four.")
def weights(s):
    prices = {t: CLOSES[t]["2026-06-12"] for t in CLOSES}
    result = s.call("cap_weights", prices, SHARES)
    caps = {t: prices[t] * SHARES[t] for t in prices}
    for ticker in prices:
        expect.close(result[ticker], caps[ticker] / sum(caps.values()), kind="closed_form", what=f"cap_weights(...)['{ticker}']")
    expect.close(sum(result.values()), 1.0, kind="closed_form", what="the sum of the weights")


@check("A split does not change a capitalisation weight", category="edge", concept="fin.corporate_actions")
def weights_split(s):
    prices = {t: CLOSES[t]["2026-06-12"] for t in CLOSES}
    after_prices = dict(prices, PLW=prices["PLW"] / 2)
    after_shares = dict(SHARES, PLW=SHARES["PLW"] * 2)
    before = s.call("cap_weights", prices, SHARES)
    after = s.call("cap_weights", after_prices, after_shares)
    expect.close(after["PLW"], before["PLW"], kind="closed_form", what="Pellow's weight after a 2-for-1 split")


@check("The price-weighted index starts at the base and is continuous across the split", concept="fin.indices",
       feedback="On the ex-date, rescale the divisor by the sum of yesterday's closes in new shares over the same sum in old shares.")
def price_index(s):
    close_dicts(s.call("price_weighted_index", copy(CLOSES), dict(SPLITS)), chained_price_index(CLOSES, SPLITS, 100.0), "price_weighted_index(closes, splits)")


@check("The capitalisation-weighted index counts the new shares", concept="fin.indices",
       feedback="Total market cap is price times shares in issue for each company; after the ex-date Pellow has twice as many shares.")
def cap_index(s):
    close_dicts(s.call("cap_weighted_index", copy(CLOSES), dict(SHARES), dict(SPLITS)), adjusted_cap_index(CLOSES, SHARES, SPLITS, 100.0), "cap_weighted_index(closes, shares, splits)")


@check("A split on a quiet day moves neither index", category="edge", concept="fin.corporate_actions",
       feedback="If every company's value is unchanged on the ex-date, both levels must be unchanged too.")
def quiet_split(s):
    quiet = {"AAA": {"2026-01-05": 40.0, "2026-01-06": 40.0, "2026-01-07": 20.0}, "BBB": {"2026-01-05": 10.0, "2026-01-06": 10.0, "2026-01-07": 10.0}}
    splits = {"AAA": ("2026-01-07", 2)}
    price = s.call("price_weighted_index", copy(quiet), dict(splits))
    cap = s.call("cap_weighted_index", copy(quiet), {"AAA": 5.0, "BBB": 20.0}, dict(splits))
    expect.close(price["2026-01-07"], 100.0, kind="closed_form", what="the price-weighted level on a quiet ex-date")
    expect.close(cap["2026-01-07"], 100.0, kind="closed_form", what="the capitalisation-weighted level on a quiet ex-date")


@check("The base is a parameter", category="edge", concept="fin.indices")
def base(s):
    levels = s.call("price_weighted_index", copy(CLOSES), dict(SPLITS), base=1000.0)
    expect.close(levels["2026-06-10"], 1000.0, kind="closed_form", what="price_weighted_index(..., base=1000.0)['2026-06-10']")
    levels = s.call("cap_weighted_index", copy(CLOSES), dict(SHARES), dict(SPLITS), base=1000.0)
    expect.close(levels["2026-06-17"], adjusted_cap_index(CLOSES, SHARES, SPLITS, 1000.0)["2026-06-17"], kind="closed_form", what="cap_weighted_index(..., base=1000.0)['2026-06-17']")


@check("The inputs are not changed", category="quality", concept="py.dicts")
def no_mutation(s):
    s.expect_no_mutation("price_weighted_index", copy(CLOSES), dict(SPLITS))
    s.expect_no_mutation("cap_weighted_index", copy(CLOSES), dict(SHARES), dict(SPLITS))


OTHER = {
    "KEL": {"2026-03-02": 0.84, "2026-03-03": 0.86, "2026-03-04": 8.71, "2026-03-05": 8.66},
    "MOR": {"2026-03-02": 61.0, "2026-03-03": 60.2, "2026-03-04": 61.5, "2026-03-05": 20.6},
    "NAS": {"2026-03-02": 14.2, "2026-03-03": 14.5, "2026-03-04": 14.4, "2026-03-05": 14.9},
}
OTHER_SHARES = {"KEL": 900.0, "MOR": 12.0, "NAS": 40.0}
OTHER_SPLITS = {"KEL": ("2026-03-04", 0.1), "MOR": ("2026-03-05", 3)}


@check("Hidden check", hidden=True, concept="fin.indices",
       feedback="Another basket, with a 1-for-10 reverse split (ratio 0.1) and a 3-for-1 split on different days. The divisor rule and the share counts must work for any ratio, above or below one.")
def hidden_reverse(s):
    close_dicts(s.call("price_weighted_index", copy(OTHER), dict(OTHER_SPLITS)), chained_price_index(OTHER, OTHER_SPLITS, 100.0), "the hidden price-weighted index")
    close_dicts(s.call("cap_weighted_index", copy(OTHER), dict(OTHER_SHARES), dict(OTHER_SPLITS)), adjusted_cap_index(OTHER, OTHER_SHARES, OTHER_SPLITS, 100.0), "the hidden capitalisation-weighted index")


@check("Hidden check", hidden=True, category="edge", concept="fin.indices",
       feedback="Two companies can split on the same day. The divisor must account for both at once.")
def hidden_same_day(s):
    same_day = {"KEL": ("2026-03-04", 0.1), "NAS": ("2026-03-04", 2)}
    closes = copy(OTHER)
    closes["NAS"] = {"2026-03-02": 14.2, "2026-03-03": 14.5, "2026-03-04": 7.3, "2026-03-05": 7.4}
    closes["MOR"] = {"2026-03-02": 61.0, "2026-03-03": 60.2, "2026-03-04": 61.5, "2026-03-05": 61.9}
    close_dicts(s.call("price_weighted_index", copy(closes), dict(same_day)), chained_price_index(closes, same_day, 100.0), "the hidden price-weighted index")
