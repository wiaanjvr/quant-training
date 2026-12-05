"""C6.7: the Beaumont family's positions and every figure the lesson quotes."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402

LESSON = ref.ROOT / "content" / "lessons" / "C6" / "C6.7"
PRIVATE = "Lantern Hill Partners III"


def positions():
    nav = ref.nav().loc[ref.AS_OF]
    px = ref.prices().loc[ref.AS_OF]
    rows = [("BMH", "share", 6_500_000, np.nan)]
    for f, v in (("MWEI", 80e6), ("SGBE", 55e6), ("KGLD", 12e6)):
        rows.append((f, "fund", int(round(v / nav[f], -1)), np.nan))
    for t, v in (("NGB", 10e6), ("ELB", 8e6), ("KMP", 6e6), ("ARDM", 5e6)):
        rows.append((t, "share", int(round(v / px[t], -1)), np.nan))
    rows.append((PRIVATE, "private", 0, 15_000_000.0))
    out = pd.DataFrame(rows, columns=["holding", "kind", "quantity", "last_value"])
    out.insert(2, "currency", "USD")
    return out


def market_v1():
    """Long table like the environments: date, ticker, close, volume, spread_bps (funds: NAV, no volume or spread)."""
    p = ref.prices(long=True)
    s = pd.read_csv(ref.SPREADS, parse_dates=["date"])
    shares = p.merge(s, on=["date", "ticker"])
    f = pd.read_csv(ref.V1 / "finance" / "fund_prices.csv", parse_dates=["date"])
    funds = f.rename(columns={"fund_id": "ticker", "nav": "close"})[["date", "ticker", "close"]]
    return pd.concat([shares, funds.assign(volume=np.nan, spread_bps=np.nan)], ignore_index=True)


def liquidity(pos, market, as_of, c=0.99, participation=0.2):
    m = market[market["date"] <= as_of]
    close = m.pivot(index="date", columns="ticker", values="close")
    vol = m.pivot(index="date", columns="ticker", values="volume")
    spr = m.pivot(index="date", columns="ticker", values="spread_bps")
    liquid = pos[pos["kind"] != "private"]
    names = list(liquid["holding"])
    q = liquid.set_index("holding")["quantity"].astype(float)
    V = close[names].iloc[-1] * q
    values = pd.concat([V, pos[pos["kind"] == "private"].set_index("holding")["last_value"]])
    w = values / values.sum()
    R = close[names].pct_change().iloc[1:]
    S = R.cov().to_numpy()
    sd = R.std().to_numpy()
    days, cost = {}, {}
    for i, (h, k) in enumerate(zip(liquid["holding"], liquid["kind"])):
        if k == "share":
            adv = vol[h].iloc[-20:].mean()
            d = math.ceil(q[h] / (participation * adv))
            s_bar = spr[h].iloc[-20:].mean() / 1e4
            days[h] = d
            cost[h] = V[h] * (0.5 * s_bar + sd[i] * math.sqrt(q[h] / (d * adv)))
        else:
            days[h], cost[h] = 1, 0.0
    d = np.array([days[h] for h in names])
    x0 = V.to_numpy()
    total = 0.0
    for k in range(1, int(d.max()) + 1):
        x = x0 * np.maximum(0.0, (d - k + 1) / d)
        total += x @ S @ x
    z = stats.norm.ppf(c)
    out = {
        "values": values, "weights": w, "hhi": float((w ** 2).sum()), "days": pd.Series(days),
        "cost": pd.Series(cost), "var": z * math.sqrt(x0 @ S @ x0), "market_part": z * math.sqrt(total),
        "profile": {D: float(sum(V[h] * min(1.0, D / days[h]) for h in names) / values.sum()) for D in (1, 5, 21, 63, 126)},
        "R": R, "V": V, "S": S, "sd": pd.Series(sd, index=names),
    }
    out["lvar"] = out["market_part"] + float(out["cost"].sum())
    return out


if __name__ == "__main__":
    pos = positions()
    for part in ("", "apply", "master"):
        folder = LESSON / part / "files" if part else LESSON / "files"
        folder.mkdir(parents=True, exist_ok=True)
        pos.to_csv(folder / "beaumont_positions.csv", index=False)
    print(pos)
    mk = market_v1()
    L = liquidity(pos, mk, pd.Timestamp(ref.AS_OF))
    w = L["weights"]
    print("total", round(L["values"].sum(), 2), "weights", w.round(4).to_dict())
    print("HHI", round(L["hhi"], 4), "Neff", round(1 / L["hhi"], 3), "top1", round(w.max(), 4), "top3", round(w.nlargest(3).sum(), 4), "n", len(w))
    print("days", L["days"].to_dict())
    print("cost", L["cost"].round(0).to_dict(), "total cost", round(L["cost"].sum(), 0))
    print("1-day 99% VaR", round(L["var"], 0), "market part", round(L["market_part"], 0), "LVaR", round(L["lvar"], 0),
          "ratio", round(L["lvar"] / L["var"], 2))
    print("profile", {k: round(v, 4) for k, v in L["profile"].items()})
    # BMH alone, closed form
    d = L["days"]["BMH"]; sd = L["sd"]["BMH"]; Vb = L["V"]["BMH"]; z = stats.norm.ppf(0.99)
    print("BMH alone: 1-day", round(z * sd * Vb, 0), "LVaR market", round(z * sd * Vb * math.sqrt((d + 1) * (2 * d + 1) / (6 * d)), 0),
          "multiplier", round(math.sqrt((d + 1) * (2 * d + 1) / (6 * d)), 3), "daily vol", round(sd, 5), "annual", round(sd * math.sqrt(252), 4))
    # BMH ADV, spread
    p = mk[mk["ticker"] == "BMH"].set_index("date")
    print("BMH adv20", round(p["volume"].iloc[-20:].mean(), 1), "spread20", round(p["spread_bps"].iloc[-20:].mean(), 3))
    # BMH share of the liquid portfolio's risk (1-day, sample cov), and its specific share against the index
    names = list(L["V"].index)
    x = L["V"].to_numpy(); S = L["S"]
    comp = x * (S @ x) / (x @ S @ x)
    print("risk shares", dict(zip(names, comp.round(4))))
    idx = pd.read_csv(ref.V1 / "market" / "index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().iloc[1:]
    rb = L["R"]["BMH"]
    beta = np.cov(rb, idx)[0, 1] / idx.var()
    r2 = beta ** 2 * idx.var() / rb.var()
    print("BMH beta", round(beta, 3), "R2", round(r2, 3), "specific share", round(1 - r2, 3))
    lv = ref.prices()["BMH"]; dd = (lv / lv.cummax() - 1).min(); il = pd.read_csv(ref.V1 / "market" / "index.csv")["level"]
    print("BMH maxDD", round(dd, 4), "index maxDD", round((il / il.cummax() - 1).min(), 4))
    # look-through: BMH in the index
    f = pd.read_csv(ref.V1 / "market" / "fundamentals.csv"); f = f[f.fiscal_year == 2025].set_index("ticker")["shares_m"]
    sec = ref.securities(); fx = ref.usd_per_unit().loc[ref.AS_OF]
    cap = f * ref.prices().loc[ref.AS_OF] * sec["currency"].map(fx)
    iw = cap / cap.sum()
    print("BMH index weight", round(iw["BMH"], 5), "look-through BMH", round(w["BMH"] + w["MWEI"] * iw["BMH"], 4))
    # crisis: liquidity_crisis environment, 20 days to 2025-01-29
    env = ref.environment("liquidity_crisis")
    e = env[env["ticker"] == "BMH"].set_index("date").loc[:"2025-01-29"]
    adv_c = e["volume"].iloc[-20:].mean(); s_c = e["spread_bps"].iloc[-20:].mean()
    dc = math.ceil(6_500_000 / (0.2 * adv_c))
    print("crisis BMH adv", round(adv_c, 1), "days", dc, "spread", round(s_c, 3))
    cost_c = Vb * (0.5 * s_c / 1e4 + sd * math.sqrt(6_500_000 / (dc * adv_c)))
    print("crisis cost (v1 value and vol)", round(cost_c, 0), "today's", round(L["cost"]["BMH"], 0))
    e2 = env[env["ticker"] == "BMH"].set_index("date").loc[:"2024-09-30"]
    print("pre-crisis env adv", round(e2["volume"].iloc[-20:].mean(), 1), "spread", round(e2["spread_bps"].iloc[-20:].mean(), 2))
    # staged sale: 2,000,000 BMH into MWEI
    pos2 = pos.copy()
    nav = ref.nav().loc[ref.AS_OF]
    sold = 2_000_000 * ref.prices().loc[ref.AS_OF, "BMH"]
    pos2.loc[pos2.holding == "BMH", "quantity"] -= 2_000_000
    pos2.loc[pos2.holding == "MWEI", "quantity"] += sold / nav["MWEI"]
    L2 = liquidity(pos2, mk, pd.Timestamp(ref.AS_OF))
    print("after sale: HHI", round(L2["hhi"], 4), "Neff", round(1 / L2["hhi"], 3), "BMH w", round(L2["weights"]["BMH"], 4),
          "days BMH", L2["days"]["BMH"], "VaR", round(L2["var"], 0), "LVaR", round(L2["lvar"], 0), "profile21", round(L2["profile"][21], 4))
