import csv

from qcheck import check, expect

ACCOUNTS = {"USD": (2_750_000, 2_970_000), "GBP": (640_000, 676_480), "ZAR": (18_500_000, 19_610_000)}
START, END = "2024-12-31", "2025-12-31"


def table():
    with open("fx_rates.csv", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by_currency = {}
    for row in rows:
        by_currency.setdefault(row["currency"], []).append((row["date"], float(row["usd_per_unit"])))
    return by_currency


def usd_on(by_currency, day, currency):
    """Independent lookup: walk the sorted history and keep the last rate not after day."""
    if currency == "USD":
        return 1.0
    found = None
    for d, rate in sorted(by_currency[currency]):
        if d > day:
            break
        found = rate
    return found


def reference(accounts, start, end, base):
    """Convert every value to base money directly, then take returns of money."""
    t = table()
    out, s0, s1 = {}, 0.0, 0.0
    for ccy, (v0, v1) in accounts.items():
        m0 = v0 * usd_on(t, start, ccy) / usd_on(t, start, base)
        m1 = v1 * usd_on(t, end, ccy) / usd_on(t, end, base)
        unit = (usd_on(t, end, ccy) / usd_on(t, end, base)) / (usd_on(t, start, ccy) / usd_on(t, start, base)) - 1
        out[ccy] = {"local": v1 / v0 - 1, "currency": unit, "base": m1 / m0 - 1, "start": m0, "end": m1}
        s0, s1 = s0 + m0, s1 + m1
    out["total"] = {"start": s0, "end": s1, "base": s1 / s0 - 1}
    return out


def run(s, accounts=ACCOUNTS, start=START, end=END, base="ZAR"):
    rates = s.call("load_rates", "fx_rates.csv")
    if base == "ZAR":
        return s.call("statement", {k: tuple(v) for k, v in accounts.items()}, rates, start, end)
    return s.call("statement", {k: tuple(v) for k, v in accounts.items()}, rates, start, end, base=base)


@check("The rates load into a dict keyed by (date, currency) tuples", concept="py.tuples",
       feedback="Each row becomes one entry: the key is the tuple (date, currency), the value float(usd_per_unit).")
def loads(s):
    rates = s.call("load_rates", "fx_rates.csv")
    expect.true(isinstance(rates, dict), "`load_rates(...)` should return a dict.")
    expect.equal(len(rates), 2349, what="len(load_rates('fx_rates.csv'))")
    expect.true(("2025-12-31", "ZAR") in rates, "The key ('2025-12-31', 'ZAR') is missing: keys should be (date, currency) tuples.")
    expect.is_type(rates[("2025-12-31", "ZAR")], float, what="rates[('2025-12-31', 'ZAR')]")
    expect.close(rates[("2025-12-31", "ZAR")], 0.059643, kind="closed_form", what="rates[('2025-12-31', 'ZAR')]")


@check("A weekend uses the last business day's rate; USD is 1.0", category="edge", concept="fin.fx_quotes",
       feedback="Saturday 1 March 2025 has no row. The rate that applies is Friday 28 February's, the latest earlier date with one.")
def weekend(s):
    rates = s.call("load_rates", "fx_rates.csv")
    expect.close(s.call("rate_on", rates, "2025-03-01", "GBP"), 1.202567, kind="closed_form", what="rate_on(rates, '2025-03-01', 'GBP')")
    expect.close(s.call("rate_on", rates, "2025-12-31", "ZAR"), 0.059643, kind="closed_form", what="rate_on(rates, '2025-12-31', 'ZAR')")
    expect.close(s.call("rate_on", rates, "2025-03-01", "USD"), 1.0, kind="closed_form", what="rate_on(rates, '2025-03-01', 'USD')")


@check("No rate before the data begins raises ValueError", category="edge", concept="fin.fx_quotes",
       feedback="Falling back to an earlier date is only safe when there is one. Before the first row, fail loudly.")
def too_early(s):
    rates = s.call("load_rates", "fx_rates.csv")
    fn = s.fn("rate_on")
    try:
        fn(rates, "2023-10-15", "EUR")
    except ValueError:
        return
    except Exception as exc:
        expect.true(False, f"`rate_on(rates, '2023-10-15', 'EUR')` raised {type(exc).__name__}, not ValueError.")
    expect.true(False, "`rate_on(rates, '2023-10-15', 'EUR')` returned a value, but the file starts on 2023-11-01: it should raise ValueError.")


@check("The USD account: +8.0% in dollars, -6.0% in rand", concept="fin.fx_return",
       feedback="A rand family's currency return is the change in rand per dollar, about -13.0% (the rand rising 14.9% is the same move seen from the other side). The returns then multiply: 1.08 x 0.87 - 1.")
def usd_account(s):
    report, expected = run(s), reference(ACCOUNTS, START, END, "ZAR")["USD"]
    entry = report["USD"]
    expect.close(entry["local"], expected["local"], kind="closed_form", what="report['USD']['local']")
    expect.close(entry["currency"], expected["currency"], kind="closed_form", what="report['USD']['currency']")
    expect.close(entry["base"], expected["base"], kind="closed_form", what="report['USD']['base']")


@check("The GBP account goes through a cross rate", concept="fin.fx_quotes",
       feedback="Rand per pound is (USD per pound) / (USD per rand), on each date.")
def gbp_account(s):
    report, expected = run(s), reference(ACCOUNTS, START, END, "ZAR")["GBP"]
    expect.close(report["GBP"]["currency"], expected["currency"], kind="closed_form", what="report['GBP']['currency']")
    expect.close(report["GBP"]["start"], expected["start"], kind="money", what="report['GBP']['start']")
    expect.close(report["GBP"]["end"], expected["end"], kind="money", what="report['GBP']['end']")


@check("The rand account has no currency return", category="edge", concept="fin.fx_return")
def home_account(s):
    entry = run(s)["ZAR"]
    expect.close(entry["currency"], 0.0, kind="closed_form", what="report['ZAR']['currency']")
    expect.close(entry["base"], 0.06, kind="closed_form", what="report['ZAR']['base']")


@check("The family total is money in rand, end over start", concept="fin.simple_return",
       feedback="Add the rand values of the three accounts on each date and take the return of the sums. An average of the three returns ignores how large each account is.")
def total(s):
    report, expected = run(s), reference(ACCOUNTS, START, END, "ZAR")["total"]
    expect.close(report["total"]["start"], expected["start"], kind="money", what="report['total']['start']")
    expect.close(report["total"]["end"], expected["end"], kind="money", what="report['total']['end']")
    expect.close(report["total"]["base"], expected["base"], kind="closed_form", what="report['total']['base']")


@check("The letter line is exactly as specified", category="quality", concept="py.dicts",
       feedback="One decimal place with a sign (`:+.1%`) for each return, the account's currency after the local return and the base currency at the end.")
def line(s):
    report = run(s)
    expect.equal(report["USD"]["line"], "USD account: +8.0% in USD, currency -13.0%, -6.0% in ZAR", what="report['USD']['line']")
    expect.equal(report["ZAR"]["line"], "ZAR account: +6.0% in ZAR, currency +0.0%, +6.0% in ZAR", what="report['ZAR']['line']")


OTHER = {"EUR": (1_200_000, 1_236_000), "ZAR": (9_000_000, 9_540_000), "GBP": (300_000, 309_900)}


@check("Hidden check", hidden=True, concept="fin.fx_return",
       feedback="Another family, with sterling as its base and statement dates on weekends. Every price must be the price of one unit of the account's currency in the family's base, taken from the latest business day on or before each date.")
def hidden_sterling(s):
    report = run(s, OTHER, "2025-03-02", "2026-03-01", base="GBP")
    expected = reference(OTHER, "2025-03-02", "2026-03-01", "GBP")
    for ccy in ("EUR", "ZAR", "GBP"):
        expect.close(report[ccy]["base"], expected[ccy]["base"], kind="closed_form", what=f"the hidden family's {ccy} return in its base")
    expect.close(report["total"]["base"], expected["total"]["base"], kind="closed_form", what="the hidden family's total return")
    expect.equal(report["ZAR"]["line"][-6:], "in GBP", what="the end of the hidden family's ZAR line")


@check("Hidden check", hidden=True, category="edge", concept="fin.fx_quotes",
       feedback="A dollar-based family: the dollar is worth 1.0 on every date and has no row in the file, as the base or as an account.")
def hidden_dollar_base(s):
    accounts = {"USD": (500_000, 520_000), "ZAR": (4_000_000, 4_100_000)}
    report = run(s, accounts, "2025-06-30", "2025-12-31", base="USD")
    expected = reference(accounts, "2025-06-30", "2025-12-31", "USD")
    expect.close(report["ZAR"]["currency"], expected["ZAR"]["currency"], kind="closed_form", what="the hidden family's ZAR currency return")
    expect.close(report["total"]["end"], expected["total"]["end"], kind="money", what="the hidden family's total at the end")
