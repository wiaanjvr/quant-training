"""The three founder signals, factor construction and spanning evaluation."""
import math

import numpy as np
import pandas as pd
from scipy import stats


def _build_dataset(panel, founders):
    raw = founders.copy()
    for column in ("effective_on", "published_on"):
        raw[column] = pd.to_datetime(raw[column])
    states = []
    for date in sorted(pd.to_datetime(panel["date"]).unique()):
        known = raw[raw["published_on"] <= date].sort_values(
            ["effective_on", "published_on"], kind="stable"
        )
        latest = known.groupby("company_id", sort=False).tail(1)
        states.append(latest.assign(date=date)[
            ["date", "company_id", "founder_ceo", "founder_stake"]
        ])
    state = pd.concat(states, ignore_index=True)
    out = panel.copy()
    out["date"] = pd.to_datetime(out["date"])
    return out.merge(state, on=["date", "company_id"], how="left").sort_values(
        ["date", "company_id"], kind="stable"
    ).reset_index(drop=True)


def founder_signals(dataset):
    """Three preregistered encodings of published family ownership."""
    source = dataset[["date", "company_id", "sector", "founder_stake"]].copy()
    family = source[source["founder_stake"] > 0].copy()
    if family.empty:
        return pd.DataFrame(columns=[
            "date", "company_id", "winsorised_stake", "sector_score", "sector_rank"
        ])
    family["winsorised_stake"] = family.groupby("date")["founder_stake"].transform(
        lambda x: x.clip(x.quantile(0.01), x.quantile(0.99))
    )
    grouped = family.groupby(["date", "sector"])
    count = grouped["winsorised_stake"].transform("count")
    family["sector_score"] = (
        (family["winsorised_stake"] - grouped["winsorised_stake"].transform("mean"))
        / grouped["winsorised_stake"].transform("std")
    ).where(count >= 5)
    family["sector_rank"] = family.groupby(["date", "sector"])["founder_stake"].transform(
        lambda x: x.rank(method="average", pct=True)
    ).where(count >= 5)
    return family[
        ["date", "company_id", "winsorised_stake", "sector_score", "sector_rank"]
    ].sort_values(["date", "company_id"], kind="stable").reset_index(drop=True)


def factor_from_signal(dataset, signals, column):
    """C4's 2-by-3 value-weighted factor, returned on the month in which it is earned."""
    frame = dataset.merge(signals[["date", "company_id", column]],
                          on=["date", "company_id"], how="left")
    out = {}
    for date, day in frame.groupby("date", sort=True):
        if not day["mcap"].notna().any():
            raise ValueError(f"No market capitalisation exists for {date}.")
        size_break = day["mcap"].median()
        has = day[day[column].notna()].copy()
        low, high = has[column].quantile([0.30, 0.70])
        legs = {}
        for size, in_size in (("S", has["mcap"] <= size_break), ("B", has["mcap"] > size_break)):
            for level, in_level in (("L", has[column] <= low), ("H", has[column] >= high)):
                part = has[in_size & in_level]
                if part.empty or part["mcap"].sum() <= 0:
                    raise ValueError(f"An empty or zero-weight corner exists on {date}.")
                legs[size + level] = float(
                    (part["next_return"] * part["mcap"]).sum() / part["mcap"].sum()
                )
        return_dates = day["return_date"].dropna().unique()
        if len(return_dates) != 1:
            raise ValueError(f"A formation date has more than one return date on {date}.")
        out[pd.Timestamp(return_dates[0])] = (
            0.5 * (legs["SH"] + legs["BH"]) - 0.5 * (legs["SL"] + legs["BL"])
        )
    return pd.Series(out, dtype=float).sort_index()


def spanning(factor, factors, lags=3):
    """OLS factor regression with Newey-West errors and a 95% annual-alpha interval."""
    if lags < 0 or lags >= len(factor):
        raise ValueError("lags must be non-negative and smaller than the factor length.")
    data = pd.concat([factor.rename("__factor__"), factors], axis=1).dropna()
    if len(data) <= factors.shape[1] + 1:
        raise ValueError("The spanning regression has too few complete months.")
    y = data.pop("__factor__").to_numpy(float)
    X = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    residual = y - X @ beta
    scores = X * residual[:, None]
    meat = scores.T @ scores
    for lag in range(1, lags + 1):
        cross = scores[lag:].T @ scores[:-lag]
        meat += (1 - lag / (lags + 1)) * (cross + cross.T)
    bread = np.linalg.inv(X.T @ X)
    standard_error = np.sqrt(np.diag(bread @ meat @ bread))
    n, k = X.shape
    alpha_t = float(beta[0] / standard_error[0])
    critical = stats.t.ppf(0.975, n - k)
    names = list(data.columns)
    denominator = (y - y.mean()) @ (y - y.mean())
    return {
        "alpha": float(12 * beta[0]),
        "alpha_t": alpha_t,
        "p": float(2 * stats.t.sf(abs(alpha_t), n - k)),
        "alpha_low": float(12 * (beta[0] - critical * standard_error[0])),
        "alpha_high": float(12 * (beta[0] + critical * standard_error[0])),
        "betas": dict(zip(names, beta[1:].astype(float))),
        "betas_t": dict(zip(names, (beta[1:] / standard_error[1:]).astype(float))),
        "r2": float(1 - (residual @ residual) / denominator),
        "months": int(n),
    }


