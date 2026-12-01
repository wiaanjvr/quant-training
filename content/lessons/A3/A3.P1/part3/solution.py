# Screener v1, part 3: the screen.
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

COLUMNS = [
    "name", "sector", "currency", "price_date", "close", "market_cap_m",
    "pe", "pb", "ev_ebitda", "fcf_yield", "dividend_yield", "roe", "debt_to_equity",
]


def positive_ratio(numerator, denominator):
    """numerator / denominator where the denominator is positive; NaN where it is not, or is missing."""
    return (numerator / denominator).where(denominator > 0)


def latest_closes(prices):
    """Each ticker's close on the latest date for which it has one, indexed by ticker."""
    in_date_order = prices.sort_values(["ticker", "date"])
    return in_date_order.groupby("ticker").tail(1).set_index("ticker")[["date", "close"]]


def build_universe(folder, fiscal_year=2025):
    """The universe table: one row per security, multiples computed from statements and latest closes."""
    folder = Path(folder)
    securities = pd.read_csv(folder / "securities.csv")
    fundamentals = pd.read_csv(folder / "fundamentals.csv")
    prices = pd.read_csv(folder / "prices.csv", parse_dates=["date"])

    universe = securities.set_index("ticker")[["name", "sector", "currency"]].sort_index()
    statements = fundamentals[fundamentals["fiscal_year"] == fiscal_year].set_index("ticker").reindex(universe.index)
    latest = latest_closes(prices).reindex(universe.index)

    universe["price_date"] = latest["date"]
    universe["close"] = latest["close"]
    universe["market_cap_m"] = universe["close"] * statements["shares_m"]

    market_cap = universe["market_cap_m"]
    enterprise_value = market_cap + statements["total_debt_m"]  # no cash figure: gross debt, not net
    universe["pe"] = positive_ratio(market_cap, statements["net_income_m"])
    universe["pb"] = positive_ratio(market_cap, statements["total_equity_m"])
    universe["ev_ebitda"] = positive_ratio(enterprise_value, statements["ebitda_m"]).where(
        universe["sector"] != "Financials"
    )
    universe["fcf_yield"] = positive_ratio(statements["free_cash_flow_m"], market_cap)
    universe["dividend_yield"] = positive_ratio(statements["dividend_per_share"], universe["close"])
    universe["roe"] = positive_ratio(statements["net_income_m"], statements["total_equity_m"])
    universe["debt_to_equity"] = positive_ratio(statements["total_debt_m"], statements["total_equity_m"])

    universe.index.name = "ticker"
    return universe[COLUMNS]


def sector_zscores(universe, columns, limits=(0.05, 0.95)):
    """Each column winsorised across the universe, then standardised within each sector.

    Returns a DataFrame with the universe's index and one float column per name in `columns`. NaN stays
    NaN and takes no part in any quantile, mean or standard deviation; a sector with no spread gives NaN.
    """
    values = universe[list(columns)].astype(float)
    # Quantiles skip NaN; clip(axis=1) applies each column's own bounds.
    clipped = values.clip(lower=values.quantile(limits[0]), upper=values.quantile(limits[1]), axis=1)
    by_sector = clipped.groupby(universe["sector"])
    spread = by_sector.transform("std")
    zscores = (clipped - by_sector.transform("mean")) / spread
    # One defined value gives a NaN spread; identical values a spread of exactly zero, while their mean can
    # be off in the last digit, which would make (x - mean) / 0 an infinity. Neither can measure anyone.
    return zscores.where(spread > 0)


LOWER_IS_BETTER = ["pe", "pb", "ev_ebitda", "debt_to_equity"]
HIGHER_IS_BETTER = ["fcf_yield", "dividend_yield", "roe"]
DIRECTION = pd.Series({**{metric: -1.0 for metric in LOWER_IS_BETTER}, **{metric: 1.0 for metric in HIGHER_IS_BETTER}})


def screen(universe, rank_by, *, max_pe=None, max_pb=None, max_ev_ebitda=None, max_debt_to_equity=None,
           min_fcf_yield=None, min_dividend_yield=None, min_roe=None, sectors=None, top=None,
           limits=(0.05, 0.95)):
    """The companies that pass every criterion given, ranked by their sector-relative score."""
    rank_by = list(rank_by)
    unknown = [metric for metric in rank_by if metric not in DIRECTION.index]
    if not rank_by or unknown:
        raise ValueError(f"rank_by must name one or more of {list(DIRECTION.index)}; got {rank_by!r}")

    # Scores come from the whole universe, before any criterion: a company's standing in its sector
    # must not depend on which other companies a screen happens to keep.
    signed = sector_zscores(universe, rank_by, limits) * DIRECTION[rank_by]
    score = signed.mean(axis=1, skipna=False)  # undefined on any metric: no score at all

    keep = pd.Series(True, index=universe.index)
    for metric, limit in [("pe", max_pe), ("pb", max_pb), ("ev_ebitda", max_ev_ebitda),
                          ("debt_to_equity", max_debt_to_equity)]:
        if limit is not None:
            keep &= universe[metric] <= limit  # NaN <= limit is False: undefined never passes
    for metric, limit in [("fcf_yield", min_fcf_yield), ("dividend_yield", min_dividend_yield), ("roe", min_roe)]:
        if limit is not None:
            keep &= universe[metric] >= limit
    if sectors is not None:
        keep &= universe["sector"].isin(list(sectors))

    result = universe.loc[keep, ["name", "sector", *rank_by]].assign(score=score[keep])
    # Highest score first, ties by ticker; companies with no score last, by ticker.
    result = result.sort_values(["score", "ticker"], ascending=[False, True], na_position="last")
    return result if top is None else result.head(top)


def plot_scores(result, title):
    """Horizontal bars of each scored company's score, best at the top, measured from the sector average."""
    scored = result["score"].dropna()
    fig, ax = plt.subplots(figsize=(7, min(12, 1.5 + 0.3 * len(scored))))
    ax.barh(list(scored.index), scored.to_numpy(), color="#4FA89A")
    ax.invert_yaxis()  # the first row of the result, the best, at the top
    ax.axvline(0.0, color="#6E7885", linewidth=1)
    ax.set_xlabel("Score: standard deviations from the sector average (higher is better)")
    ax.set_title(title)
    fig.tight_layout()
    return fig


universe = build_universe(".")
value = screen(universe, ["pe", "ev_ebitda", "fcf_yield"], max_debt_to_equity=1.0)
print(value.head(10))
plot_scores(value.head(12), "Cheap for its sector, modestly borrowed")
