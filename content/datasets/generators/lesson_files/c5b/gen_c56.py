"""C5.6 (Robust optimisation): the firm's point-in-time equilibrium returns for the 24 USD-listed shares at every quarter
end (c5_definitions.md section 8), written as equilibrium_quarterly.csv (date, ticker, expected_return) to the lesson's
folders. Run with the sandbox interpreter."""
import pandas as pd

from c5b_common import LESSONS, equilibrium_at, quarter_ends, usd_market, usd_returns, usd_tickers

TARGETS = ["C5.6/files", "C5.6/implement/files", "C5.6/master/files"]


def table():
    usd, shares = usd_market()
    T = usd_tickers()
    rows = []
    for q in quarter_ends(usd_returns().index):
        e = equilibrium_at(q, usd, shares)[T]
        rows += [(q.date().isoformat(), t, round(float(e[t]), 8)) for t in T]
    return pd.DataFrame(rows, columns=["date", "ticker", "expected_return"])


if __name__ == "__main__":
    t = table()
    print(t.groupby("date").expected_return.describe())
    for folder in TARGETS:
        (LESSONS / folder).mkdir(parents=True, exist_ok=True)
        t.to_csv(LESSONS / folder / "equilibrium_quarterly.csv", index=False)
