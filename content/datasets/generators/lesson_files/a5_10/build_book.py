"""The firm's book of record on 30 October, as the portfolio system exported it: ACC0034's trades of
the 30th (T006161-T006166) were never booked, so that account still shows the 29th."""
import csv, sys
sys.path.insert(0, "../a5_9")
import pandas as pd
M = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market/"
hold = pd.read_csv(M + "holdings.csv")
tx = pd.read_csv(M + "transactions.csv")
t = tx[(tx.account_id == "ACC0034") & (tx.date <= "2026-10-29") & tx.type.isin(["BUY", "SELL"])].copy()
t["signed"] = t.quantity.where(t.type == "BUY", -t.quantity)
acc34 = t.groupby("ticker").signed.sum()
acc34 = acc34[acc34 != 0].astype(int).rename("quantity").reset_index()
acc34.insert(0, "account_id", "ACC0034")
book = pd.concat([hold[hold.account_id != "ACC0034"][["account_id", "ticker", "quantity"]], acc34]).sort_values(["account_id", "ticker"])
out = "/Users/wiaanjvr/Documents/quant-training/content/lessons/A5/A5.10/apply/files/book_2026-10-30.csv"
import os; os.makedirs(os.path.dirname(out), exist_ok=True)
book.to_csv(out, index=False, lineterminator="\n")
m = book.merge(hold[["account_id","ticker","quantity"]], on=["account_id","ticker"], how="outer", suffixes=("_book","_cust")).fillna(0)
m["diff"] = m.quantity_cust - m.quantity_book
print(m[m["diff"] != 0])
print(len(book), book.quantity.sum(), hold.quantity.sum())
