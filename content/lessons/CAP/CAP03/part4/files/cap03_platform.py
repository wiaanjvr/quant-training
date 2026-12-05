"""Cost-aware candidate portfolios, walk-forward selection and one locked holdout."""
import math
import sqlite3

import numpy as np
import pandas as pd

from engine import backtest


def _build_dataset(panel, founders):
    states = []
    founders = founders.copy().sort_values(["effective_on", "published_on"], kind="stable")
    for date in sorted(pd.to_datetime(panel["date"]).unique()):
        known = founders[founders["published_on"] <= date]
        latest = known.groupby("company_id", sort=False).tail(1)
        states.append(latest.assign(date=date)[
            ["date", "company_id", "founder_ceo", "founder_stake"]
        ])
    state = pd.concat(states, ignore_index=True)
    output = panel.copy()
    output["date"] = pd.to_datetime(output["date"])
    return output.merge(state, on=["date", "company_id"], how="left").sort_values(
        ["date", "company_id"], kind="stable"
    ).reset_index(drop=True)


def _founder_signals(dataset):
    family = dataset[dataset["founder_stake"] > 0].copy()
    family["winsorised_stake"] = family.groupby("date")["founder_stake"].transform(
        lambda x: x.clip(x.quantile(0.01), x.quantile(0.99))
    )
    grouped = family.groupby(["date", "sector"])
    enough = grouped["winsorised_stake"].transform("count") >= 5
    family["sector_score"] = (
        (family["winsorised_stake"] - grouped["winsorised_stake"].transform("mean"))
        / grouped["winsorised_stake"].transform("std")
    ).where(enough)
    family["sector_rank"] = grouped["founder_stake"].transform(
        lambda x: x.rank(method="average", pct=True)
    ).where(enough)
    return family[
        ["date", "company_id", "winsorised_stake", "sector_score", "sector_rank"]
    ].sort_values(["date", "company_id"]).reset_index(drop=True)


def quintile_targets(dataset, signals, column):
    """Equal-weighted Q5 targets from one long point-in-time signal."""
    scored = dataset[["date", "company_id"]].merge(
        signals[["date", "company_id", column]], on=["date", "company_id"], how="inner"
    )
    scored = scored[scored[column].notna()].sort_values(
        ["date", "company_id"], kind="stable"
    )
    quintile = scored.groupby("date")[column].transform(
        lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1
    )
    top = scored[quintile == 5].copy()
    top["weight"] = 1.0 / top.groupby("date")["company_id"].transform("count")
    return top[["date", "company_id", "weight"]].reset_index(drop=True)


def trade_cost_bps(trade_usd_m, adv_usd_m, spread_bps, daily_vol,
                   commission_bps=3.0, impact_coef=0.5):
    """Commission, half spread and square-root market impact."""
    quantity = np.asarray(trade_usd_m, dtype=float)
    adv = np.asarray(adv_usd_m, dtype=float)
    spread = np.asarray(spread_bps, dtype=float)
    volatility = np.asarray(daily_vol, dtype=float)
    if np.any(np.asarray(quantity) < 0) or np.any(adv <= 0):
        raise ValueError("Trade sizes must be non-negative and ADV must be positive.")
    value = commission_bps + spread / 2 + (
        1e4 * impact_coef * volatility * np.sqrt(quantity / adv)
    )
    return float(value) if value.ndim == 0 else value


def _wide_returns(dataset):
    return dataset.pivot(
        index="return_date", columns="company_id", values="next_return"
    ).sort_index()


def _wide_weights(targets, columns):
    return targets.pivot(
        index="date", columns="company_id", values="weight"
    ).reindex(columns=columns).fillna(0.0).sort_index()


def _benchmark_targets(dataset):
    names = dataset[["date", "company_id"]].sort_values(
        ["date", "company_id"], kind="stable"
    ).copy()
    names["weight"] = 1.0 / names.groupby("date")["company_id"].transform("count")
    return names.reset_index(drop=True)


