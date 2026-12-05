"""C6.4 (Monte Carlo VaR): the Kaltenbach Family Office's risk factors, its structured note, and the true figures the
checks compare simulated ones with.

Writes, to the lesson's files/ and the apply and master files/:
  kaltenbach_returns.csv    date and the daily simple returns in EUR (the family's base currency, C4 section 3) of its
                            15 holdings and of Fenwick Medical (FNM), the note's underlying, 2023-11-02 to 2026-10-30;
  kaltenbach_positions.csv  ticker, currency, value_eur: the 15 holdings (holdings.csv, accounts of client C027) at the
                            close of 2026-10-30 in EUR.
The note (bought through another bank, so not in holdings.csv): barrier reverse convertible on FNM, notional EUR
2,000,000, initial fixing 35.00 on 2025-11-28, barrier 75% of it observed at maturity only, coupon 9% paid at maturity,
maturing 2026-11-30, 21 business days after the as-of date; issuer's indicative price 103.50% of notional. Spot ratio
28.62 / 35.00.

Model (c6_definitions.md section 8): 21-day returns N(0, 21 Sigma_d), Sigma_d the sample covariance (ddof=1) of the file's
returns; the t variant with nu = 5 and one shared chi-square per scenario. Truths by 20 million scenarios each; the
density at each quantile by counting within a narrow band. Seed 20261211. Run with the sandbox interpreter.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path("/Users/wiaanjvr/Documents/quant-training")
D = ROOT / "content/datasets/v1/market"
LESSON = ROOT / "content/lessons/C6/C6.4"
NOTE = {"underlying": "FNM", "notional": 2_000_000.0, "price": 1.035, "spot_ratio": 28.62 / 35.00, "coupon": 0.09,
        "barrier": 0.75}


def build():
    px = pd.read_csv(D / "prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    usd = pd.read_csv(D / "fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
    usd["USD"] = 1.0
    sec = pd.read_csv(D / "securities.csv").set_index("ticker")["currency"]
    h = pd.read_csv(D / "holdings.csv").merge(pd.read_csv(D / "accounts.csv"), on="account_id")
    pos = h[h.client_id == "C027"].groupby(["ticker", "currency"], as_index=False)["quantity"].sum()
    tickers = list(pos.ticker) + ["FNM"]
    in_eur = pd.DataFrame({t: px[t] * usd[sec[t]] / usd["EUR"] for t in tickers})
    returns = in_eur.pct_change().iloc[1:]
    value = (in_eur.iloc[-1][pos.ticker] * pos.set_index("ticker")["quantity"]).round(2)
    positions = pd.DataFrame({"ticker": pos.ticker, "currency": pos.currency, "value_eur": value.to_numpy()})
    return returns, positions


def payoff(ratio, note):
    return note["coupon"] + np.where(ratio >= note["barrier"], 1.0, ratio)


def simulate(cov, values, note, h, n, rng, dist="normal", nu=5):
    L = np.linalg.cholesky(cov)
    z = rng.standard_normal((n, len(values))) @ L.T
    if dist == "t":
        w = rng.chisquare(nu, (n, 1))
        z = z * np.sqrt((nu - 2) / nu) / np.sqrt(w / nu)
    R = np.sqrt(h) * z
    shares = R @ values
    k = list(cov_index).index(note["underlying"])
    note_pnl = note["notional"] * (payoff(note["spot_ratio"] * (1 + R[:, k]), note) - note["price"])
    return shares, note_pnl


def truth(samples, q):
    x = np.sort(samples)
    value = float(np.quantile(x, q))
    band = 0.02 * x.std()
    f = float(((x > value - band) & (x < value + band)).mean() / (2 * band))
    tail = x[x <= value]
    es = float(-tail.mean())
    return {"q": value, "f": f, "es": es, "tail_var": float(tail.var()), "sd": float(x.std())}


if __name__ == "__main__" and "--hidden" not in sys.argv:
    returns, positions = build()
    if "--no-write" not in sys.argv:
        for sub in ["files", "apply/files", "master/files"]:
            (LESSON / sub).mkdir(parents=True, exist_ok=True)
            returns.to_csv(LESSON / sub / "kaltenbach_returns.csv", float_format="%.17g")
            positions.to_csv(LESSON / sub / "kaltenbach_positions.csv", index=False)
    back = pd.read_csv(LESSON / "files/kaltenbach_returns.csv", parse_dates=["date"]).set_index("date")
    assert np.allclose(back.to_numpy(), returns.to_numpy(), rtol=0, atol=1e-15)  # read back as players read it
    cov = back.cov()
    cov_index = list(cov.index)
    values = positions.set_index("ticker")["value_eur"].reindex(cov_index).fillna(0.0).to_numpy()
    total = values.sum()
    sd_p = float(np.sqrt(values @ cov.to_numpy() @ values))
    print("positions EUR", round(total, 2), "holdings", len(positions), "daily sd EUR", round(sd_p, 2))
    for c in (0.95, 0.99):
        print(f"shares parametric {c}: {stats.norm.ppf(c) * sd_p * np.sqrt(21):,.2f}")
    sd_f = float(np.sqrt(cov.loc["FNM", "FNM"]))
    print("FNM daily sd", sd_f, "month", sd_f * np.sqrt(21), "breach threshold R", NOTE["barrier"] / NOTE["spot_ratio"] - 1,
          "P(breach) normal", stats.norm.cdf((NOTE["barrier"] / NOTE["spot_ratio"] - 1) / (sd_f * np.sqrt(21))))
    note_value = NOTE["notional"] * NOTE["price"]
    lin = values.copy()
    lin[cov_index.index("FNM")] += note_value
    sd_lin = float(np.sqrt(lin @ cov.to_numpy() @ lin))
    for c in (0.95, 0.99):
        print(f"linear shortcut {c}: total {stats.norm.ppf(c) * sd_lin * np.sqrt(21):,.2f}; note alone "
              f"{stats.norm.ppf(c) * sd_f * np.sqrt(21) * note_value:,.2f}")
    out = {}
    for dist in ("normal", "t"):
        rng = np.random.default_rng(20261211)
        sh, nt = [], []
        for _ in range(20):
            a, b = simulate(cov.to_numpy(), values, NOTE, 21, 1_000_000, rng, dist)
            sh.append(a)
            nt.append(b)
        sh, nt = np.concatenate(sh), np.concatenate(nt)
        tot = sh + nt
        res = {"breach": float((nt < NOTE["notional"] * (NOTE["coupon"] + NOTE["barrier"] - NOTE["price"]) + 1e-6).mean())}
        for c in (0.95, 0.99):
            for name, x in (("shares", sh), ("note", nt), ("total", tot)):
                res[f"{name}{round(c * 100)}"] = truth(x, 1 - c)
        out[dist] = res
        print(dist, json.dumps({k: (v if isinstance(v, float) else {kk: round(vv, 6) for kk, vv in v.items()})
                                for k, v in res.items()}, indent=None))
    (Path(__file__).parent / "c64_truth.json").write_text(json.dumps(out, indent=1))


def hidden_truths():
    """The master's hidden portfolio: three assets A, B, C (daily sd 1.5%, 1.1%, 2.0%; correlations AB 0.5, AC 0.3,
    BC 0.6), EUR 4m in A and 3m in B, and a note on C (notional 1.5m, price 0.98, spot ratio 0.92, coupon 6%, barrier
    80%), 21 days. Run with `python gen_c64.py --hidden`."""
    global cov_index
    sd = np.array([0.015, 0.011, 0.020])
    corr = np.array([[1, 0.5, 0.3], [0.5, 1, 0.6], [0.3, 0.6, 1]])
    cov = np.outer(sd, sd) * corr
    cov_index = ["A", "B", "C"]
    values = np.array([4e6, 3e6, 0.0])
    note = {"underlying": "C", "notional": 1.5e6, "price": 0.98, "spot_ratio": 0.92, "coupon": 0.06, "barrier": 0.80}
    out = {}
    for dist, c in (("normal", 0.95), ("t", 0.99), ("normal", 0.99)):
        rng = np.random.default_rng(20261222)
        tot = []
        for _ in range(20):
            a, b = simulate(cov, values, note, 21, 1_000_000, rng, dist)
            tot.append(a + b)
        res = truth(np.concatenate(tot), 1 - c)
        out[f"{dist}{round(c * 100)}"] = {"var": -res["q"], "f": res["f"]}
        print(dist, c, out[f"{dist}{round(c * 100)}"])
    (Path(__file__).parent / "c64_hidden_truth.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__" and "--hidden" in sys.argv:
    hidden_truths()
