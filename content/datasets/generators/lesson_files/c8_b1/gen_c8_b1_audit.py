"""Build the frozen vendor-audit inputs for C8.B1."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[5]
LESSON = ROOT / "content/lessons/C8/C8.B1"
SHARED = [
    "audit_panel.csv",
    "founder_facts.csv",
    "liquidity.csv",
    "risk_free.csv",
    "vendor_variations.csv",
    "vendor_universe.csv",
    "vendor_claim.json",
    "vendor_program.py",
    "engine.py",
    "costs.py",
    "audit_core.py",
]


def month_end_sequence() -> pd.DatetimeIndex:
    return pd.date_range("2021-05-31", "2026-09-30", freq="ME")


def latest_published(panel: pd.DataFrame, facts: pd.DataFrame) -> pd.DataFrame:
    facts = facts.sort_values(["published_on", "effective_on", "company_id"], kind="stable")
    rows = []
    for date in sorted(panel["date"].unique()):
        on_date = panel.loc[panel["date"] == date].copy()
        known = facts.loc[facts["published_on"] <= date]
        state = (
            known.sort_values(["effective_on", "published_on"])
            .drop_duplicates("company_id", keep="last")
            .set_index("company_id")
        )
        on_date["pit_stake"] = on_date["company_id"].map(state["founder_stake"])
        on_date["effective_stake"] = on_date["company_id"].map(
            facts.loc[facts["effective_on"] <= date]
            .sort_values(["effective_on", "published_on"])
            .drop_duplicates("company_id", keep="last")
            .set_index("company_id")["founder_stake"]
        )
        rows.append(on_date)
    return pd.concat(rows, ignore_index=True)


def build_panel() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(20261127)
    dates = month_end_sequence()
    sectors = [
        "Technology",
        "Healthcare",
        "Industrials",
        "Consumer",
        "Energy",
        "Financials",
        "Materials",
        "Utilities",
    ]
    records = []
    for sector_index, sector in enumerate(sectors):
        for position in range(8):
            company_id = 1001 + sector_index * 20 + position
            ticker = f"V{sector_index}{position:02d}"
            family = position < 6
            base = 0.0 if not family else 0.08 + 0.075 * position + 0.018 * sector_index
            for year in range(2020, 2026):
                if year == 2020:
                    effective = pd.Timestamp("2020-12-31")
                    published = pd.Timestamp("2021-03-15")
                else:
                    effective = pd.Timestamp(f"{year}-12-31")
                    published = pd.Timestamp(f"{year + 1}-03-{15 + (company_id % 10):02d}")
                annual_step = 0.0 if year == 2020 else 0.015 * np.sin((company_id + year) * 1.7)
                founder_stake = max(0.0, base + annual_step if family else 0.0)
                records.append(
                    {
                        "company_id": company_id,
                        "ticker": ticker,
                        "sector": sector,
                        "effective_on": effective,
                        "published_on": published,
                        "founder_stake": founder_stake,
                        "source": "annual_report",
                    }
                )
    facts = pd.DataFrame(records).sort_values(["company_id", "effective_on"])

    delisted = {
        1001: pd.Timestamp("2024-08-31"),
        1021: pd.Timestamp("2024-12-31"),
        1041: pd.Timestamp("2025-03-31"),
        1061: pd.Timestamp("2025-08-31"),
    }
    universe = facts[["company_id", "ticker", "sector"]].drop_duplicates().copy()
    universe["survivor"] = ~universe["company_id"].isin(delisted)
    panel_rows = []
    market_returns = rng.normal(0.004, 0.035, len(dates))
    sector_returns = rng.normal(0.0, 0.014, (len(dates), len(sectors)))
    for month_index, date in enumerate(dates):
        next_date = dates[month_index] + pd.offsets.MonthEnd(1)
        for _, company in universe.iterrows():
            if company["company_id"] in delisted and date > delisted[company["company_id"]]:
                continue
            sector_index = sectors.index(company["sector"])
            company_noise = rng.normal(0.0, 0.052)
            cycle = 0.00035 * np.sin(company["company_id"] + month_index / 6)
            next_return = (
                market_returns[month_index]
                + sector_returns[month_index, sector_index]
                + company_noise
                + cycle
            )
            mcap = (
                250.0
                * np.exp(0.0045 * month_index + 0.055 * rng.normal())
                * (1.0 + (company["company_id"] - 1000) % 17 / 9)
            )
            panel_rows.append(
                {
                    "date": date,
                    "return_date": next_date,
                    "company_id": company["company_id"],
                    "ticker": company["ticker"],
                    "sector": company["sector"],
                    "mcap": mcap,
                    "next_return": next_return,
                    "survivor": bool(company["survivor"]),
                }
            )
    panel = pd.DataFrame(panel_rows)
    panel = latest_published(panel, facts)
    panel = panel.sort_values(["date", "company_id"], kind="stable").reset_index(drop=True)
    panel["pit_stake"] = panel["pit_stake"].fillna(0.0)
    panel["effective_stake"] = panel["effective_stake"].fillna(0.0)
    panel["mcap"] = panel["mcap"].round(6)
    panel["next_return"] = panel["next_return"].round(8)
    panel["pit_stake"] = panel["pit_stake"].round(8)
    panel["effective_stake"] = panel["effective_stake"].round(8)

    liquidity_rows = []
    previous_returns = {}
    for row in panel.itertuples():
        history = previous_returns.setdefault(row.company_id, [])
        history.append(row.next_return)
        daily_vol = (
            np.std(np.asarray(history[-12:]), ddof=1) / np.sqrt(21)
            if len(history) >= 3
            else 0.018
        )
        daily_vol = max(float(daily_vol), 0.006)
        spread = np.clip(15 * (row.mcap / 1000) ** -0.45 * (daily_vol / 0.02), 2, 300)
        liquidity_rows.append(
            {
                "date": row.date,
                "company_id": row.company_id,
                "daily_vol": round(daily_vol, 6),
                "adv_usd_m": round(0.005 * row.mcap, 4),
                "spread_bps": round(float(spread), 1),
            }
        )
    liquidity = pd.DataFrame(liquidity_rows)
    liquidation_rows = []
    for company_id, delisting_date in delisted.items():
        last = liquidity.loc[
            (liquidity["company_id"] == company_id)
            & (liquidity["date"] <= delisting_date)
        ].sort_values("date").tail(1)
        if last.empty:
            continue
        decision_date = delisting_date + pd.offsets.MonthEnd(1)
        row = last.iloc[0].to_dict()
        row["date"] = decision_date
        liquidation_rows.append(row)
    if liquidation_rows:
        liquidity = pd.concat(
            [liquidity, pd.DataFrame(liquidation_rows)], ignore_index=True
        ).sort_values(["date", "company_id"], kind="stable").reset_index(drop=True)
    return panel, facts, liquidity


def build_variations() -> pd.DataFrame:
    rng = np.random.default_rng(20260043)
    dates = month_end_sequence()
    values = rng.normal(0.0, 0.03, (len(dates), 30))
    return pd.DataFrame(
        values,
        index=dates,
        columns=[f"variation_{number:02d}" for number in range(30)],
    ).rename_axis("return_date").reset_index()


def copy_support(source: Path) -> None:
    for part in ("part1", "part2", "part3"):
        target = LESSON / part / "files"
        target.mkdir(parents=True, exist_ok=True)
        needed = SHARED
        if part == "part1":
            needed = [
                "audit_panel.csv",
                "founder_facts.csv",
                "vendor_universe.csv",
                "vendor_claim.json",
                "vendor_program.py",
            ]
        elif part == "part2":
            needed = [
                "audit_panel.csv",
                "founder_facts.csv",
                "liquidity.csv",
                "risk_free.csv",
                "vendor_universe.csv",
                "vendor_claim.json",
                "vendor_program.py",
                "engine.py",
                "costs.py",
            ]
        for name in needed:
            shutil.copy2(source / name, target / name)


def main() -> None:
    build_dir = ROOT / "content/datasets/generators/lesson_files/c8_b1/.build"
    build_dir.mkdir(parents=True, exist_ok=True)
    panel, facts, liquidity = build_panel()
    panel.to_csv(build_dir / "audit_panel.csv", index=False, date_format="%Y-%m-%d")
    facts.to_csv(build_dir / "founder_facts.csv", index=False, date_format="%Y-%m-%d")
    liquidity.to_csv(build_dir / "liquidity.csv", index=False, date_format="%Y-%m-%d")
    risk_free = pd.DataFrame(
        {
            "return_date": month_end_sequence() + pd.offsets.MonthEnd(1),
            "rf": np.linspace(0.038, 0.032, len(month_end_sequence())) / 12,
        }
    )
    risk_free.to_csv(build_dir / "risk_free.csv", index=False, date_format="%Y-%m-%d")
    variations = build_variations()
    variations.to_csv(build_dir / "vendor_variations.csv", index=False, date_format="%Y-%m-%d")
    survivors = panel.loc[panel["survivor"], ["company_id", "ticker", "sector"]].drop_duplicates()
    survivors.to_csv(build_dir / "vendor_universe.csv", index=False)
    first = variations.drop(columns=["return_date"]).iloc[:24]
    first_sharpes = first.mean() / first.std(ddof=1) * np.sqrt(12)
    (build_dir / "vendor_claim.json").write_text(
        json.dumps(
            {
                "vendor": "Aster Ridge Research",
                "claimed_sharpe": float(first_sharpes.max()),
                "chosen_variation": str(first_sharpes.idxmax()),
                "window_months": 24,
                "costs_included": False,
                "point_in_time": False,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (build_dir / "vendor_program.py").write_text(
        '''"""The vendor's submitted strategy-selection script (intentionally flawed)."""