def _monthly_costs(result, dataset, liquidity, aum_usd_m):
    formation = dataset[["date", "return_date"]].drop_duplicates().set_index("return_date")["date"]
    trades = result["trades"].stack(future_stack=True).rename("trade").rename_axis(
        ["return_date", "company_id"]
    ).reset_index()
    trades = trades[trades["trade"] != 0].copy()
    trades["date"] = trades["return_date"].map(formation)
    joined = trades.merge(
        liquidity[["date", "company_id", "adv_usd_m", "spread_bps", "daily_vol"]],
        on=["date", "company_id"], how="left",
    )
    live_keys = dataset[["date", "company_id"]].drop_duplicates()
    joined = joined.merge(live_keys.assign(__live=True), on=["date", "company_id"], how="left")
    missing = joined[["adv_usd_m", "spread_bps", "daily_vol"]].isna().any(axis=1)
    if (joined["__live"].notna() & missing).any():
        raise ValueError("A trade in a live formation universe is missing its dealing liquidity.")
    joined = joined[~missing].copy()
    if aum_usd_m < 0:
        raise ValueError("AUM cannot be negative.")
    bps = trade_cost_bps(
        joined["trade"].abs() * aum_usd_m,
        joined["adv_usd_m"], joined["spread_bps"], joined["daily_vol"],
    )
    joined["cost"] = joined["trade"].abs() * bps / 1e4
    return joined.groupby("date")["cost"].sum()


def costed_active_returns(dataset, signals, liquidity, aum_usd_m=25.0):
    """Monthly candidate and benchmark returns net of their own trading costs."""
    returns = _wide_returns(dataset)
    factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
    risk_free = factors["RF"].reindex(returns.index).fillna(0.0)
    formation = dataset[["date", "return_date"]].drop_duplicates().set_index("return_date")["date"]
    targets = {
        name: quintile_targets(dataset, signals, name)
        for name in ("sector_score", "winsorised_stake", "sector_rank")
    }
    targets["benchmark"] = _benchmark_targets(dataset)
    strategy_net, costs = {}, {}
    for name, target in targets.items():
        weights = _wide_weights(target, returns.columns)
        result = backtest(
            weights, returns, cost_bps=0.0, lag=1, risk_free=risk_free,
            periods_per_year=12,
        )
        dated_cost = _monthly_costs(result, dataset, liquidity, aum_usd_m)
        monthly_cost = dated_cost.reindex(formation.to_numpy()).fillna(0.0)
        monthly_cost.index = returns.index
        costs[name] = monthly_cost
        strategy_net[name] = result["gross"] - monthly_cost
    strategy = pd.DataFrame(strategy_net).sort_index()
    benchmark = strategy.pop("benchmark")
    return {
        "active": strategy.subtract(benchmark, axis=0),
        "strategy_net": strategy,
        "benchmark_net": benchmark,
        "costs": pd.DataFrame(costs).reindex(returns.index),
    }


def walk_forward(table, train=24, test=6):
    """Fixed rolling selection on complete development blocks."""
    values = table.sort_index().copy()
    if train < 2 or test < 1 or len(values) < train + test:
        raise ValueError("A complete training and test block is required.")
    earned, choices = [], []
    for start in range(0, len(values) - train - test + 1, test):
        training = values.iloc[start:start + train]
        standard = training.std(ddof=1)
        score = training.mean() / standard
        eligible = score.index[score.notna() & standard.gt(1e-14)]
        if len(eligible) == 0:
            raise ValueError("No candidate has finite variation in a training block.")
        winner = score.loc[eligible].idxmax()
        choices.append(winner)
        earned.extend(values.iloc[start + train:start + train + test][winner].to_numpy(float))
    result = np.asarray(earned, float)
    if len(result) < 2:
        raise ValueError("At least two earned observations are required.")
    return {
        "returns": result,
        "choices": choices,
        "sharpe": float(result.mean() / result.std(ddof=1) * math.sqrt(12)),
    }


def permuted_walk_forward(table, train=24, test=6, trials=1000, rng=None,
                          periods_per_year=12):
    """Whole-row permutations of the same rolling selection procedure."""
    if rng is None or trials < 1 or periods_per_year <= 0:
        raise ValueError("Supply rng, a positive trial count and periods_per_year.")
    ordered = table.sort_index()
    walk_forward(ordered, train, test)
    values = ordered.to_numpy(float)
    output = np.empty(trials)
    for trial in range(trials):
        permuted = pd.DataFrame(
            values[rng.permutation(len(ordered))],
            index=range(len(ordered)), columns=ordered.columns,
        )
        run = walk_forward(permuted, train, test)
        output[trial] = run["sharpe"] * math.sqrt(periods_per_year / 12)
    return output


