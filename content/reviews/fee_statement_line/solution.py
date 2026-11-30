def fee_line(client, assets, annual_fee_rate):
    """One line of the annual fee statement, formatted for the client."""
    amount_due = assets * annual_fee_rate
    return f"{client} | assets {assets:,.2f} | fee {annual_fee_rate:.2%} | due {amount_due:,.2f}"
