import pandas as pd
import plotly.express as px


def multiples_at(fundamentals, securities, prices, fiscal_year):
    """P/E and EV/EBITDA at the end of a fiscal year: each company's last close in that year over that year's accounts.

    Raises ValueError if `prices` has no close in the year or `fundamentals` has no accounts for it.
    """
    dated = prices.assign(date=pd.to_datetime(prices["date"]))  # a new table; the caller's is untouched
    in_year = dated[dated["date"].dt.year == fiscal_year]
    fy =fundamentals[fundamentals["fiscal_year"] == fiscal_year].set_index("ticker")
    if in_year.empty or fy.empty:
        raise ValueError(f"no closing prices or accounts for fiscal year {fiscal_year}")
    close = in_year.sort_values("date").groupby("ticker")["close"].last()

    table = securities.set_index("ticker")[["name", "sector"]].copy()
    table["market_cap_m"] = close * fy["shares_m"]
    table["pe"] = (table["market_cap_m"] / fy["net_income_m"]).where(fy["net_income_m"] > 0)
    meaningful = (fy["ebitda_m"] > 0) & (table["sector"] != "Financials")
    table["ev_ebitda"] = ((table["market_cap_m"] + fy["total_debt_m"]) / fy["ebitda_m"]).where(meaningful)
    return table


def flag_extremes(values):
    """Tickers whose multiple is above Q3 + 1.5 x IQR of the meaningful values, sorted."""
    meaningful = values.dropna()
    q1, q3 = meaningful.quantile(0.25), meaningful.quantile(0.75)
    fence = q3 + 1.5 * (q3 - q1)
    return sorted(meaningful[meaningful > fence].index)


def sector_view(table, multiple, label):
    """Interactive strip of one multiple by sector, on a log axis, every company named on hover."""
    shown = table.dropna(subset=[multiple]).rename_axis("ticker").reset_index()
    missing = len(table) - len(shown)
    fig = px.scatter(
        shown,
        x=multiple,
        y="sector",
        color="sector",
        hover_name="name",
        hover_data=["ticker"],
        log_x=True,
        title=f"{label} by sector: {len(shown)} companies, {missing} not meaningful",
    )
    fig.update_layout(xaxis_title=label, yaxis_title="", showlegend=False)
    return fig


# Scratch area: the year Healthcare looked dearest.
fundamentals = pd.read_csv("fundamentals.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])

table = multiples_at(fundamentals, securities, prices, 2024)
print("Extreme P/E:", flag_extremes(table["pe"]))
print("Extreme EV/EBITDA:", flag_extremes(table["ev_ebitda"]))
pe_view = sector_view(table, "pe", "P/E (x)")
pe_view.show()