def validation(active):
    """One rolling development result and one locked final-12-month holdout."""
    ordered = active.sort_index()
    if len(ordered) != 65:
        raise ValueError("The preregistered study requires exactly 65 formation months.")
    development = ordered.iloc[:53]
    holdout = ordered.iloc[53:]
    observed = walk_forward(development, 24, 6)
    permuted = permuted_walk_forward(
        development, 24, 6, 1000, np.random.default_rng(20261205), 12
    )
    p_value = float((1 + np.count_nonzero(permuted >= observed["sharpe"])) / 1001)
    score = development.mean() / development.std(ddof=1)
    eligible = score.index[score.notna() & development.std(ddof=1).gt(1e-14)]
    if not len(eligible):
        raise ValueError("No candidate has finite variation in development.")
    candidate = str(score.loc[eligible].idxmax())
    holdout_sharpe = float(
        holdout[candidate].mean() / holdout[candidate].std(ddof=1) * math.sqrt(12)
    )
    return {
        "walk_forward_sharpe": observed["sharpe"],
        "permutation_p": p_value,
        "holdout_candidate": candidate,
        "holdout_sharpe": holdout_sharpe,
        "evidence_of_skill": bool(p_value <= 0.05 and np.isfinite(holdout_sharpe)
                                  and holdout_sharpe > 0),
    }


def build_base_panel(database_path):
    """Build the 65-month point-in-time universe from the raw screening database."""
    with sqlite3.connect(database_path) as connection:
        companies = pd.read_sql(
            "SELECT * FROM companies", connection,
            parse_dates=["listed_on", "delisted_on"],
        ).set_index("company_id")
        filings = pd.read_sql(
            "SELECT * FROM filings", connection,
            parse_dates=["period_end", "published_on"],
        )
        prices = pd.read_sql("SELECT * FROM prices", connection, parse_dates=["date"])
        fx = pd.read_sql("SELECT * FROM fx_rates", connection, parse_dates=["date"])

    fx_wide = fx.pivot(index="date", columns="currency", values="usd_per_unit")
    fx_wide["USD"] = 1.0
    local = prices.pivot(index="date", columns="company_id", values="close").sort_index()
    rates = fx_wide.reindex(local.index)[
        companies["listing_currency"].reindex(local.columns).to_numpy()
    ].to_numpy()
    closes = pd.DataFrame(
        local.to_numpy() * rates, index=local.index, columns=local.columns
    )
    month_ends = pd.DatetimeIndex(
        closes.index.to_series().groupby(
            [closes.index.year, closes.index.month]
        ).max().to_numpy()
    )

    monthly = {}
    for previous, current in zip(month_ends[:-1], month_ends[1:]):
        inside = closes[(closes.index >= previous) & (closes.index <= current)]
        monthly[current] = inside.ffill().iloc[-1] / closes.loc[previous] - 1
    returns = pd.DataFrame(monthly).T
    next_month = dict(zip(month_ends[:-1], month_ends[1:]))

    rows = []
    for position, date in enumerate(month_ends):
        known = filings[filings["published_on"] <= date].sort_values(
            ["published_on", "filing_id"]
        )
        versions = known.groupby(
            ["company_id", "period_end"], as_index=False
        ).tail(1).sort_values(["company_id", "period_end"])
        price = closes.loc[date].dropna()
        company_ids = price.index
        latest = versions.groupby("company_id").tail(1).set_index(
            "company_id"
        ).reindex(company_ids)
        market_cap = price * latest["shares_m"]
        reporting_rates = fx_wide.loc[date, companies["reporting_currency"].reindex(
            company_ids
        ).to_numpy()].to_numpy()
        book = latest["total_equity_m"] * reporting_rates

        trailing = versions.groupby("company_id").tail(4).groupby("company_id")
        span = (trailing["period_end"].max() - trailing["period_end"].min()).dt.days
        ttm = trailing["net_income_m"].sum(min_count=4).where(
            (trailing.size() == 4)
            & (trailing["net_income_m"].count() == 4)
            & span.between(270, 276)
        ).reindex(company_ids)
        momentum = (
            closes.loc[month_ends[position - 1]].reindex(company_ids)
            / closes.loc[month_ends[position - 12]].reindex(company_ids) - 1
            if position >= 12 else np.nan
        )
        rows.append(pd.DataFrame({
            "date": date,
            "company_id": company_ids,
            "mcap": market_cap.to_numpy(),
            "bm": (book / market_cap).where(
                latest["total_equity_m"] > 0
            ).to_numpy(),
            "roe": (ttm / latest["total_equity_m"]).where(
                latest["total_equity_m"] > 0
            ).to_numpy(),
            "mom": np.asarray(momentum, float),
        }))

    characteristics = pd.concat(rows, ignore_index=True)
    characteristics["return_date"] = characteristics["date"].map(next_month)
    next_returns = returns.stack().rename("next_return").rename_axis(
        ["return_date", "company_id"]
    ).reset_index()
    panel = characteristics[
        characteristics["mcap"].notna()
        & (characteristics["date"] >= pd.Timestamp("2021-05-31"))
        & (characteristics["date"] < month_ends[-1])
    ].merge(next_returns, on=["return_date", "company_id"], how="left")
    panel = panel.merge(
        companies[["ticker", "sector", "delisted_on"]],
        left_on="company_id", right_index=True,
    )
    panel["survivor"] = panel["delisted_on"].isna()
    panel = panel[[
        "date", "company_id", "ticker", "sector", "mcap", "bm", "roe", "mom",
        "next_return", "return_date", "survivor",
    ]].sort_values(["date", "company_id"]).reset_index(drop=True)
    panel["company_id"] = panel["company_id"].astype("int64")
    panel["mcap"] = panel["mcap"].round(2)
    for column in ("bm", "roe", "mom", "next_return"):
        panel[column] = panel[column].round(6)
    return panel


