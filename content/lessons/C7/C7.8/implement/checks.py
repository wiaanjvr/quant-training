import math

from scipy.stats import norm

from qcheck import check, expect, short

KEYS = ["delta", "gamma", "vega", "theta", "rho"]
CASES = [  # kind, S, K, T, r, vol, q
    ("put", 38.07, 32.0, 731 / 365, 0.025135, 0.486, 0.0),
    ("call", 46.14, 50.0, 650 / 365, 0.025388, 0.4549, 0.0),
    ("call", 1139.57, 1026.0, 0.99726, 0.033952, 0.243, 0.015),
    ("put", 100.0, 105.0, 0.1, 0.05, 0.25, 0.03),
]


def price(kind, S, K, T, r, v, q=0.0):
    F = S * math.exp((r - q) * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def reference(kind, S, K, T, r, v, q=0.0):
    """Greeks by complex-free Richardson extrapolation of central differences: independent of any closed form."""
    def d(f, x, h):
        one = (f(x + h) - f(x - h)) / (2 * h)
        two = (f(x + h / 2) - f(x - h / 2)) / h
        return (4 * two - one) / 3
    out = {"delta": d(lambda s: price(kind, s, K, T, r, v, q), S, 1e-3 * S),
           "vega": d(lambda x: price(kind, S, K, T, r, x, q), v, 1e-3),
           "rho": d(lambda x: price(kind, S, K, T, x, v, q), r, 1e-3),
           "theta": -d(lambda x: price(kind, S, K, x, r, v, q), T, 1e-4 * T)}
    out["gamma"] = d(lambda s: d(lambda u: price(kind, u, K, T, r, v, q), s, 1e-3 * S), S, 1e-2 * S)
    return out


def as_dict(got, what):
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS), f"`{what}` should be a dict with the keys {KEYS}; it gave {short(got)}.")
    return got


def label(case):
    kind, S, K, T, r, v, q = case
    return f"'{kind}', {S}, {K}, {T:.4f}, {r}, {v}" + (f", income={q}" if q else "")


@check("Analytic Greeks for calls and puts, with and without income", concept="deriv.delta_gamma",
       feedback="Differentiate the Black-Scholes price: delta e^{-qT} N(d1) for a call, -e^{-qT} N(-d1) for a put; gamma "
       "e^{-qT} phi(d1) / (S vol sqrt T) for both. Income discounts the spot terms by e^{-qT}.")
def delta_gamma(s):
    for case in CASES:
        got = as_dict(s.call("greeks", *case[:6], income=case[6]), f"greeks({label(case)})")
        want = reference(*case)
        for key in ("delta", "gamma"):
            expect.close(got[key], want[key], rel=1e-5, tol=1e-9, what=f"greeks({label(case)})['{key}']")


@check("Vega, theta and rho in the firm's units", concept="deriv.vega_theta_rho",
       feedback="Vega per 1.00 of volatility: S e^{-qT} phi(d1) sqrt T. Theta is the change per year of time passing, minus "
       "the derivative with respect to years (negative for most long options). Rho per 1.00 of rate: K T e^{-rT} N(d2) for a "
       "call and minus K T e^{-rT} N(-d2) for a put. Do not divide by 100 or 365 here.")
def vega_theta_rho(s):
    for case in CASES:
        got = as_dict(s.call("greeks", *case[:6], income=case[6]), f"greeks({label(case)})")
        want = reference(*case)
        for key in ("vega", "theta", "rho"):
            expect.close(got[key], want[key], rel=1e-5, tol=1e-8, what=f"greeks({label(case)})['{key}']")


@check("Call and put with one strike: the relations parity implies", category="edge", concept="deriv.delta_gamma",
       feedback="Parity, C - P = S e^{-qT} - K e^{-rT}, differentiated: the deltas differ by e^{-qT}, and gamma and vega are "
       "the same for a call and a put.")
