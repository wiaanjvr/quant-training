def check_order(order, holdings, cash):
    """Return a clean copy of one order line. Raises ValueError, naming the rule and the value, if it breaks one.

    holdings maps ticker to shares held; cash and prices are in the account's currency.
    """
    ticker = order["ticker"].strip().upper()
    side = order["side"].strip().upper()
    if side not in {"BUY", "SELL"}:
        raise ValueError(f"side must be BUY or SELL, got '{side}'")

    quantity_text = order["quantity"]
    try:
        quantity = int(quantity_text)
    except ValueError as error:
        raise ValueError(f"quantity is not a whole number: '{quantity_text}'") from error
    if quantity < 1:
        raise ValueError(f"quantity must be at least 1, got {quantity}")

    price_text = order["price"]
    try:
        price = float(price_text)
    except ValueError as error:
        raise ValueError(f"price is not a number: '{price_text}'") from error
    if price <= 0:
        raise ValueError(f"price must be positive, got {price}")

    if side == "SELL":
        held = holdings.get(ticker, 0)
        if quantity > held:
            raise ValueError(f"cannot sell {quantity} {ticker}: only {held} held")
    else:
        cost = quantity * price
        if cost > cash:
            raise ValueError(f"cannot buy {quantity} {ticker}: cost {cost:,.2f} exceeds cash {cash:,.2f}")

    return {"ticker": ticker, "side": side, "quantity": quantity, "price": price}


def run_orders(orders, holdings, cash):
    """Check a sheet of orders in sequence against a copy of the account.

    Returns a dict: accepted (clean orders), rejected ((line, reason) from 1), holdings and cash afterwards.
    Raises ValueError if the opening cash is negative.
    """
    if cash < 0:
        raise ValueError(f"opening cash cannot be negative, got {cash}")

    book = dict(holdings)
    accepted = []
    rejected = []
    for line, order in enumerate(orders, start=1):
        try:
            clean = check_order(order, book, cash)
        except ValueError as error:
            rejected.append((line, str(error)))
        else:
            # Only an order that passed every rule touches the account.
            accepted.append(clean)
            ticker = clean["ticker"]
            value = clean["quantity"] * clean["price"]
            if clean["side"] == "SELL":
                book[ticker] = book[ticker] - clean["quantity"]
                cash = cash + value
            else:
                book[ticker] = book.get(ticker, 0) + clean["quantity"]
                cash = cash - value

    return {"accepted": accepted, "rejected": rejected, "holdings": book, "cash": cash}
