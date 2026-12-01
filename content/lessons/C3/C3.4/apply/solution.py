import numpy as np
import pandas as pd

COLUMNS = ["revenue", "ebitda", "d_and_a", "ebit", "nopat", "capex", "change_nwc", "fcff"]


def forecast_fcff(base_year, base_revenue, base_nwc, drivers):
    """Driver-based forecast of free cash flow to the firm, one row per forecast year."""
    growth = np.array(drivers["growth"], dtype=float)
    revenue = base_revenue * np.cumprod(1 + growth)
    ebitda = drivers["ebitda_margin"] * revenue
    d_and_a = drivers["da_pct"] * revenue
    ebit = ebitda - d_and_a
    nopat = ebit * (1 - drivers["tax_rate"])
    capex = drivers["capex_pct"] * revenue
    nwc = drivers["nwc_pct"] * revenue
    change_nwc = np.diff(np.concatenate([[base_nwc], nwc]))
    fcff = nopat + d_and_a - capex - change_nwc
    columns = dict(zip(COLUMNS, [revenue, ebitda, d_and_a, ebit, nopat, capex, change_nwc, fcff]))
    return pd.DataFrame(columns, index=range(base_year + 1, base_year + len(growth) + 1))


def pv_of_forecast(fcff, wacc):
    """Present value of yearly cash flows, the first one year from now."""
    years = np.arange(1, len(fcff) + 1)
    return float((np.asarray(fcff, dtype=float) / (1 + wacc) ** years).sum())


# ---- tests ---------------------------------------------------------------------------------------
SIMPLE = {"growth": [0.0], "ebitda_margin": 0.2, "da_pct": 0.05, "capex_pct": 0.05, "nwc_pct": 0.10, "tax_rate": 0.25}


def test_pv_first_year_is_discounted_once():
    assert abs(pv_of_forecast(pd.Series([110.0], index=[2026]), 0.10) - 100.0) < 1e-9


def test_pv_two_years():
    assert abs(pv_of_forecast(pd.Series([110.0, 121.0], index=[2026, 2027]), 0.10) - 200.0) < 1e-9


def test_fcff_by_hand():
    # revenue 100, EBITDA 20, D&A 5, EBIT 15, NOPAT 11.25, capex 5, NWC unchanged at 10: FCFF 11.25
    table = forecast_fcff(2025, 100.0, 10.0, SIMPLE)
    assert abs(table.loc[2026, "fcff"] - 11.25) < 1e-9


def test_nwc_change_not_level():
    # revenue grows 10% to 110, so NWC rises from 10 to 11: the change is 1, not 11
    drivers = dict(SIMPLE, growth=[0.10])
    table = forecast_fcff(2025, 100.0, 10.0, drivers)
    assert abs(table.loc[2026, "change_nwc"] - 1.0) < 1e-9


def test_capex_is_subtracted():
    drivers = dict(SIMPLE, capex_pct=0.08)          # 3 more of capex must lower FCFF by exactly 3
    gap = forecast_fcff(2025, 100.0, 10.0, SIMPLE).loc[2026, "fcff"] - forecast_fcff(2025, 100.0, 10.0, drivers).loc[2026, "fcff"]
    assert abs(gap - 3.0) < 1e-9


# ---- Blackwater Logistics -----------------------------------------------------------------------------
BKL_DRIVERS = {"growth": [0.09, 0.08, 0.07, 0.06, 0.05], "ebitda_margin": 0.175, "da_pct": 0.0467,
               "capex_pct": 0.063, "nwc_pct": 0.12, "tax_rate": 0.265}
bkl = forecast_fcff(2025, 1242.97, 148.76, BKL_DRIVERS)
print(bkl.round(2))
print("PV of FY2026 to FY2030 at 14.4%:", round(pv_of_forecast(bkl["fcff"], 0.144), 2))