PROTOCOL = {
    "hypothesis": "The sector-standardised founder-ownership score predicts the next month's cross-sectional USD return.",
    "null": "The signal's mean information coefficient is zero.",
    "alpha": 0.05,
    "sided": "two-sided",
    "primary_signal": "sector_score",
    "variations": ["sector_score", "winsorised_stake", "sector_rank"],
    "formation_start": "2021-05-31",
    "formation_end": "2026-09-30",
    "development_months": 53,
    "holdout_months": 12,
    "train_months": 24,
    "test_months": 6,
    "aum_usd_m": 25,
    "seed": 20261205,
}


def pre_register(path="protocol.md"):
    """Write the exact protocol that gates the final capstone report."""
    text = f"""# CAP03 research protocol

## Hypothesis
{PROTOCOL["hypothesis"]} The null is zero and the primary test is two-sided at 0.05.

## Data and universe
Every company with a point-in-time market capitalisation at each month end from
{PROTOCOL["formation_start"]} to {PROTOCOL["formation_end"]} remains in the panel, including companies that
later delist. Founder facts enter only after publication. The portfolio size is USD
{PROTOCOL["aum_usd_m"]} million and receives commission, half spread and square-root impact.

## Method
The primary signal is `{PROTOCOL["primary_signal"]}`. The three declared encodings are selected with rolling
{PROTOCOL["train_months"]}-month training and {PROTOCOL["test_months"]}-month test windows. The factor suite
spans each encoding on MKT_RF, SMB, HML, QUAL and MOM. All permutations use seed {PROTOCOL["seed"]}.

## Multiple testing
Exactly three variations are declared in this order: {", ".join(PROTOCOL["variations"])}. Their factor
spanning p-values receive Holm's adjustment. Any new variation is exploratory and requires new data.

## Locked holdout
The first {PROTOCOL["development_months"]} formation months are development data and the final
{PROTOCOL["holdout_months"]} are a single locked holdout. The signal family, factor list, cost model, AUM,
windows, seed and selection rule are fixed before the holdout is opened.
"""
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return dict(PROTOCOL)


def build_dataset(panel, founders):
    """Public reference join for later releases."""
    return _build_dataset(panel, founders)


def audit_dataset(dataset):
    """Counts that make the point-in-time universe auditable."""
    return {
        "rows": int(len(dataset)),
        "months": int(dataset["date"].nunique()),
        "companies": int(dataset["company_id"].nunique()),
        "delisted_companies": int(dataset.loc[~dataset["survivor"], "company_id"].nunique()),
        "delisted_rows": int((~dataset["survivor"]).sum()),
        "unknown_founder_rows": int(dataset["founder_ceo"].isna().sum()),
        "duplicate_keys": int(dataset.duplicated(["date", "company_id"]).sum()),
    }


def founder_signals(dataset):
    """Public reference signal library for the final release."""
    return _founder_signals(dataset)


def _nw_t(series, lags=3):
    values = np.asarray(series.dropna(), float)
    error = values - values.mean()
    n = len(values)
    variance = error @ error / n
    for lag in range(1, lags + 1):
        variance += 2 * (1 - lag / (lags + 1)) * (error[lag:] @ error[:-lag]) / n
    return float(values.mean() / np.sqrt(variance / n))


