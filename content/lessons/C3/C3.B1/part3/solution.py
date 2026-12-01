import json

import numpy as np
import pandas as pd

SPREAD_BANDS = [(6.5, 0.0135), (4.0, 0.0165), (2.0, 0.0340)]  # (lowest interest cover, spread); below 2: 0.0480
LOWEST_SPREAD, HIGHEST_SPREAD = 0.0135, 0.0480


def annual_effective(quoted, currency):
    """A quoted government-style yield as an annual effective rate: once a year for EUR, twice otherwise."""
    per_year = 1 if currency == "EUR" else 2
    return (1 + quoted / per_year) ** per_year - 1


def house_spread(operating_profit, interest_expense):
    """The house credit spread for a company's interest cover."""
    if interest_expense == 0:
        return LOWEST_SPREAD
    cover = operating_profit / interest_expense
    for lowest_cover, spread in SPREAD_BANDS:
        if cover >= lowest_cover:
            return spread
    return HIGHEST_SPREAD


def one_row(table, **conditions):
    """The single row of `table` matching every column = value condition."""
    mask = pd.Series(True, index=table.index)
    for column, value in conditions.items():
        mask &= table[column] == value
    rows = table[mask]
    if rows.empty:
        raise ValueError(f"no row for {conditions}")
    return rows.iloc[0]


def cost_of_capital(ticker, notes, date, securities, prices, balance_sheet, income, curves, equity_risk_premium=0.05):
    """WACC and its parts for `ticker` on `date`, by the house rules, from the accounts of the notes' year."""
    if notes["ticker"] != ticker:
        raise ValueError(f"the notes are for {notes['ticker']}, not {ticker}")
    year = notes["fiscal_year"]
    security = one_row(securities, ticker=ticker)
    accounts = one_row(income, ticker=ticker, fiscal_year=year)
    position = one_row(balance_sheet, ticker=ticker, fiscal_year=year)
    close = one_row(prices, ticker=ticker, date=date)["close"]
    quoted = one_row(curves, date=date, currency=security["currency"], tenor="10Y")["yield"]

    risk_free = annual_effective(quoted, security["currency"])
    cost_of_equity = risk_free + security["beta"] * equity_risk_premium
    spread = house_spread(accounts["operating_profit_m"], accounts["interest_expense_m"])
    cost_of_debt = annual_effective(quoted + spread, security["currency"])
    pre_tax = accounts["pre_tax_income_m"]
    tax_rate = accounts["tax_expense_m"] / pre_tax if pre_tax > 0 else 0.0

    equity_value = close * position["shares_year_end_m"]
    debt_value = position["short_term_debt_m"] + position["long_term_debt_m"] + notes["lease_liabilities_m"]
    total = equity_value + debt_value
    wacc = equity_value / total * cost_of_equity + debt_value / total * cost_of_debt * (1 - tax_rate)
    return {key: float(value) for key, value in {
        "risk_free": risk_free, "cost_of_equity": cost_of_equity, "cost_of_debt": cost_of_debt,
        "tax_rate": tax_rate, "equity_value": equity_value, "debt_value": debt_value, "wacc": wacc,
    }.items()}


def dcf(revenue_0, nwc_0, drivers, wacc, terminal_growth):
    """Enterprise value from an explicit FCFF forecast and a perpetuity-growth terminal value, with the
    terminal value's share of the total and the exit multiple it implies."""
    if wacc <= terminal_growth:
        raise ValueError("the WACC must be above terminal growth")
    growth = np.asarray(drivers["growth"], dtype=float)
    years = np.arange(1, len(growth) + 1)
    revenue = revenue_0 * np.cumprod(1 + growth)
    ebitda = revenue * drivers["ebitda_margin"]
    depreciation = revenue * drivers["da_pct"]
    working_capital = revenue * drivers["nwc_pct"]
    fcff = ((ebitda - depreciation) * (1 - drivers["tax_rate"]) + depreciation
            - revenue * drivers["capex_pct"] - np.diff(np.concatenate([[nwc_0], working_capital])))
    discount = (1 + wacc) ** -years
    terminal = fcff[-1] * (1 + terminal_growth) / (wacc - terminal_growth)
    enterprise_value = float((fcff * discount).sum() + terminal * discount[-1])
    return {
        "fcff": [float(x) for x in fcff],
        "enterprise_value": enterprise_value,
        "terminal_share": float(terminal * discount[-1] / enterprise_value),
        "exit_multiple": float(terminal / ebitda[-1]),
    }


