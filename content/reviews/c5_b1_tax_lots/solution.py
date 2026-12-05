import pandas as pd


def sale_lots(lots, price, value_to_sell, tax_rate):
    """Choose the least-tax lots for a fixed sale value."""
    quantity_left = float(value_to_sell) / float(price)
    if quantity_left > lots["quantity"].sum() + 1e-12:
        raise ValueError("infeasible: the lots do not hold enough shares")
    rows = []
    for row in lots.sort_values("cost", ascending=False).itertuples():
        quantity = min(quantity_left, float(row.quantity))
        if quantity > 0:
            rows.append((row.ticker, row.acquired, quantity))
            quantity_left -= quantity
        if quantity_left <= 1e-12:
            break
    sales = pd.DataFrame(rows, columns=["ticker", "acquired", "quantity"])
    tax = 0.0
    keyed = sales.merge(lots[["ticker", "acquired", "cost"]], on=["ticker", "acquired"])
    tax = float(tax_rate * (keyed["quantity"] * (price - keyed["cost"]).clip(lower=0)).sum())
    return {"sales": sales, "proceeds": float(value_to_sell), "tax": tax}
