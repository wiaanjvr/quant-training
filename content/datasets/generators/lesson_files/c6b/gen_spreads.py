"""The dealing desk's quoted spreads for v1 (`spreads.csv`: date, ticker, spread_bps), with build_environments.py's spread
model: clip(6 x (cap_usd / 5000)^-0.35, 2, 60) bps x sqrt(volume scale of the day's regime) x exp(0.15 z), rounded to
0.1 bp. v1's regimes; the universe's market caps at build_market's nominal rates; seed 20261130."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402

NOMINAL_USD = {"USD": 1.0, "GBP": 1.27, "EUR": 1.09, "ZAR": 0.055}            # build_market.NOMINAL_USD
VOLUME_SCALE = {"bull": 1.00, "bear": 1.15, "high_volatility": 1.35, "calm": 0.90}  # build_market.REGIME_MODEL


def spreads():
    u = pd.read_csv(ref.V1 / "universe.csv")
    u["ticker"] = u["ticker"].str.strip().str.upper()
    u = u.drop_duplicates("ticker").sort_values("ticker").reset_index(drop=True)
    cap = u["market_cap_m"].to_numpy(float) * u["currency"].str.strip().map(NOMINAL_USD).to_numpy(float)
    base = np.clip(6.0 * (cap / 5000.0) ** -0.35, 2.0, 60.0)
    regimes = pd.read_csv(ref.V1 / "market" / "regimes.csv")
    scale = regimes["regime"].map(VOLUME_SCALE).to_numpy(float)
    rng = np.random.default_rng(20261130)
    s = base[None, :] * np.sqrt(scale)[:, None] * np.exp(0.15 * rng.standard_normal((len(regimes), len(u))))
    out = pd.DataFrame(np.round(s, 1), index=regimes["date"], columns=u["ticker"]).stack().rename("spread_bps").reset_index()
    return out.rename(columns={"level_1": "ticker"})


if __name__ == "__main__":
    out = spreads()
    ref.SPREADS.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(ref.SPREADS, index=False)
    print(out.head(), len(out))
    print(out[out["date"] >= "2026-10-05"].groupby("ticker")["spread_bps"].mean().round(2).sort_values().to_string())
