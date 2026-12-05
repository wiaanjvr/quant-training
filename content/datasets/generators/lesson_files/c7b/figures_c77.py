"""Every figure in C7.7's prose, questions, dialogue, debriefs and the master's reference constants."""
import importlib.util
import math
from pathlib import Path

import numpy as np
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("c7b_ref", HERE / "ref.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)

S, SH = 38.07, 1_500_000
T = ref.year_fraction("2026-08-10", "2028-08-10")
r = ref.zero_rate("EUR", "2026-08-10", T)
v = ref.hist_vol(ref.closes("HLD"), "2026-08-10")
print("vol", v, "r", r, "T", T)
P, C = ref.bs("put", S, 32, T, r, v), ref.bs("call", S, 48, T, r, v)
print("put32", P, "call48", C, "net per share", C - P, "net EUR", (C - P) * SH)
print("bank put 6.68 call 7.37: bank net", (7.37 - 6.68) * SH)
print("with borrow 1%: put", ref.bs("put", S, 32, T, r, v, 0.01), "call", ref.bs("call", S, 48, T, r, v, 0.01))
for vol in (0.40, 0.55):
    print("vol", vol, "put", round(ref.bs("put", S, 32, T, r, vol), 4), "call", round(ref.bs("call", S, 48, T, r, vol), 4))
d1, d2 = ref.d1d2(S, 32, T, r, v)
print("P(S_T<32) risk-neutral", norm.cdf(-d2), "d1 d2", d1, d2)
d1c, d2c = ref.d1d2(S, 48, T, r, v)
print("P(S_T>48)", norm.cdf(d2c))
for n in (10, 100, 1000):
    print("tree", n, "put err", ref.crr("put", S, 32, T, r, v, n) - P)
m, sd = ref.payoff_moments("put", S, 32, T, r, v)
print("payoff sd", sd, "SE at 100k", sd / math.sqrt(100_000), "SE at 400k", sd / math.sqrt(400_000))
est = ref.mc("put", S, 32, T, r, v, 100_000, np.random.default_rng(20261201))
print("mc 100k seed 20261201", est)
# one-step binomial example (q1)
u, d, g = 1.2, 0.8, 1.02
p = (g - d) / (u - d)
print("q1 one-step call", p * 20 / g)
se = 7.46 / np.sqrt(np.array([10_000, 40_000, 160_000]))
print("q2", (se / se[0]).round(2).tolist())


# ---- the master's Asian put reference: average of 24 equally spaced closes after today, strike 32
def asian_ref(S, K, T, r, vol, steps, n, seed, chunks=20):
    rng = np.random.default_rng(seed)
    dt = T / steps
    vals, ctrl = [], []
    for _ in range(chunks):
        z = rng.standard_normal((n // chunks, steps))
        logs = np.cumsum((r - 0.5 * vol * vol) * dt + vol * math.sqrt(dt) * z, axis=1)
        paths = S * np.exp(logs)
        a = paths.mean(axis=1)
        g = np.exp(np.log(paths).mean(axis=1))
        vals.append(np.maximum(K - a, 0) * math.exp(-r * T))
        ctrl.append(np.maximum(K - g, 0) * math.exp(-r * T))
    x, y = np.concatenate(vals), np.concatenate(ctrl)
    # geometric Asian put in closed form: ln G ~ N(m, s^2)
    times = dt * np.arange(1, steps + 1)
    m = math.log(S) + (r - 0.5 * vol * vol) * times.mean()
    s2 = vol * vol * sum(min(a, b) for a in times for b in times) / steps ** 2
    s = math.sqrt(s2)
    dd = (math.log(K) - m) / s
    geo = math.exp(-r * T) * (K * norm.cdf(dd) - math.exp(m + s2 / 2) * norm.cdf(dd - s))
    beta = np.cov(x, y)[0, 1] / y.var(ddof=1)
    adj = x - beta * (y - geo)
    return adj.mean(), adj.std(ddof=1) / math.sqrt(len(adj)), x.mean(), x.std(ddof=1) / math.sqrt(len(x)), geo


for params in ((S, 32.0, T, r, v, 24), (100.0, 90.0, 1.0, 0.03, 0.30, 12)):
    a = asian_ref(*params, n=4_000_000, seed=20261201)
    print("asian", params, "cv value", a[0], "cv se", a[1], "plain mc", a[2], a[3], "geometric", a[4],
          "vanilla put", ref.bs("put", params[0], params[1], params[2], params[3], params[4]))

# master constants at the brief's rounded inputs
for params in ((38.07, 32.0, 731 / 365, 0.025135, 0.4860, 24), (100.0, 90.0, 1.0, 0.03, 0.30, 12)):
    a = asian_ref(*params, n=8_000_000, seed=20261202)
    print("MASTER asian", params, "value", round(a[0], 6), "se", a[1], "payoff sd (discounted)", a[3] * math.sqrt(8_000_000),
          "plain put", ref.bs("put", *params[:5]))
print("MASTER N(-d2)", norm.cdf(-ref.d1d2(38.07, 32.0, 731 / 365, 0.025135, 0.4860)[1]))
