"""C6.6: the Reyes-Montoya family's positions (16 shares from the custodian, three funds on the fund platform) and
every figure the lesson quotes. Writes reyes_montoya_positions.csv into the lesson's folders."""
import math
import shutil
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import ref  # noqa: E402

LESSON = ref.ROOT / "content" / "lessons" / "C6" / "C6.6"
FUNDS = {"MWEI": 2_000_000, "SGBE": 3_000_000, "KGLD": 600_000}   # target USD values on the fund platform


def positions():
    shares = ref.client_positions("C024")
    nav = ref.nav().loc[ref.AS_OF]
    funds = pd.DataFrame({"ticker": list(FUNDS), "currency": "USD",
                          "quantity": [int(round(v / nav[f])) for f, v in FUNDS.items()]})
    out = pd.concat([shares.assign(kind="share"), funds.assign(kind="fund")], ignore_index=True)
    return out[["ticker", "kind", "currency", "quantity"]].rename(columns={"ticker": "holding"})


def build(pos):
    px = ref.prices()
    shares = pos[pos["kind"] == "share"]
    usd = ref.in_base(px[shares["holding"].tolist()], dict(zip(shares["holding"], shares["currency"])), "USD")
    funds = ref.nav()[pos[pos["kind"] == "fund"]["holding"].tolist()]
    levels = pd.concat([usd, funds], axis=1)[pos["holding"].tolist()]
    values = levels.iloc[-1] * pos.set_index("holding")["quantity"]
    return levels.pct_change().iloc[1:], values


if __name__ == "__main__":
    pos = positions()
    for part in ("", "apply", "master"):
        folder = LESSON / part / "files" if part else LESSON / "files"
        folder.mkdir(parents=True, exist_ok=True)
        pos.to_csv(folder / "reyes_montoya_positions.csv", index=False)
        shutil.copy(ref.ROOT / "content/lessons/C4/C4.B1/part2/files/asset_factors_daily.csv", folder / "asset_factors_daily.csv")
    returns, values = build(pos)
    w = values / values.sum()
    F = ref.asset_factors()[["EQUITY", "BOND", "GOLD"]]
    m = ref.factor_model(returns, F)
    sample = returns.cov() * 252
    table, sig = ref.attribution(w, sample)
    mtable, msig = ref.attribution(w, ref.model_cov(m))
    fac, fsig, bp = ref.factor_attribution(w, m)
    print(pos)
    print(f"value USD {values.sum():,.0f}; shares {w[pos.set_index('holding')['kind'] == 'share'].sum():.4f}")
    print(f"sample vol {sig:.4f}  model vol {msig:.4f} (factor route {fsig:.4f}); dates {m['dates']}")
    print("exposures", bp.round(4).to_dict())
    print("factor components", (fac).round(5).to_dict(), "shares", (fac / fsig).round(4).to_dict())
    print(table.sort_values("component", ascending=False).round(4).head(8))
    top3 = table["component"].nlargest(3)
    print("top three", list(top3.index), "share", round(top3.sum() / sig, 4), "weight", round(w[top3.index].sum(), 4))
    print("model top3", list(mtable["component"].nlargest(3).index))
    print("R2", m["r_squared"].round(3).to_dict())
    print("loadings", m["loadings"].round(3).to_dict())
    # bumped marginal for MWEI and SGBE
    for h in ("MWEI", "SGBE", "CRA"):
        print(h, "bumped", round(ref.bumped_marginal(w, sample, h), 5), "analytic", round(table.loc[h, "marginal"], 5))
    # equal sum of weighted vols
    vols = np.sqrt(np.diag(sample))
    print("weighted vol sum", round(float(w @ vols), 4))
    # the trade: sell CRA and HLD into SGBE
    dw = pd.Series(0.0, index=w.index)
    for t in ("CRA", "HLD"):
        dw[t] -= w[t]
        dw["SGBE"] += w[t]
    pred = float(table["marginal"] @ dw)
    w2 = w + dw
    print("switch CRA+HLD->SGBE: predicted", round(pred, 5), "actual", round(math.sqrt(w2 @ sample @ w2) - sig, 5),
          "moved", round(-dw[dw < 0].sum(), 4))
