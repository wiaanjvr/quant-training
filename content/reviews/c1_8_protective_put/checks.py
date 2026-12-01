from qcheck import check, expect


def ref(shares, strike, premium, price):
    held = shares * price
    puts = shares * (strike - price) if price < strike else 0.0
    return held + puts - shares * premium


@check("The table for Tarn Steel", concept="fin.derivative_payoffs",
       feedback="Each value is the shares at the price, plus the puts' payoff max(strike - price, 0) on every share, minus the premium on every share.")
def table(s):
    prices = [6.50, 8.00, 8.35, 9.50]
    got = s.call("protected_value", 20_000, 8.00, 0.35, list(prices))
    expect.seq_close(list(got), [ref(20_000, 8.00, 0.35, p) for p in prices], tol=1e-6, what="protected_value(20000, 8.0, 0.35, [...])")


@check("A crash is floored at the strike less the premium", category="edge", concept="fin.derivative_payoffs")
def crash(s):
    got = s.call("protected_value", 20_000, 8.00, 0.35, [0.50])
    expect.close(got[0], 20_000 * (8.00 - 0.35), tol=1e-6, what="the value if Tarn falls to 0.50")


@check("Far above the strike only the premium is lost", concept="fin.derivative_payoffs")
def rally(s):
    got = s.call("protected_value", 5_000, 50.0, 1.2, [70.0])
    expect.close(got[0], 5_000 * (70.0 - 1.2), tol=1e-6, what="the value well above the strike")
