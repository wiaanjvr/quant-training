import pandas as pd

index_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
sgbe_nav = funds[funds["fund_id"] == "SGBE"].set_index("date")["nav"]
regimes = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]

moves = pd.DataFrame({
    "equity_fell": index_level.pct_change().iloc[1:] < 0,
    "bond_fell": sgbe_nav.pct_change().iloc[1:] < 0,
})


def regime_view(moves, regimes):
    """Per regime: its number of days and the conditional probabilities of each event, with the lift of both."""
    frame = moves.join(regimes.rename("regime"), how="left")
    frame["both"] = frame["equity_fell"] & frame["bond_fell"]
    grouped = frame.groupby("regime")
    view = pd.DataFrame({
        "days": grouped.size(),
        "p_equity": grouped["equity_fell"].mean(),
        "p_bond": grouped["bond_fell"].mean(),
        "p_both": grouped["both"].mean(),
    }).sort_index()
    view["lift"] = view["p_both"] / (view["p_equity"] * view["p_bond"])
    return view


def _checked(view, weights):
    unknown = set(weights) - set(view.index)
    if unknown:
        raise ValueError(f"no history for regime(s) {sorted(unknown)}")
    if any(w < 0 for w in weights.values()):
        raise ValueError("a probability cannot be negative")
    if abs(sum(weights.values()) - 1) > 1e-9:
        raise ValueError(f"scenario weights add up to {sum(weights.values())}, not 1")
    return weights


def scenario_probability(view, column, weights):
    """Law of total probability: each regime's conditional probability, weighted by the scenario."""
    weights = _checked(view, weights)
    return float(sum(view.loc[regime, column] * w for regime, w in weights.items()))


def scenario_conditional(view, weights):
    """P(bond fell | equity fell) in the scenario: P(both) / P(equity fell), each by total probability."""
    return scenario_probability(view, "p_both", weights) / scenario_probability(view, "p_equity", weights)


view = regime_view(moves, regimes)
history = (view["days"] / view["days"].sum()).to_dict()
stress = {"bear": 0.4, "high_volatility": 0.3, "calm": 0.2, "bull": 0.1}
print(view.round(4))
for name, weights in [("history", history), ("stress", stress)]:
    print(f"{name:>8}: P(both fell) = {scenario_probability(view, 'p_both', weights):.4f}, "
          f"P(bond fell | equity fell) = {scenario_conditional(view, weights):.4f}")
