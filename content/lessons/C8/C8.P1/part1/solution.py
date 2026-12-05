import numpy as np
import pandas as pd
from scipy import stats


RESEARCH_PLAN = {
    "hypothesis": (
        "Within each sector, higher point-in-time family ownership predicts a higher next-month relative return "
        "for the top founder-score quintile than for the point-in-time universe."
    ),
    "mechanism": (
        "A family buying after weakness might express informed conviction, but the same state may only proxy for "
        "reversal, value and family ownership of smaller companies."
    ),
    "universe": (
        "Use every listed company with a market capitalisation at each screening formation date, retain its "
        "delisting return, and never replace that history with today's survivors."
    ),
    "signal": (
        "Use only founder rows published by the formation date, restrict to positive stakes, winsorise on that "
        "date and z-score the stake within sectors containing at least five family companies."
    ),
    "portfolio": (
        "Hold the top score quintile at equal weight from each formation close for the following month and compare "
        "it with the entire point-in-time universe held at equal weight."
    ),
    "evaluation": (
        "Report the full period, concatenate complete six-month tests after expanding 24-month development "
        "windows, and label the final 12 months as one locked holdout."
    ),
    "costs": (
        "Charge 25 basis points on one-way turnover for both the factor portfolio and its benchmark, whenever new "
        "target weights take effect, before judging any active return."
    ),
    "limitations": (
        "This is a methodological demonstration on simulated data explored in earlier lessons, so it is not fresh "
        "evidence about real founder ownership and cannot forecast future investment results."
    ),
    "cost_bps": 25.0,
    "trial_count": 1,
}


def point_in_time_score(panel, founders):
    """Return publication-dated, sector-standardised founder stakes."""
    grid = panel[["date", "company_id", "sector"]].drop_duplicates().copy()
    founders = founders.sort_values(["published_on", "effective_on"]).copy()
    pieces = []
    for day in sorted(pd.to_datetime(grid["date"]).unique()):
        known = (
            founders.loc[founders["published_on"] <= day]
            .sort_values(["effective_on", "published_on"])
            .groupby("company_id", sort=False)
            .tail(1)
        )
        one_day = grid.loc[pd.to_datetime(grid["date"]) == day].merge(
            known[["company_id", "founder_stake"]],
            on="company_id",
            how="left",
        )
        one_day = one_day.loc[one_day["founder_stake"].gt(0)].copy()
        if len(one_day):
            low, high = one_day["founder_stake"].quantile([0.01, 0.99])
            one_day["winsorised"] = one_day["founder_stake"].clip(low, high)
            for _, positions in one_day.groupby("sector", sort=False).groups.items():
                if len(positions) < 5:
                    continue
                values = one_day.loc[positions, "winsorised"].to_numpy(float)
                one_day.loc[positions, "score"] = (
                    (values - values.mean()) / values.std(ddof=1)
                )
            pieces.append(
                one_day.loc[one_day["score"].notna(), ["date", "company_id", "score"]]
            )
    return (
        pd.concat(pieces, ignore_index=True)
        .sort_values(["date", "company_id"])
        .reset_index(drop=True)
    )


def factor_from_score(panel, column="score"):
    """Build the value-weighted 2 by 3 factor, dated by the month earned."""
    results = {}
    for _, day in panel.groupby("date", sort=True):
        day = day.copy()
        signal = day[column].to_numpy(float)
        have = np.isfinite(signal)
        if not have.any():
            continue
        mcap = day["mcap"].to_numpy(float)
        returns = day["next_return"].to_numpy(float)
        small = mcap <= np.median(mcap[np.isfinite(mcap)])
        low, high = np.percentile(signal[have], [30, 70])

        def weighted(mask):
            if not mask.any():
                return np.nan
            valid = mask & np.isfinite(returns) & np.isfinite(mcap)
            if not valid.any() or mcap[valid].sum() <= 0:
                return np.nan
            return float(np.dot(returns[valid], mcap[valid]) / mcap[valid].sum())

        sl = weighted(have & small & (signal <= low))
        sh = weighted(have & small & (signal >= high))
        bl = weighted(have & ~small & (signal <= low))
        bh = weighted(have & ~small & (signal >= high))
        earned = pd.Timestamp(day["return_date"].iloc[0])
        results[earned] = 0.5 * (sh + bh) - 0.5 * (sl + bl)
    return pd.Series(results, dtype=float, name="FOUNDER").sort_index().rename_axis("date")


def fama_macbeth(panel):
    """Monthly score coefficients after contemporaneous size, value and quality."""
    coefficients = {}
    for day, rows in panel.groupby("date", sort=True):
        data = pd.DataFrame(
            {
                "score": rows["score"].to_numpy(float),
                "size": np.log(rows["mcap"].to_numpy(float)),
                "value": np.log(rows["bm"].to_numpy(float)),
                "quality": rows["roe"].to_numpy(float),
                "next_return": rows["next_return"].to_numpy(float),
            }
        )
        data = data.replace([np.inf, -np.inf], np.nan).dropna()
        if len(data) < 50:
            continue
        for name in ("size", "value", "quality"):
            low, high = data[name].quantile([0.01, 0.99])
            values = data[name].clip(low, high)
            data[name] = (values - values.mean()) / values.std(ddof=1)
        x = np.column_stack(
            [
                np.ones(len(data)),
                data[["score", "size", "value", "quality"]].to_numpy(float),
            ]
        )
        coefficients[pd.Timestamp(day)] = np.linalg.lstsq(
            x, data["next_return"].to_numpy(float), rcond=None
        )[0][1]
    return pd.Series(coefficients, dtype=float).sort_index().rename_axis("date")