import json

import pandas as pd


def selected_variation():
    with open("vendor_claim.json", encoding="utf-8") as handle:
        claim = json.load(handle)
    returns = pd.read_csv("vendor_variations.csv", parse_dates=["return_date"])
    window = returns.iloc[:24]
    sharpes = window.drop(columns="return_date").mean() / window.drop(columns="return_date").std(ddof=1)
    winner = sharpes.idxmax()
    assert winner == claim["chosen_variation"]
    return winner


def vendor_targets(panel):
    # Flaws by design: today's survivors are back-filled, unpublished effective states are used,
    # the outcome is used in the score, and the top fifth earns the same date's return.
    survivors = pd.read_csv("vendor_universe.csv")
    rows = panel.merge(survivors[["company_id"]], on="company_id", how="inner").copy()
    rank = rows.groupby("date")["next_return"].rank(method="first", pct=True)
    top = rows.loc[rank > 0.8, ["date", "company_id"]]
    return top.assign(weight=1 / top.groupby("date")["company_id"].transform("count"))
''',
        encoding="utf-8",
    )
    (build_dir / "engine.py").write_text(
        '''"""The reviewed C8.6 event-ordered backtest engine."""
import numpy as np
import pandas as pd


def backtest(weights, returns, cost_bps=0.0, lag=1, risk_free=None, periods_per_year=252):
    r = returns.fillna(0.0).to_numpy(dtype=float)
    dates = returns.index
    targets = weights.reindex(columns=returns.columns).fillna(0.0)
    rows = dates.searchsorted(targets.index, side="right") + (lag - 1)
    effective = {}
    for row, target in zip(rows, targets.to_numpy(dtype=float)):
        if row < len(dates):
            effective[int(row)] = target
    rf = (
        np.zeros(len(dates))
        if risk_free is None
        else pd.Series(risk_free).reindex(dates).fillna(0.0).to_numpy(dtype=float)
    )
    w = np.zeros(r.shape[1])
    gross, net, turnover = np.zeros(len(dates)), np.zeros(len(dates)), np.zeros(len(dates))
    held, trades = np.zeros_like(r), np.zeros_like(r)
    for t in range(len(dates)):
        if t in effective:
            trades[t] = effective[t] - w
            turnover[t] = np.abs(trades[t]).sum()
            w = effective[t].copy()
        held[t] = w
        gross[t] = w @ r[t] + (1.0 - w.sum()) * rf[t]
        net[t] = gross[t] - turnover[t] * cost_bps / 1e4
        w = w * (1.0 + r[t]) / (1.0 + net[t]) if 1.0 + net[t] > 0 else np.zeros_like(w)
    gross, net, turnover = (pd.Series(x, index=dates) for x in (gross, net, turnover))
    excess = net - pd.Series(rf, index=dates)
    growth = (1.0 + net).cumprod()
    return {
        "gross": gross, "net": net, "turnover": turnover,
        "held": pd.DataFrame(held, index=dates, columns=returns.columns),
        "trades": pd.DataFrame(trades, index=dates, columns=returns.columns),
        "annual_return": growth.iloc[-1] ** (periods_per_year / len(net)) - 1,
        "volatility": net.std(ddof=1) * np.sqrt(periods_per_year),
        "sharpe": excess.mean() / excess.std(ddof=1) * np.sqrt(periods_per_year),
        "max_drawdown": (growth / growth.cummax() - 1).min(),
        "average_turnover": turnover.mean(),
    }
