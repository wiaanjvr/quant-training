# Part 2, the proposal: propose_trades(book, mandate, securities, costs, prices).
# Part 1's reference solution follows.
import pandas as pd


def build_book(transactions, account, prices):
    """An account's open lots (sales matched first in, first out), cash, prices of the shares held and value."""
    rows = transactions[transactions["account_id"] == account]
    open_lots = {}
    for row in rows[rows["type"].isin(["BUY", "SELL"])].itertuples():
        book = open_lots.setdefault(row.ticker, [])
        if row.type == "BUY":
            book.append([row.date, float(row.quantity), float(row.price)])
            continue
        to_sell = float(row.quantity)
        while to_sell > 1e-9:
            if book[0][1] <= to_sell + 1e-9:
                to_sell -= book[0][1]
                book.pop(0)
            else:
                book[0][1] -= to_sell
                to_sell = 0.0
    lots = pd.DataFrame([(t, d, q, c) for t, book in open_lots.items() for d, q, c in book if q > 1e-9],
                        columns=["ticker", "acquired", "quantity", "cost"])
    lots = lots.sort_values(["ticker", "acquired"]).reset_index(drop=True)
    held = prices.reindex(sorted(set(lots["ticker"])))
    cash = float(rows["amount"].sum())
    value = float((lots["quantity"] * held[lots["ticker"]].to_numpy()).sum() + cash)
    return {"account": account, "currency": rows["currency"].iloc[0], "lots": lots, "cash": cash, "prices": held, "value": value}


def book_weights(book):
    """Each held share's value, and the cash, as shares of the book's value."""
    lots = book["lots"]
    values = (lots["quantity"] * book["prices"][lots["ticker"]].to_numpy()).groupby(lots["ticker"]).sum()
    return pd.concat([values, pd.Series({"CASH": book["cash"]})]) / book["value"]