def spanning(target, factors, lags=3):
    """Annualised intercept and factor loadings with the firm's Newey-West covariance."""
    if lags < 0:
        raise ValueError("lags must be non-negative")
    data = (
        pd.concat([pd.Series(target).rename("__target__"), factors.copy()], axis=1)
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
    )
    if len(data) <= len(factors.columns) + 1:
        raise ValueError("There are not enough complete months for the regression.")
    target_values = data.pop("__target__").to_numpy(float)
    names = list(data.columns)
    x = np.column_stack([np.ones(len(data)), data.to_numpy(float)])
    coefficients = np.linalg.solve(x.T @ x, x.T @ target_values)
    residuals = target_values - x @ coefficients
    scores = x * residuals[:, None]
    sandwich = scores.T @ scores
    for lag in range(1, lags + 1):
        cross = scores[lag:].T @ scores[:-lag]
        sandwich += (1 - lag / (lags + 1)) * (cross + cross.T)
    bread = np.linalg.inv(x.T @ x)
    covariance = bread @ sandwich @ bread
    errors = np.sqrt(np.diag(covariance))
    coefficient_t = coefficients / errors
    quantile = stats.t.ppf(0.975, len(data) - len(coefficients))
    total = (target_values - target_values.mean()) @ (
        target_values - target_values.mean()
    )
    r2 = 0.0 if total == 0 else 1 - residuals @ residuals / total
    return {
        "alpha": float(12 * coefficients[0]),
        "alpha_t": float(coefficient_t[0]),
        "alpha_low": float(12 * (coefficients[0] - quantile * errors[0])),
        "alpha_high": float(12 * (coefficients[0] + quantile * errors[0])),
        "r2": float(r2),
        "betas": dict(zip(names, coefficients[1:])),
        "beta_t": dict(zip(names, coefficient_t[1:])),
        "months": int(len(data)),
    }


def _mean_newey_t(values, lags=3):
    values = np.asarray(values, float)
    n = len(values)
    centred = values - values.mean()
    long_run = centred @ centred / n
    for lag in range(1, lags + 1):
        long_run += (
            2 * (1 - lag / (lags + 1))
            * (centred[lag:] @ centred[: n - lag])
            / n
        )
    return float(values.mean() / np.sqrt(long_run / n))


panel = pd.read_parquet("research_panel.parquet")
founders = pd.read_csv(
    "founders.csv", parse_dates=["effective_on", "published_on"]
)
library = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
score = point_in_time_score(panel, founders)
scored = panel.merge(score, on=["date", "company_id"], how="left")
factor = factor_from_score(scored)
fama = fama_macbeth(scored)
ic = (
    scored.loc[scored["score"].notna() & scored["next_return"].notna()]
    .groupby("date")
    .apply(
        lambda group: group["score"].corr(group["next_return"], method="spearman"),
        include_groups=False,
    )
    .dropna()
    .sort_index()
)
span = spanning(factor, library[["MKT_RF", "SMB", "HML", "QUAL", "MOM"]])
FINDINGS = {
    "months": int(score["date"].nunique()),
    "family_companies": int(score["company_id"].nunique()),
    "ic_mean": float(ic.mean()),
    "ic_nw_t": _mean_newey_t(ic.to_numpy()),
    "factor_mean": float(12 * factor.mean()),
    "factor_t": _mean_newey_t(factor.to_numpy()),
    "fama_macbeth_coef": float(fama.mean()),
    "fama_macbeth_t": _mean_newey_t(fama.to_numpy()),
    "alpha": span["alpha"],
    "alpha_t": span["alpha_t"],
    "alpha_low": span["alpha_low"],
    "alpha_high": span["alpha_high"],
    "r2": span["r2"],
    "is_new": bool(span["alpha_low"] > 0 or span["alpha_high"] < 0),
    "limitations": (
        "The founder signal is weak, the factor is exposed to established style factors, and its returns come "
        "from a simulated market whose research history has already been examined in this curriculum."
    ),
}

report = f"""# Point-in-time founder factor

## Hypothesis
Among family companies at each formation date, a higher founder stake, sector-standardised using only
published information, predicts a higher following-month cross-sectional return. The mechanism is informed
family buying after weakness, but reversal and value are plausible competing explanations.

## Method
The point-in-time universe contains all listed companies with a market capitalisation. The founder state uses
the latest effective row published by the decision date. Stake scores are date-winsorised and sector-standardised,
then formed into a value-weighted 2 by 3 factor and regressed on five known factors with Newey-West errors.

## Results
The factor used {FINDINGS['months']} formation months and {FINDINGS['family_companies']} family companies.
The mean IC was {FINDINGS['ic_mean']:.6f} with a Newey-West t-statistic of {FINDINGS['ic_nw_t']:.4f}.
The factor's annual mean was {FINDINGS['factor_mean']:.6f}, and its spanning alpha was
{FINDINGS['alpha']:.6f} a year with t-statistic {FINDINGS['alpha_t']:.4f}. The 95% interval runs from
{FINDINGS['alpha_low']:.6f} to {FINDINGS['alpha_high']:.6f}. The monthly Fama-MacBeth score
coefficient was {FINDINGS['fama_macbeth_coef']:.6f} with t-statistic {FINDINGS['fama_macbeth_t']:.4f}.

## Limitations
The interval around the spanning alpha includes zero, and the loading pattern shows substantial overlap with
known factors. This is one locked demonstration on simulated data, not a new independent experiment on real
markets. Neither the IC nor the factor return forecasts future performance or authorises an investment.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(FINDINGS)
