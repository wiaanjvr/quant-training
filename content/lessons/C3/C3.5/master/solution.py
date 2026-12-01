import numpy as np
import pandas as pd

METHODS = ["perpetuity_growth", "exit_multiple", "value_neutral"]
COLUMNS = ["terminal_value", "pv_terminal", "enterprise_value", "terminal_share", "implied_growth", "implied_multiple"]


def terminal_comparison(forecast, wacc, terminal_growth, exit_multiple):
    """Three terminal values for one forecast, each with what it implies."""
    g = terminal_growth
    if wacc <= g:
        raise ValueError(f"the WACC {wacc} must be above terminal growth {g}")
    fcff = forecast["fcff"].to_numpy(dtype=float)
    factors = (1 + wacc) ** np.arange(1, len(fcff) + 1)
    pv_explicit = float((fcff / factors).sum())
    final_fcff = fcff[-1]
    final_ebitda = float(forecast["ebitda"].iloc[-1])
    final_nopat = float(forecast["nopat"].iloc[-1])

    terminal_values = {
        "perpetuity_growth": final_fcff * (1 + g) / (wacc - g),
        "exit_multiple": exit_multiple * final_ebitda,
        "value_neutral": final_nopat * (1 + g) / wacc,          # new capital earns exactly the WACC
    }
    rows = {}
    for method in METHODS:
        tv = float(terminal_values[method])
        pv_tv = tv / factors[-1]
        ev = pv_explicit + pv_tv
        rows[method] = {
            "terminal_value": tv,
            "pv_terminal": pv_tv,
            "enterprise_value": ev,
            "terminal_share": pv_tv / ev,
            "implied_growth": (wacc * tv - final_fcff) / (tv + final_fcff),
            "implied_multiple": tv / final_ebitda,
        }
    return pd.DataFrame.from_dict(rows, orient="index")[COLUMNS]


forecast = pd.read_csv("bkl_forecast.csv", index_col="fiscal_year")
table = terminal_comparison(forecast, 0.144, 0.05, 10.4)
print(table.round(4))

FINDINGS = {
    "terminal_share_exit": float(table.loc["exit_multiple", "terminal_share"]),
    "implied_growth_exit": float(table.loc["exit_multiple", "implied_growth"]),
    "least_defensible": "exit_multiple",
    "reason": "At a 14.4% WACC, today's 10.4 times EBITDA implies BKL's free cash flow grows about 10% a year for "
              "ever, nearly twice the rand economy's nominal growth, so the draft has imported today's market pricing "
              "into the terminal value it was meant to test.",
}
