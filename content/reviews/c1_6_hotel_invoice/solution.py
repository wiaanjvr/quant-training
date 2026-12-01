# US dollars per one unit, as the firm's file stores them.
usd_per_unit = {"GBP": 1.233958, "EUR": 1.122777, "ZAR": 0.059643}


def pay_from(amount, currency, account_currency, usd_per_unit):
    """Units of account_currency needed to pay amount of currency."""
    rate = lambda code: 1.0 if code == "USD" else usd_per_unit[code]
    return amount * rate(currency) / rate(account_currency)


print(pay_from(18_400, "GBP", "EUR", usd_per_unit))
