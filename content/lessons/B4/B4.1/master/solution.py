import numpy as np
import pandas as pd

TRADING_DAYS = 252
COLUMNS = ["since_launch", "annual_return", "annual_volatility", "bad_day", "tail_ratio", "max_drawdown"]


def panel(record):
    """The six fact-sheet figures for one portfolio's record (a Series of values from its launch)."""
    r = record.pct_change().dropna()
    n = len(r)
    total = record.iloc[-1] / record.iloc[0] - 1
    long_enough = n >= TRADING_DAYS
    mad = (r - r.median()).abs().median()
    return {
        "since_launch": total,
        "annual_return": (1 + total) ** (TRADING_DAYS / n) - 1 if long_enough else np.nan,
        "annual_volatility": r.std() * np.sqrt(TRADING_DAYS) if long_enough else np.nan,
        "bad_day": r.quantile(0.05),
        "tail_ratio": r.std() / (1.4826 * mad),
        "max_drawdown": (1 - record / record.cummax()).max(),
    }


def fact_sheet(values):
    """The risk and return panel for every portfolio in a DataFrame of daily values (NaN before launch).

    Returns a DataFrame indexed by portfolio, with COLUMNS; annual figures are NaN for records shorter
    than 252 daily returns.
    """
    rows = {name: panel(values[name].dropna()) for name in values.columns}
    return pd.DataFrame.from_dict(rows, orient="index", columns=COLUMNS)


models = pd.read_csv("model_portfolios.csv", index_col="date", parse_dates=True)
sheet = fact_sheet(models)
print(sheet.round(4))

growth_returns = models["growth"].dropna().pct_change().dropna()
FINDINGS = {
    "highest_annual_return": sheet["annual_return"].idxmax(),
    "growth_drag": float(growth_returns.mean() * TRADING_DAYS - sheet.loc["growth", "annual_return"]),
    "annualise_income": False,
    "caveat": "These figures describe one three-year window that included a bear market; they do not forecast "
              "returns, and three years cannot rank the portfolios' long-term expected returns.",
}
print(FINDINGS)