def per_share(enterprise_value, ticker, notes, balance_sheet, price):
    """Equity value, diluted shares and value per share from an enterprise value, by the house bridge."""
    if notes["ticker"] != ticker:
        raise ValueError(f"the notes are for {notes['ticker']}, not {ticker}")
    position = one_row(balance_sheet, ticker=ticker, fiscal_year=notes["fiscal_year"])
    borrowings = position["short_term_debt_m"] + position["long_term_debt_m"]
    equity = (enterprise_value - borrowings + position["cash_m"] - notes["lease_liabilities_m"]
              - notes["non_controlling_interests_m"] + notes["associates_m"])
    extra = sum(o["number"] * (1 - o["strike"] / price) for o in notes["options"] if o["strike"] < price)
    shares = position["shares_year_end_m"] + extra
    return {"equity_value": float(equity), "diluted_shares": float(shares), "value_per_share": float(equity / shares)}


def comps_cross_check(ticker, fiscal_year, price_date, fundamentals, balance_sheet, securities, prices):
    """Peers by the committee's rule, their median EV/EBITDA and P/E, and the prices those imply for `ticker`."""
    sector = one_row(securities, ticker=ticker)["sector"]
    year = (
        fundamentals[fundamentals["fiscal_year"] == fiscal_year]
        .merge(securities[["ticker", "sector"]], on="ticker")
        .merge(balance_sheet[balance_sheet["fiscal_year"] == fiscal_year][["ticker", "cash_m"]], on="ticker")
        .merge(prices[prices["date"] == price_date][["ticker", "close"]], on="ticker")
        .set_index("ticker")
    )
    year["net_debt_m"] = year["total_debt_m"] - year["cash_m"]
    year["market_cap_m"] = year["close"] * year["shares_m"]
    year["ev_ebitda"] = (year["market_cap_m"] + year["net_debt_m"]) / year["ebitda_m"]
    year["pe"] = year["market_cap_m"] / year["net_income_m"]

    is_peer = (year["sector"] == sector) & (year.index != ticker) & (year["ebitda_m"] > 0) & (year["net_income_m"] > 0)
    peers = year[is_peer]
    target = year.loc[ticker]
    ev_median, pe_median = peers["ev_ebitda"].median(), peers["pe"].median()
    return {
        "peers": sorted(peers.index),
        "ev_ebitda_median": float(ev_median),
        "pe_median": float(pe_median),
        "ev_ebitda_price": float((ev_median * target["ebitda_m"] - target["net_debt_m"]) / target["shares_m"]),
        "pe_price": float(pe_median * target["net_income_m"] / target["shares_m"]),
    }


securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv")
balance_sheet = pd.read_csv("balance_sheet.csv")
income = pd.read_csv("income_statement.csv")
curves = pd.read_csv("yield_curves.csv")
with open("wren_notes_fy2025.json", encoding="utf-8") as handle:
    notes = json.load(handle)

capital = cost_of_capital("WRH", notes, "2026-10-30", securities, prices, balance_sheet, income, curves)
wren_2025 = one_row(income, ticker="WRH", fiscal_year=2025)
wren_bs = one_row(balance_sheet, ticker="WRH", fiscal_year=2025)
base_case = {"growth": [0.07, 0.065, 0.06, 0.05, 0.04], "ebitda_margin": 0.228, "da_pct": 0.05,
             "capex_pct": 0.055, "nwc_pct": 0.124, "tax_rate": capital["tax_rate"]}
nwc_0 = wren_bs["receivables_m"] + wren_bs["inventory_m"] - wren_bs["payables_m"]
valuation = dcf(wren_2025["revenue_m"], nwc_0, base_case, capital["wacc"], 0.03)

fundamentals = pd.read_csv("fundamentals.csv")
PRICE = 72.85
bridge = per_share(valuation["enterprise_value"], "WRH", notes, balance_sheet, PRICE)
comps = comps_cross_check("WRH", 2025, "2026-10-30", fundamentals, balance_sheet, securities, prices)

# ---- Research's model of Wren, built from parts 1 and 2 ----------------------------------------------------
BASE_GROWTH = np.array(base_case["growth"])
BASE = {"growth_shift": 0.0, "ebitda_margin": 0.228, "capex_pct": 0.055, "wacc": capital["wacc"], "terminal_growth": 0.03}


def wren_value(drivers):
    """Value per share (USD) for a dict of the five drivers in BASE; growth_shift is added to every year's growth."""
    case = {**base_case, "growth": list(BASE_GROWTH + drivers["growth_shift"]),
            "ebitda_margin": drivers["ebitda_margin"], "capex_pct": drivers["capex_pct"]}
    enterprise_value = dcf(wren_2025["revenue_m"], nwc_0, case, drivers["wacc"], drivers["terminal_growth"])["enterprise_value"]
    return per_share(enterprise_value, "WRH", notes, balance_sheet, PRICE)["value_per_share"]