''',
        encoding="utf-8",
    )
    (build_dir / "costs.py").write_text(
        '''"""The reviewed C8.7 liquidity cost model."""
import numpy as np
import pandas as pd


def trade_cost_bps(trade_usd_m, adv_usd_m, spread_bps, daily_vol, commission_bps=3.0, impact_coef=0.5):
    q = np.asarray(trade_usd_m, dtype=float)
    adv = np.asarray(adv_usd_m, dtype=float)
    cost = (
        commission_bps
        + np.asarray(spread_bps, dtype=float) / 2
        + 1e4 * impact_coef * np.asarray(daily_vol, dtype=float) * np.sqrt(q / adv)
    )
    return float(cost) if cost.ndim == 0 else cost


def portfolio_costs(trades, liquidity, aum_usd_m, commission_bps=3.0, impact_coef=0.5):
    if not np.isfinite(aum_usd_m) or aum_usd_m <= 0:
        raise ValueError("AUM must be positive.")
    t = trades.loc[trades["trade"] != 0, ["date", "company_id", "trade"]]
    t = t.merge(
        liquidity[["date", "company_id", "adv_usd_m", "spread_bps", "daily_vol"]],
        on=["date", "company_id"],
        how="left",
    )
    required = ["adv_usd_m", "spread_bps", "daily_vol"]
    values = t[required].to_numpy(dtype=float)
    if not np.isfinite(values).all() or (t["adv_usd_m"] <= 0).any():
        raise ValueError("Every trade needs a dated, finite, positive-ADV liquidity row.")
    size = t["trade"].abs()
    bps = trade_cost_bps(
        size * aum_usd_m,
        t["adv_usd_m"],
        t["spread_bps"],
        t["daily_vol"],
        commission_bps,
        impact_coef,
    )
    return (size * bps / 1e4).groupby(t["date"]).sum().sort_index()
''',
        encoding="utf-8",
    )
    shutil.copy2(
        Path(__file__).with_name("audit_core_template.py"), build_dir / "audit_core.py"
    )
    copy_support(build_dir)
    shutil.rmtree(build_dir)


if __name__ == "__main__":
    main()
