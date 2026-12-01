from qcheck import check, expect

START, END = "2025-10-30", "2026-10-30"


def raw_route(closes, actions, start, end):
    """Independent of adjusted series: on an ex-date, the day's factor is (k * P_t + D_t) / P_(t-1)."""
    splits = {a["ex_date"]: a["value"] for a in actions if a["action"] == "split"}
    dividends = {a["ex_date"]: a["value"] for a in actions if a["action"] == "dividend"}
    days = [d for d in sorted(closes) if start <= d <= end]
    price = total = 1.0
    for a, b in zip(days, days[1:]):
        k = splits.get(b, 1.0)
        price *= k * closes[b] / closes[a]
        total *= (k * closes[b] + dividends.get(b, 0.0)) / closes[a]
    return price - 1, total - 1


def files(s):
    closes = s.call("load_closes", "pellow_prices.csv")
    actions = s.call("load_actions", "pellow_actions.csv")
    return closes, actions


@check("The price file loads as a dict of floats", concept="py.dicts",
       feedback="Each row becomes one entry: the date as the key, the close converted with float().")
def loads_closes(s):
    closes = s.call("load_closes", "pellow_prices.csv")
    expect.true(isinstance(closes, dict), "`load_closes(...)` should return a dict.")
    expect.equal(len(closes), 262, what="len(load_closes('pellow_prices.csv'))")
    expect.is_type(closes["2026-06-12"], float, what="load_closes(...)['2026-06-12']")
    expect.close(closes["2026-06-15"], 15.16, kind="closed_form", what="load_closes(...)['2026-06-15']")


@check("The actions file loads in order, values as floats", concept="py.dicts")
def loads_actions(s):
    actions = s.call("load_actions", "pellow_actions.csv")
    expect.equal([a["ex_date"] for a in actions], ["2025-11-20", "2026-05-21", "2026-06-15", "2026-10-08"], what="the ex_dates from load_actions(...)")
    expect.equal(sorted(actions[2]), ["action", "ex_date", "value"], what="the keys of each action")
    expect.is_type(actions[2]["value"], float, what="load_actions(...)[2]['value']")


@check("Shares and holding values follow the split", concept="fin.corporate_actions",
       feedback="A 2-for-1 split doubles the shares held; the value at each date is the shares held then times that day's printed close.")
def shares_and_values(s):
    closes, actions = files(s)
    report = s.call("holding_report", closes, actions, 4_000, START, END)
    expect.close(report["shares_end"], 8_000, kind="closed_form", what="report['shares_end']")
    expect.close(report["value_start"], 93_600.0, kind="money", what="report['value_start']")
    expect.close(report["value_end"], 109_600.0, kind="money", what="report['value_end']")


@check("Dividend cash uses the shares held on each ex-date", concept="fin.total_return",
       feedback="The October dividend was paid on 8,000 shares, the two before the split on 4,000.")
def cash(s):
    closes, actions = files(s)
    report = s.call("holding_report", closes, actions, 4_000, START, END)
    expect.close(report["dividend_cash"], 4_000 * 0.21 + 4_000 * 0.34 + 8_000 * 0.12, kind="money", what="report['dividend_cash']")


@check("The price return sees through the split", concept="fin.corporate_actions",
       feedback="Compare closes in the same units. A price return near -41% is the naive comparison of an old share with a new one.")
def price(s):
    closes, actions = files(s)
    expected, _ = raw_route(closes, actions, START, END)
    report = s.call("holding_report", closes, actions, 4_000, START, END)
    expect.close(report["price_return"], expected, kind="closed_form", what="report['price_return']")


@check("The total return reinvests every dividend, adjusted for the split", concept="fin.total_return",
       feedback="Dividends paid before the split were per old share: in today's shares they are half as large.")
def total(s):
    closes, actions = files(s)
    _, expected = raw_route(closes, actions, START, END)
    report = s.call("holding_report", closes, actions, 4_000, START, END)
    expect.close(report["total_return"], expected, kind="closed_form", what="report['total_return']")


@check("The letter line is exactly as specified", category="quality", concept="py.fstrings",
       feedback="Returns with a sign and one decimal place (`:+.1%`), shares with thousands separators, the value to the penny with separators.")
def line(s):
    closes, actions = files(s)
    report = s.call("holding_report", closes, actions, 4_000, START, END)
    expect.equal(report["line"], "Pellow Instruments: price return +17.1%, total return +20.5%, 8,000 shares worth GBP 109,600.00", what="report['line']")


@check("The input closes are not changed", category="quality", concept="py.dicts")
def no_mutation(s):
    closes, actions = files(s)
    s.expect_no_mutation("holding_report", closes, actions, 4_000, START, END)


HOLDING = {
    "2026-01-05": 45.00, "2026-01-06": 45.60, "2026-01-07": 30.70, "2026-01-08": 30.20,
    "2026-01-09": 29.90, "2026-01-12": 120.40, "2026-01-13": 121.10, "2026-01-14": 120.80,
}
ACTIONS = [
    {"ex_date": "2026-01-02", "action": "dividend", "value": 0.50},
    {"ex_date": "2026-01-06", "action": "dividend", "value": 0.30},
    {"ex_date": "2026-01-07", "action": "split", "value": 1.5},
    {"ex_date": "2026-01-09", "action": "dividend", "value": 0.20},
    {"ex_date": "2026-01-12", "action": "split", "value": 0.25},
    {"ex_date": "2026-01-14", "action": "dividend", "value": 0.60},
    {"ex_date": "2026-02-02", "action": "split", "value": 2.0},
]


@check("Hidden check", hidden=True, concept="fin.corporate_actions",
       feedback="Another holding: two splits in the window (one of them a reverse split) and actions outside it. Each split must adjust everything before it, closes and dividends alike, and only actions inside the window count.")
def hidden_returns(s):
    price_expected, total_expected = raw_route(HOLDING, ACTIONS, "2026-01-05", "2026-01-14")
    report = s.call("holding_report", dict(HOLDING), [dict(a) for a in ACTIONS], 1_200, "2026-01-05", "2026-01-14")
    expect.close(report["price_return"], price_expected, kind="closed_form", what="the hidden holding's price return")
    expect.close(report["total_return"], total_expected, kind="closed_form", what="the hidden holding's total return")


@check("Hidden check", hidden=True, category="edge", concept="fin.total_return",
       feedback="Shares change only at splits inside the window, and cash comes only from dividends inside it, on the shares held at the time.")
def hidden_cash(s):
    report = s.call("holding_report", dict(HOLDING), [dict(a) for a in ACTIONS], 1_200, "2026-01-05", "2026-01-14")
    expect.close(report["shares_end"], 1_200 * 1.5 * 0.25, kind="closed_form", what="the hidden holding's shares_end")
    expected_cash = 0.30 * 1_200 + 0.20 * 1_800 + 0.60 * 450
    expect.close(report["dividend_cash"], expected_cash, kind="money", what="the hidden holding's dividend_cash")