def relations(s):
    S, K, T, r, v, q = 100.0, 95.0, 1.5, 0.03, 0.35, 0.02
    c = as_dict(s.call("greeks", "call", S, K, T, r, v, income=q), "greeks('call', ...)")
    p = as_dict(s.call("greeks", "put", S, K, T, r, v, income=q), "greeks('put', ...)")
    expect.close(c["delta"] - p["delta"], math.exp(-q * T), tol=1e-12, what="call delta - put delta")
    expect.close(c["gamma"], p["gamma"], tol=1e-12, what="call gamma against put gamma")
    expect.close(c["vega"], p["vega"], tol=1e-10, what="call vega against put vega")


@check("Central differences with the stated bumps", category="numerical", concept="deriv.greeks_numerical",
       feedback="Bump the spot by h x spot both ways (gamma: (up - 2 mid + down) / (h spot)^2), vol, rate and years by h both "
       "ways, and divide each difference by twice the bump. Theta is minus the years derivative.")
def bumps(s):
    for case in CASES[:3]:
        got = as_dict(s.call("finite_difference_greeks", *case[:6], income=case[6]), f"finite_difference_greeks({label(case)})")
        want = reference(*case)
        for key in KEYS:
            expect.close(got[key], want[key], rel=1e-5 if key != "gamma" else 1e-4, tol=1e-8,
                         what=f"finite_difference_greeks({label(case)})['{key}']")


@check("A larger step is less accurate, as the truncation error says", category="numerical", concept="deriv.greeks_numerical",
       feedback="With h = 0.05 the central difference is out by about h^2 times the third derivative: visibly worse than "
       "h = 1e-4 but still close. If your result does not change with h, the bump is not using it.")
def step(s):
    case = CASES[1]
    coarse = as_dict(s.call("finite_difference_greeks", *case[:6], h=0.05), "finite_difference_greeks(..., h=0.05)")
    want = reference(*case)
    err = abs(coarse["delta"] / want["delta"] - 1)
    expect.true(1e-6 < err < 1e-2, f"With h=0.05 the delta's relative error should be between 1e-6 and 1e-2 (truncation); it is {err:.1e}.")


@check("Isobel's position Greeks; legs untouched", concept="deriv.delta_gamma",
       feedback="Add each leg's Greeks times its quantity; the share adds a delta of its quantity and nothing else. Do not "
       "change the legs you are given.")
def position(s):
    legs = [{"kind": "share", "strike": None, "quantity": 1}, {"kind": "put", "strike": 32.0, "quantity": 1},
            {"kind": "call", "strike": 50.0, "quantity": -1}]
    got = as_dict(s.call("position_greeks", legs, 46.14, 650 / 365, 0.025388, 0.4549), "position_greeks(collar, ...)")
    put, call = reference("put", 46.14, 32.0, 650 / 365, 0.025388, 0.4549), reference("call", 46.14, 50.0, 650 / 365, 0.025388, 0.4549)
    for key in KEYS:
        want = put[key] - call[key] + (1.0 if key == "delta" else 0.0)
        expect.close(got[key], want, rel=1e-5, tol=1e-8, what=f"position_greeks(Isobel's collar, ...)['{key}']")
    s.expect_no_mutation("position_greeks", legs, 46.14, 650 / 365, 0.025388, 0.4549)


@check("A share's Greeks: delta only", category="edge", concept="deriv.delta_gamma",
       feedback="A share has a delta of one per share held and no gamma, vega, theta or rho; a position of shares alone has "
       "only its quantity as delta.")
def shares_only(s):
    got = s.call("position_greeks", [{"kind": "share", "strike": None, "quantity": 250}], 46.14, 1.0, 0.025, 0.45)
    for key in KEYS:
        expect.close(got[key], 250.0 if key == "delta" else 0.0, tol=1e-12, what=f"position_greeks(250 shares, ...)['{key}']")
