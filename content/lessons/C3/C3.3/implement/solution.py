def capital_weights(equity_value, debt_value):
    """(equity_weight, debt_weight): each source's share of the total."""
    if equity_value <= 0 or debt_value < 0:
        raise ValueError("equity must be positive and debt not negative")
    total = equity_value + debt_value
    return equity_value / total, debt_value / total


def wacc(equity_value, debt_value, cost_of_equity, pre_tax_cost_of_debt, tax_rate):
    """Weighted average cost of capital, with the tax shield on debt."""
    w_e, w_d = capital_weights(equity_value, debt_value)
    return w_e * cost_of_equity + w_d * pre_tax_cost_of_debt * (1 - tax_rate)


def house_spread(operating_profit, interest_expense):
    """Credit spread from interest cover, by the house rule."""
    if interest_expense == 0:
        return 0.0135
    cover = operating_profit / interest_expense
    if cover >= 6.5:
        return 0.0135      # A
    if cover >= 4.0:
        return 0.0165      # BBB
    if cover >= 2.0:
        return 0.0340      # BB
    return 0.0480          # B, including an operating loss


# Scratch area: Blackwater Logistics on 30 October 2026, ZAR millions.
equity = 82.56 * 23.4896
debt = 64.45 + 376.22
print("Weights:", [round(w, 4) for w in capital_weights(equity, debt)])
print("BKL WACC:", round(wacc(equity, debt, 0.15897, 0.10814, 0.26494), 5))
print("BKL spread:", house_spread(161.31, 22.30))
