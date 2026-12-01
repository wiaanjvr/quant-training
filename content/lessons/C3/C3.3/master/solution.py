def _wacc(equity, debt, cost_of_equity, pre_tax_cost_of_debt, tax_rate):
    total = equity + debt
    return equity / total * cost_of_equity + debt / total * pre_tax_cost_of_debt * (1 - tax_rate)


def consistent_valuation(fcff_next, growth, debt, cost_of_equity, pre_tax_cost_of_debt, tax_rate):
    """Enterprise value whose own market weights give the WACC that gives it.

    V * wacc = (V - D) r_E + D r_D (1 - t)  and  V * (wacc - g) = F
    =>  V = (F + D (r_E - r_D (1 - t))) / (r_E - g)
    """
    if cost_of_equity <= growth:
        raise ValueError("the cost of equity must be above the growth rate")
    value = (fcff_next + debt * (cost_of_equity - pre_tax_cost_of_debt * (1 - tax_rate))) / (cost_of_equity - growth)
    if value <= debt:
        raise ValueError("no consistent value leaves the equity positive")
    rate = _wacc(value - debt, debt, cost_of_equity, pre_tax_cost_of_debt, tax_rate)
    return {"wacc": rate, "enterprise_value": value, "equity_value": value - debt}


def book_weight_valuation(fcff_next, growth, debt, book_equity, cost_of_equity, pre_tax_cost_of_debt, tax_rate):
    """The shortcut: WACC weighted with book equity, then the same growing perpetuity."""
    rate = _wacc(book_equity, debt, cost_of_equity, pre_tax_cost_of_debt, tax_rate)
    if rate <= growth:
        raise ValueError("the WACC must be above the growth rate")
    value = fcff_next / (rate - growth)
    return {"wacc": rate, "enterprise_value": value, "equity_value": value - debt}


tamboti = consistent_valuation(64.0, 0.05, 300.0, 0.15397, 0.11130, 0.27)
shortcut = book_weight_valuation(64.0, 0.05, 300.0, 250.0, 0.15397, 0.11130, 0.27)
for label, result in [("consistent", tamboti), ("book weights", shortcut)]:
    print(f"{label:<13} WACC {result['wacc']:.5f}  EV {result['enterprise_value']:.2f}  equity {result['equity_value']:.2f}")
print("Overstatement:", round(shortcut["enterprise_value"] / tamboti["enterprise_value"] - 1, 4))