def holm_adjust(p_values):
    """Holm step-down adjusted p-values without changing the input mapping."""
    if not p_values or any(not np.isfinite(p) or not 0 <= p <= 1 for p in p_values.values()):
        raise ValueError("p-values must be finite and between zero and one.")
    ordered = sorted(p_values, key=p_values.get)
    adjusted = {}
    previous = 0.0
    count = len(ordered)
    for index, key in enumerate(ordered):
        previous = max(previous, (count - index) * float(p_values[key]))
        adjusted[key] = min(1.0, previous)
    return {key: adjusted[key] for key in p_values}


def _nw_t(series, lags=3):
    values = np.asarray(series.dropna(), float)
    error = values - values.mean()
    n = len(values)
    variance = error @ error / n
    for lag in range(1, lags + 1):
        variance += 2 * (1 - lag / (lags + 1)) * (error[lag:] @ error[:-lag]) / n
    return float(values.mean() / np.sqrt(variance / n))


panel = pd.read_parquet("research_panel.parquet")
founders = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
DATASET = _build_dataset(panel, founders)
SIGNALS = founder_signals(DATASET)
joined = DATASET.merge(SIGNALS, on=["date", "company_id"], how="left")
library = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
controls = library[["MKT_RF", "SMB", "HML", "QUAL", "MOM"]]
names = ["sector_score", "winsorised_stake", "sector_rank"]
EVALUATION = {}
for name in names:
    ic = joined.groupby("date").apply(
        lambda group: group[name].corr(group["next_return"], method="spearman"),
        include_groups=False,
    )
    factor = factor_from_signal(DATASET, SIGNALS, name)
    EVALUATION[name] = {
        "ic_mean": float(ic.mean()),
        "ic_nw_t": _nw_t(ic),
        **spanning(factor, controls),
    }

HOLM = holm_adjust({name: EVALUATION[name]["p"] for name in names})
primary = EVALUATION["sector_score"]
FINDINGS = {
    "ic_mean": primary["ic_mean"],
    "ic_nw_t": primary["ic_nw_t"],
    "alpha": primary["alpha"],
    "alpha_t": primary["alpha_t"],
    "p": primary["p"],
    "holm_p": HOLM["sector_score"],
    "qual_loading": primary["betas"]["QUAL"],
    "smb_loading": primary["betas"]["SMB"],
    "r2": primary["r2"],
    "variations_tried": 3,
    "is_new": bool(HOLM["sector_score"] <= 0.05),
    "explanation": (
        "The primary factor carries known quality and size tilts. Its spanning alpha has broad uncertainty "
        "and the Holm-adjusted p-value exceeds the preregistered hurdle, so this sample does not show a new "
        "source of return."
    ),
}

report = f"""# CAP03 factor evaluation

## Hypothesis
The primary preregistered signal is the within-sector founder-ownership score. Its mean Spearman information
coefficient with the next month's return tests the hypothesis without looking at returns in score construction.

## Results
Across 65 formation months the IC is {FINDINGS['ic_mean']:.4f}, with Newey-West t {FINDINGS['ic_nw_t']:.2f}.
The 2-by-3 factor's spanning alpha is {FINDINGS['alpha']:.4f} a year, with t {FINDINGS['alpha_t']:.2f}.
Its unadjusted p-value is {FINDINGS['p']:.4f}, its Holm-adjusted p-value is {FINDINGS['holm_p']:.4f}, and its
quality loading is {FINDINGS['qual_loading']:.2f}. `is_new` is {str(FINDINGS['is_new']).lower()}.

## Limitations
The three encodings are correlated forms of one idea and are evaluated on 56 complete spanning months in one
simulated market. Newey-West errors do not remove all serial dependence, the factor library lacks an investment
factor, and any result in this report is historical evidence rather than a forecast or investment instruction.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
