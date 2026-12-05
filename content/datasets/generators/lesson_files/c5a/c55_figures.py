"""C5.5 (Black-Litterman): every figure the lesson quotes, and the views files. The 60 shares in USD (closes times the
same day's usd_per_unit), covariance x252 over 2023-11-02 to 2026-10-30; market weights = FY2025 shares_m x USD close on
2026-10-30 (index.csv's weights); delta = ERP / market variance, ERP 0.05; tau 0.05; Idzorek confidences
(c5_definitions.md section 5). Writes views.csv (Apply) and views_revised.csv (Master)."""
import numpy as np
import pandas as pd

from c5_common import D, ROOT, latest_yield

sec = pd.read_csv(D / "market/securities.csv").set_index("ticker")
px = pd.read_csv(D / "market/prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv(D / "market/fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
usd = px * fx[sec.loc[px.columns, "currency"]].to_numpy()
T = list(usd.columns)
f = pd.read_csv(D / "market/fundamentals.csv")
shares = f[f.fiscal_year == 2025].set_index("ticker")["shares_m"].reindex(T)
cap = usd.iloc[-1] * shares
w = (cap / cap.sum()).to_numpy()
S = usd.pct_change().iloc[1:].cov().to_numpy() * 252
var_m = w @ S @ w
delta = 0.05 / var_m
pi = delta * S @ w
beta_eq = S @ w / var_m
print("as of", usd.index[-1].date(), "market vol", np.sqrt(var_m), "delta", delta, "rf", latest_yield())
print("top weights", sorted(zip(w.round(4), T), reverse=True)[:5], "top three", np.sort(w)[-3:].sum())
idx = pd.read_csv(D / "market/index.csv", parse_dates=["date"]).set_index("date")["level"]
r_idx = idx.pct_change().iloc[-1]
r_w = (usd.iloc[-1] / usd.iloc[-2] - 1).to_numpy()
cap_prev = usd.iloc[-2] * shares
print("index check: last-day return", r_idx, "weights at previous close", float((cap_prev / cap_prev.sum()).to_numpy() @ r_w))
for t in ("BWS", "QLN", "TMH", "HLD", "SBT", "ELB", "PNF", "GRB"):
    i = T.index(t)
    print(f"{t}: w {w[i]:.4f} pi {pi[i]:.4f} beta_eq {beta_eq[i]:.3f}")
print("pi range", pi.min(), pi.max(), "check ERP x beta", np.allclose(pi, 0.05 * beta_eq))

VIEWS = pd.DataFrame([
    {"view": "BWS lags QLN", "long": "QLN", "short": "BWS", "q": 0.03, "confidence": 0.6},
    {"view": "TMH inventory", "long": "TMH", "short": "", "q": 0.01, "confidence": 0.5},
    {"view": "HLD dilution", "long": "HLD", "short": "", "q": 0.0, "confidence": 0.3},
    {"view": "SBT over ELB", "long": "SBT", "short": "ELB", "q": 0.06, "confidence": 0.4},
])
REVISED = pd.DataFrame([
    {"view": "BWS lags QLN", "long": "QLN", "short": "BWS", "q": 0.03, "confidence": 0.6},
    {"view": "SBT over ELB", "long": "SBT", "short": "ELB", "q": 0.03, "confidence": 0.5},
    {"view": "WRH steady", "long": "WRH", "short": "", "q": 0.07, "confidence": 0.25},
])
tau = 0.05


def matrices(views):
    P = np.zeros((len(views), len(T)))
    for k, v in enumerate(views.itertuples()):
        P[k, T.index(v.long)] = 1.0
        if isinstance(v.short, str) and v.short:
            P[k, T.index(v.short)] = -1.0
    Q = views["q"].to_numpy(float)
    c = views["confidence"].to_numpy(float)
    omega = np.diag((1 - c) / c * np.einsum("ij,jk,ik->i", P, tau * S, P))
    return P, Q, omega


def posterior(P, Q, omega):
    mid = np.linalg.solve(P @ (tau * S) @ P.T + omega, Q - P @ pi)
    return pi + tau * S @ P.T @ mid


for name, views in (("views", VIEWS), ("revised", REVISED)):
    P, Q, omega = matrices(views)
    mu = posterior(P, Q, omega)
    wbl = np.linalg.solve(delta * S, mu)
    tilt = wbl - w
    print(f"== {name}: P pi", (P @ pi).round(4), "posterior view returns", (P @ mu).round(4))
    for t in sorted({x for x in list(views["long"]) + list(views["short"]) if x}):
        i = T.index(t)
        print(f"  {t}: pi {pi[i]:.4f} -> {mu[i]:.4f}; w {w[i]:.4f} -> {wbl[i]:.4f} (tilt {tilt[i]:+.4f})")
    others = [i for i in range(len(T)) if T[i] not in set(views["long"]) | set(views["short"])]
    print("  largest change in a non-view weight", np.abs(tilt[others]).max(), "largest change in a non-view mu",
          np.abs(mu - pi)[others].max(), "at", T[others[int(np.argmax(np.abs(mu - pi)[others]))]], "cash", 1 - wbl.sum())
    # single-view proportionality
    for k in range(len(views)):
        one = views.iloc[[k]]
        tilts = []
        for c in (1.0, 0.25):
            P1, Q1, _ = matrices(one)
            o1 = np.diag(np.array([(1 - c) / c * (P1[0] @ (tau * S) @ P1[0])]))
            tilts.append(np.linalg.solve(delta * S, posterior(P1, Q1, o1)) - w)
        print("  view", k, "alone: tilt at 0.25 / tilt at 1 =", (tilts[1][np.abs(tilts[0]) > 1e-12] / tilts[0][np.abs(tilts[0]) > 1e-12]).round(12)[:2])
    # tau cancels
    tau_save = tau
    globals()["tau"] = 0.5
    P2, Q2, o2 = matrices(views)
    print("  tau 0.5 changes the posterior by", np.abs(posterior(P2, Q2, o2) - mu).max())
    globals()["tau"] = tau_save

out = ROOT / "content/lessons/C5/C5.5"
for folder in ("apply/files", "files"):
    (out / folder).mkdir(parents=True, exist_ok=True)
    VIEWS.to_csv(out / folder / "views.csv", index=False)
for folder in ("master/files",):
    (out / folder).mkdir(parents=True, exist_ok=True)
    REVISED.to_csv(out / folder / "views_revised.csv", index=False)

# Master: long-only, capped utility optimum with the posterior and the same delta (exact active-set QP)
from c5_common import qp_active_set  # noqa: E402

n = len(T)
for name, views, cap_ in (("revised", REVISED, 0.15), ("no views", REVISED.iloc[:0], 0.2)):
    if len(views):
        P, Q, omega = matrices(views)
        mu = posterior(P, Q, omega)
    else:
        mu = pi.copy()
    G = np.vstack([-np.eye(n), np.eye(n)])
    h = np.r_[np.zeros(n), np.full(n, cap_)]
    x = qp_active_set(delta * S, -mu, np.ones((1, n)), np.array([1.0]), G, h)
    held = [(T[i], round(x[i], 4)) for i in np.argsort(-x) if x[i] > 1e-6]
    print(f"== long-only {name} cap {cap_}: held {len(held)}", held[:8])
    for t in ("BWS", "QLN", "SBT", "ELB", "WRH", "PNF"):
        print(f"   {t}: market {w[T.index(t)]:.4f} long-only {x[T.index(t)]:.4f}")
    if not len(views):
        print("   max |long-only - market| (market capped?)", np.abs(x - w).max(), "max market", w.max())
