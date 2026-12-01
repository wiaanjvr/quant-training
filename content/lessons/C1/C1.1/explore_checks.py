from qcheck import check, expect


@check("adjusted history and its return")
def e1(s):
    adjusted = s.var("adjusted")
    expect.true(isinstance(adjusted, dict) and len(adjusted) == 4, "adjusted should be a dict with the four dates")
    expect.close(adjusted["2026-06-11"], 15.195, tol=1e-9, what="adjusted['2026-06-11']")
    expect.close(adjusted["2026-06-15"], 15.16, tol=1e-9, what="adjusted['2026-06-15']")
    expect.close(s.var("adjusted_return"), 14.73 / 15.195 - 1, tol=1e-9, what="adjusted_return")


@check("value before and after the split")
def e2(s):
    expect.close(s.var("value_before"), 4_000 * 30.21, tol=0.005, what="value_before")
    expect.close(s.var("value_after"), 8_000 * 15.16, tol=0.005, what="value_after")


@check("price and capitalisation weights")
def e3(s):
    prices = {"PLW": 30.21, "BWS": 10.59, "TRS": 8.83, "STC": 10.82}
    shares = {"PLW": 18.4, "BWS": 189.7923, "TRS": 165.1755, "STC": 312.4492}
    price_weights, cap_weights = s.var("price_weights"), s.var("cap_weights")
    caps = {t: prices[t] * shares[t] for t in prices}
    for ticker in prices:
        expect.close(price_weights[ticker], prices[ticker] / sum(prices.values()), tol=1e-9, what=f"price_weights['{ticker}']")
        expect.close(cap_weights[ticker], caps[ticker] / sum(caps.values()), tol=1e-9, what=f"cap_weights['{ticker}']")
