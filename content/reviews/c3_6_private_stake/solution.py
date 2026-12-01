def family_proceeds(enterprise_value, borrowings, cash, lease_liabilities, stake):
    """What a holder of `stake` of the shares receives from a cash-free, debt-free price.

    The price is an enterprise value: lenders and lessors are paid first, the cash goes to the sellers, and
    the shareholders cannot receive less than nothing.
    """
    equity = enterprise_value - borrowings - lease_liabilities + cash
    return max(equity, 0.0) * stake


print(f"EUR {family_proceeds(62.0, 14.5, 3.2, 4.1, 0.18):.2f}m for the Farringtons' 18%")