def factor_from_signal(dataset, signals, column):
    """C4's value-weighted 2-by-3 factor with an earned-month index."""
    frame = dataset.merge(
        signals[["date", "company_id", column]], on=["date", "company_id"], how="left"
    )
    output = {}
    for date, day in frame.groupby("date", sort=True):
        breakpoint = day["mcap"].median()
        scored = day[day[column].notna()].copy()
        low, high = scored[column].quantile([0.30, 0.70])
        legs = {}
        for size, size_mask in (
            ("S", scored["mcap"] <= breakpoint), ("B", scored["mcap"] > breakpoint)
        ):
            for level, level_mask in (
                ("L", scored[column] <= low), ("H", scored[column] >= high)
            ):
                corner = scored[size_mask & level_mask]
                if corner.empty or corner["mcap"].sum() <= 0:
                    raise ValueError(f"An unpopulated factor corner exists on {date}.")
                legs[size + level] = float(
                    (corner["next_return"] * corner["mcap"]).sum() / corner["mcap"].sum()
                )
        return_date = day["return_date"].dropna().unique()
        if len(return_date) != 1:
            raise ValueError(f"Ambiguous earned date for {date}.")
        output[pd.Timestamp(return_date[0])] = (
            0.5 * (legs["SH"] + legs["BH"]) - 0.5 * (legs["SL"] + legs["BL"])
        )
    return pd.Series(output, dtype=float).sort_index()


def spanning(factor, factors, lags=3):
    """Factor on known factors with Newey-West inference and annual alpha."""
    from scipy import stats

    data = pd.concat([factor.rename("__factor__"), factors], axis=1).dropna()
    if len(data) <= factors.shape[1] + 1:
        raise ValueError("Too few complete months for spanning.")
    y = data.pop("__factor__").to_numpy(float)
    X = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    coefficients = np.linalg.lstsq(X, y, rcond=None)[0]
    residual = y - X @ coefficients
    scores = X * residual[:, None]
    meat = scores.T @ scores
    for lag in range(1, lags + 1):
        cross = scores[lag:].T @ scores[:-lag]
        meat += (1 - lag / (lags + 1)) * (cross + cross.T)
    inverse = np.linalg.inv(X.T @ X)
    standard_error = np.sqrt(np.diag(inverse @ meat @ inverse))
    n, k = X.shape
    alpha_t = float(coefficients[0] / standard_error[0])
    critical = stats.t.ppf(0.975, n - k)
    names = list(data.columns)
    total = (y - y.mean()) @ (y - y.mean())
    return {
        "alpha": float(12 * coefficients[0]),
        "alpha_t": alpha_t,
        "p": float(2 * stats.t.sf(abs(alpha_t), n - k)),
        "alpha_low": float(12 * (coefficients[0] - critical * standard_error[0])),
        "alpha_high": float(12 * (coefficients[0] + critical * standard_error[0])),
        "betas": dict(zip(names, coefficients[1:].astype(float))),
        "betas_t": dict(zip(names, (coefficients[1:] / standard_error[1:]).astype(float))),
        "r2": float(1 - (residual @ residual) / total),
        "months": int(n),
    }


def holm_adjust(p_values):
    """Holm step-down adjusted p-values."""
    if not p_values or any(not np.isfinite(p) or p < 0 or p > 1 for p in p_values.values()):
        raise ValueError("Invalid p-values.")
    ordered = sorted(p_values, key=p_values.get)
    adjusted = {}
    previous = 0.0
    count = len(ordered)
    for index, key in enumerate(ordered):
        previous = max(previous, (count - index) * float(p_values[key]))
        adjusted[key] = min(1.0, previous)
    return {key: adjusted[key] for key in p_values}


def evaluate_signals(dataset, signals, factors):
    """The IC and spanning evidence for every protocol variation."""
    joined = dataset.merge(signals, on=["date", "company_id"], how="left")
    output = {}
    for name in PROTOCOL["variations"]:
        ic = joined.groupby("date").apply(
            lambda group: group[name].corr(group["next_return"], method="spearman"),
            include_groups=False,
        )
        factor = factor_from_signal(dataset, signals, name)
        output[name] = {
            "ic_mean": float(ic.mean()), "ic_nw_t": _nw_t(ic),
            **spanning(factor, factors),
        }
    return output
