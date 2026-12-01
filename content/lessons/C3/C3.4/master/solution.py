import numpy as np
import pandas as pd

ASSUMPTIONS = {
    "growth": [0.09, 0.08, 0.07, 0.06, 0.05],   # revenue growth, FY2026 to FY2030
    "ebitda_margin": 0.175,
    "da_pct": 0.0467,
    "capex_pct": 0.063,
    "nwc_pct": 0.12,
    "tax_rate": 0.265,
    "wacc": 0.144,                               # BKL's WACC, C3.3
    "terminal_growth": 0.05,                     # rand inflation of about 4% plus real growth of about 1%
}
COLUMNS = ["revenue", "ebitda", "d_and_a", "ebit", "nopat", "capex", "change_nwc", "fcff"]


def _row(table, ticker, year):
    rows = table[(table["ticker"] == ticker) & (table["fiscal_year"] == year)]
    if rows.empty:
        raise ValueError(f"no statement row for {ticker} in {year}")
    return rows.iloc[0]


def _forecast(base_year, base_revenue, base_nwc, a):
    growth = np.array(a["growth"], dtype=float)
    revenue = base_revenue * np.cumprod(1 + growth)
    ebitda = a["ebitda_margin"] * revenue
    d_and_a = a["da_pct"] * revenue
    ebit = ebitda - d_and_a
    nopat = ebit * (1 - a["tax_rate"])
    capex = a["capex_pct"] * revenue
    change_nwc = np.diff(np.concatenate([[base_nwc], a["nwc_pct"] * revenue]))
    fcff = nopat + d_and_a - capex - change_nwc
    data = dict(zip(COLUMNS, [revenue, ebitda, d_and_a, ebit, nopat, capex, change_nwc, fcff]))
    return pd.DataFrame(data, index=range(base_year + 1, base_year + len(growth) + 1))


def dcf_valuation(income, balance_sheet, ticker, base_year, assumptions):
    """Enterprise value from FCFF: explicit forecast plus a growing-perpetuity terminal value."""
    wacc, g = assumptions["wacc"], assumptions["terminal_growth"]
    if wacc <= g:
        raise ValueError(f"the WACC {wacc} must be above terminal growth {g}")
    inc = _row(income, ticker, base_year)
    bs = _row(balance_sheet, ticker, base_year)
    base_nwc = bs["receivables_m"] + bs["inventory_m"] - bs["payables_m"]

    forecast = _forecast(base_year, inc["revenue_m"], base_nwc, assumptions)
    factors = (1 + wacc) ** np.arange(1, len(forecast) + 1)
    fcff = forecast["fcff"].to_numpy()
    pv_explicit = float((fcff / factors).sum())
    terminal_value = float(fcff[-1] * (1 + g) / (wacc - g))
    pv_terminal = terminal_value / factors[-1]
    return {"forecast": forecast, "pv_explicit": pv_explicit, "terminal_value": terminal_value,
            "pv_terminal": float(pv_terminal), "enterprise_value": pv_explicit + float(pv_terminal)}


income = pd.read_csv("income_statement.csv")
balance_sheet = pd.read_csv("balance_sheet.csv")
bkl = dcf_valuation(income, balance_sheet, "BKL", 2025, ASSUMPTIONS)
print(bkl["forecast"].round(2))
for key in ["pv_explicit", "terminal_value", "pv_terminal", "enterprise_value"]:
    print(f"{key:<18} {bkl[key]:10.2f}")
print("Terminal share:", round(bkl["pv_terminal"] / bkl["enterprise_value"], 3))
