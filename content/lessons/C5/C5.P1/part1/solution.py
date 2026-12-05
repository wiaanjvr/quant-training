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


def history(*rows):
    return pd.DataFrame(rows, columns=["account_id", "date", "type", "ticker", "quantity", "price", "amount", "currency"])


def test_first_in_first_out():
    tx = history(("A1", "2024-01-02", "DEPOSIT", None, None, None, 5000.0, "USD"),
                 ("A1", "2024-01-03", "BUY", "XYZ", 100, 10.0, -1000.0, "USD"),
                 ("A1", "2024-02-01", "BUY", "XYZ", 100, 20.0, -2000.0, "USD"),
                 ("A1", "2024-03-01", "SELL", "XYZ", 150, 25.0, 3750.0, "USD"))
    lots = build_book(tx, "A1", pd.Series({"XYZ": 30.0}))["lots"]
    assert len(lots) == 1 and lots["quantity"].iloc[0] == 50 and lots["cost"].iloc[0] == 20.0


def test_cash_counts_income_and_fees():
    tx = history(("A1", "2024-01-02", "DEPOSIT", None, None, None, 1000.0, "USD"),
                 ("A1", "2024-01-03", "BUY", "XYZ", 10, 50.0, -500.0, "USD"),
                 ("A1", "2024-06-03", "DIVIDEND", "XYZ", 10, 1.5, 15.0, "USD"),
                 ("A1", "2024-06-28", "FEE", None, None, None, -2.5, "USD"))
    book = build_book(tx, "A1", pd.Series({"XYZ": 60.0}))
    assert abs(book["cash"] - 512.5) < 1e-9
    assert abs(book["value"] - 1112.5) < 1e-9


transactions = pd.read_csv("transactions.csv")
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close").iloc[-1]
goldfarb = build_book(transactions, "ACC0013", closes)
print(f"value {goldfarb['value']:,.2f} {goldfarb['currency']}, cash {goldfarb['cash']:,.2f}, {len(goldfarb['lots'])} lots")
print(book_weights(goldfarb).round(4).to_dict())