def wren_values(growth_shift, ebitda_margin, capex_pct, wacc, terminal_growth):
    """The same model for arrays of drivers (broadcast together): one value per share per set of inputs."""
    shift, margin, capex, rate, perpetual = [np.asarray(x, dtype=float)[..., None]
                                             for x in np.broadcast_arrays(growth_shift, ebitda_margin, capex_pct, wacc, terminal_growth)]
    years = np.arange(1, len(BASE_GROWTH) + 1)
    revenue = wren_2025["revenue_m"] * np.cumprod(1 + BASE_GROWTH + shift, axis=-1)
    depreciation = revenue * base_case["da_pct"]
    working_capital = revenue * base_case["nwc_pct"]
    opening = np.concatenate([np.full(working_capital[..., :1].shape, nwc_0), working_capital[..., :-1]], axis=-1)
    fcff = ((revenue * margin - depreciation) * (1 - base_case["tax_rate"]) + depreciation - revenue * capex
            - (working_capital - opening))
    discount = (1 + rate) ** -years
    terminal = fcff[..., -1] * (1 + perpetual[..., 0]) / (rate[..., 0] - perpetual[..., 0])
    enterprise_value = (fcff * discount).sum(axis=-1) + terminal * discount[..., -1]
    at_base = per_share(0.0, "WRH", notes, balance_sheet, PRICE)
    return (enterprise_value + at_base["equity_value"]) / at_base["diluted_shares"]



# ---- Part 3 ----------------------------------------------------------------------------------------------

def tornado(model, base, ranges):
    """One-way sensitivities: each driver at the ends of its range, the others at base, largest swing first."""
    rows = {}
    for driver, (low, high) in ranges.items():
        low_value, high_value = model({**base, driver: low}), model({**base, driver: high})
        rows[driver] = {"low_value": low_value, "high_value": high_value, "swing": abs(high_value - low_value)}
    table = pd.DataFrame.from_dict(rows, orient="index")[["low_value", "high_value", "swing"]]
    return table.sort_values("swing", ascending=False)


def simulate_values(n, rng, base):
    """n values per share on the committee's view of the five drivers, drawn only from `rng`."""
    return np.asarray(wren_values(
        rng.normal(0.0, 0.015, n),
        rng.normal(0.228, 0.012, n),
        rng.uniform(0.045, 0.065, n),
        rng.uniform(base["wacc"] - 0.01, base["wacc"] + 0.01, n),
        rng.uniform(0.02, 0.035, n),
    ))


RANGES = {
    "growth_shift": (-0.03, 0.03),
    "ebitda_margin": (0.20, 0.25),
    "capex_pct": (0.045, 0.065),
    "wacc": (BASE["wacc"] - 0.01, BASE["wacc"] + 0.01),
    "terminal_growth": (0.02, 0.035),
}
BEAR = {**BASE, "growth_shift": -0.03, "ebitda_margin": 0.20, "capex_pct": 0.065, "wacc": BASE["wacc"] + 0.01,
        "terminal_growth": 0.02}
BULL = {**BASE, "growth_shift": 0.02, "ebitda_margin": 0.245, "wacc": BASE["wacc"] - 0.005, "terminal_growth": 0.035}
STEP = 5

ranking = tornado(wren_value, BASE, RANGES)
values = simulate_values(20_000, np.random.default_rng(20261201), BASE)
p10, p50, p90 = np.percentile(values, [10, 50, 90])
low, high = float(np.floor(p10 / STEP) * STEP), float(np.ceil(p90 / STEP) * STEP)
verdict = "below the range" if PRICE < low else "above the range" if PRICE > high else "within the range"

FINDINGS = {
    "range_low": low,
    "range_high": high,
    "central": float(np.round(p50 / STEP) * STEP),
    "verdict": verdict,
    "bear_value": wren_value(BEAR),
    "bull_value": wren_value(BULL),
    "risk_1": ranking.index[0],
    "risk_2": ranking.index[1],
    "risk_3": ranking.index[2],
    "comps_in_range": bool(low <= comps["ev_ebitda_price"] <= high),
    "memo": (
        f"On the house rules and Tobias's base case Wren is worth about {low:.0f} to {high:.0f} dollars a share, "
        f"central {np.round(p50 / STEP) * STEP:.0f}; the price of {PRICE} is {verdict}, "
        f"{abs(1 - PRICE / p50):.0%} {'below' if PRICE < p50 else 'above'} the median value, so the margin of "
        "safety is thin at best. The value depends most on the WACC, the margin and terminal growth, and about four fifths of it "
        f"lies beyond FY2030, where the DCF implies {valuation['exit_multiple']:.1f} times EBITDA against peers "
        f"at {comps['ev_ebitda_median']:.1f}. The peers imply about {comps['ev_ebitda_price']:.0f}, below the whole "
        "range. Past growth includes the Mallory acquisition. Evidence that organic growth runs well below the "
        "base case, or a price below the range, would change this view; the range is not a forecast of the price."
    ),
}

print(ranking.round(2))
print({key: (round(value, 2) if isinstance(value, float) else value) for key, value in FINDINGS.items() if key != "memo"})
