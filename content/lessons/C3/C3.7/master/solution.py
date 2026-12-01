import numpy as np
import pandas as pd

MULTIPLES = ["ev_ebitda", "pe", "pb"]
MIN_PEERS = 3


def multiples(data):
    """Market capitalisation, net debt and the three multiples for every company, indexed by ticker.
    A multiple is NaN where its denominator is not positive, and EV/EBITDA is NaN for Financials."""
    frame = data.set_index("ticker")
    out = pd.DataFrame(index=frame.index)
    out["market_cap_m"] = frame["price"] * frame["shares_m"]
    out["net_debt_m"] = frame["total_debt_m"] - frame["cash_m"]
    ev = out["market_cap_m"] + out["net_debt_m"]
    ebitda_ok = (frame["ebitda_m"] > 0) & (frame["sector"] != "Financials")
    out["ev_ebitda"] = (ev / frame["ebitda_m"]).where(ebitda_ok)
    out["pe"] = (out["market_cap_m"] / frame["net_income_m"]).where(frame["net_income_m"] > 0)
    out["pb"] = (out["market_cap_m"] / frame["total_equity_m"]).where(frame["total_equity_m"] > 0)
    return out, frame


def comps_sheet(data, target, peers):
    """The firm's comps sheet for `target` against `peers`: one row per multiple."""
    table, frame = multiples(data)
    missing = [ticker for ticker in [target, *peers] if ticker not in table.index]
    if missing:
        raise ValueError(f"not in the comps input: {', '.join(missing)}")
    peers = [ticker for ticker in peers if ticker != target]
    me = frame.loc[target]

    rows = {}
    for multiple in MULTIPLES:
        values = table.loc[peers, multiple].dropna()
        median = float(values.median()) if len(values) >= MIN_PEERS else np.nan
        own = float(table.loc[target, multiple])
        if multiple == "ev_ebitda":
            price = (median * me["ebitda_m"] - table.loc[target, "net_debt_m"]) / me["shares_m"]
        elif multiple == "pe":
            price = median * me["net_income_m"] / me["shares_m"]
        else:
            price = median * me["total_equity_m"] / me["shares_m"]
        rows[multiple] = {
            "peers_used": int(len(values)),
            "peer_median": median,
            "target_multiple": own,
            "premium": own / median - 1,  # NaN if either is NaN
            "implied_price": float(price) if not np.isnan(own) else np.nan,
        }
    return pd.DataFrame.from_dict(rows, orient="index")[["peers_used", "peer_median", "target_multiple", "premium", "implied_price"]]


data = pd.read_csv("comps_input.csv")
sheet = comps_sheet(data, "JNF", ["NGB", "OKG", "RVD", "SLH", "YRP"])
print(sheet.round(3))
