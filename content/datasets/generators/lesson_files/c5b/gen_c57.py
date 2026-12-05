"""C5.7 (Transaction costs and turnover): the committee's target for the US equity sleeve (target.csv: ticker, weight;
C5.6's shrunk recommendation for 2026-09-30) and the tax-lot reports of two USD family accounts, rebuilt from
transactions.csv with past sales matched first in, first out (c5_definitions.md section 9): the Goldfarb Family Office's
discretionary account ACC0013 (lots_goldfarb.csv) and the Chen-Whitfield Family's ACC0020 (lots_chen_whitfield.csv).
Columns ticker, acquired, quantity, cost (USD per share). Run with the sandbox interpreter."""
import pandas as pd

from c5b_common import D, LESSONS, c57_target, fifo_lots

FILES = {
    "target.csv": ["C5.7/files", "C5.7/implement/files", "C5.7/apply/files", "C5.7/master/files"],
    "lots_goldfarb.csv": ["C5.7/files", "C5.7/implement/files", "C5.7/apply/files"],
    "lots_chen_whitfield.csv": ["C5.7/master/files"],
}

if __name__ == "__main__":
    target = c57_target()
    target = target[target > 0].round(8)
    target = (target / target.sum()).rename("weight")
    target.index.name = "ticker"
    tx = pd.read_csv(D / "market/transactions.csv")
    tables = {"target.csv": target.reset_index(),
              "lots_goldfarb.csv": fifo_lots(tx, "ACC0013"),
              "lots_chen_whitfield.csv": fifo_lots(tx, "ACC0020")}
    for name, folders in FILES.items():
        for folder in folders:
            (LESSONS / folder).mkdir(parents=True, exist_ok=True)
            tables[name].to_csv(LESSONS / folder / name, index=False)
        print(name, len(tables[name]), "rows")
    print(target.round(4).to_dict(), target.sum())
