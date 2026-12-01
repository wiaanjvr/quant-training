import pandas as pd

COLUMNS = ["client_id", "sector", "value_base", "weight", "target", "active"]


def rates_as_at(fx_rates, as_at):
    """Series of US dollars per unit on as_at, indexed by currency, USD included."""
    day = fx_rates.loc[fx_rates["date"] == as_at]
    if len(day) == 0:
        raise ValueError(f"no exchange rates for {as_at}")
    rates = day.set_index("currency")["usd_per_unit"].copy()
    rates["USD"] = 1.0
    return rates


def family_exposures(holdings, securities, accounts, clients, rates):
    """One row per family and sector held: value in the family's base currency and weight within the family."""
    book = (
        holdings.merge(securities[["ticker", "sector", "currency"]], on="ticker", how="left", validate="many_to_one")
        .merge(accounts[["account_id", "client_id"]], on="account_id", how="left", validate="many_to_one")
        .merge(clients[["client_id", "base_currency"]], on="client_id", how="left", validate="many_to_one")
    )
    book["value_base"] = book["market_value"] * book["currency"].map(rates) / book["base_currency"].map(rates)
    held = book.groupby(["client_id", "sector"], as_index=False)["value_base"].sum()
    held["weight"] = held["value_base"] / held.groupby("client_id")["value_base"].transform("sum")
    return held


def model_rows(clients, models):
    """One row per family per sector of its model (a join meant to multiply rows)."""
    grid = clients[["client_id", "risk_profile"]].merge(models, on="risk_profile", how="left", indicator=True)
    missing = sorted(set(grid.loc[grid["_merge"] == "left_only", "risk_profile"]))
    if missing:
        raise ValueError(f"no model portfolio for risk profile(s): {', '.join(missing)}")
    targets = grid[["client_id", "sector"]].copy()
    targets["target"] = grid["target_weight"]
    return targets


def model_report(holdings, securities, accounts, clients, fx_rates, models, as_at):
    """Every family's sector weights against its model's targets, biggest departures first."""
    rates = rates_as_at(fx_rates, as_at)
    held = family_exposures(holdings, securities, accounts, clients, rates)
    targets = model_rows(clients, models)
    report = targets.merge(held, on=["client_id", "sector"], how="outer", validate="one_to_one")
    report = report.fillna({"value_base": 0.0, "weight": 0.0, "target": 0.0})
    report["active"] = report["weight"] - report["target"]
    report = report[COLUMNS]
    return report.sort_values(
        ["client_id", "active"],
        ascending=[True, False],
        key=lambda column: column.abs() if column.name == "active" else column,
        ignore_index=True,
    )


# Scratch area.
holdings = pd.read_csv("holdings.csv")
securities = pd.read_csv("securities.csv")
accounts = pd.read_csv("accounts.csv")
clients = pd.read_csv("clients.csv")
fx_rates = pd.read_csv("fx_rates.csv")
models = pd.read_csv("model_portfolios.csv")

report = model_report(holdings, securities, accounts, clients, fx_rates, models, "2026-10-30")
print(len(report), "rows")
print(report.loc[report["client_id"] == "C007"])
