def least_tax_sale(lots, price, amount, rate):
    """Tax on selling `amount` of value at `price`, drawing first on the lots that cost least in tax."""
    shares = amount / price
    tax = 0.0
    for cost, quantity in sorted(lots, key=lambda lot: lot[0], reverse=True):
        sold = min(quantity, shares)
        tax += rate * max(0.0, price - cost) * sold
        shares -= sold
        if shares <= 0:
            break
    return tax


print(least_tax_sale([(3.10, 60000), (5.20, 40000), (4.10, 50000), (4.95, 30000)], 4.80, 600000, 0.20))
