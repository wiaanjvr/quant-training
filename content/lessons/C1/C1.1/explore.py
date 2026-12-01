# Pellow Instruments (PLW): four closes in GBP, exactly as the exchange printed them.
# The shares split 2 for 1 with effect from 15 June 2026 (the ex-date).
closes = {
    "2026-06-11": 30.39,
    "2026-06-12": 30.21,
    "2026-06-15": 15.16,
    "2026-06-16": 14.73,
}
split_date = "2026-06-15"
ratio = 2

days = sorted(closes)  # ISO dates sort in time order
naive_return = closes[days[-1]] / closes[days[0]] - 1
print(f"Naive return over {len(days)} days: {naive_return:.2%}")

# A snapshot of four GBP-listed companies: price (GBP) and shares in issue (millions).
index_prices = {"PLW": 30.21, "BWS": 10.59, "TRS": 8.83, "STC": 10.82}
index_shares = {"PLW": 18.4, "BWS": 189.7923, "TRS": 165.1755, "STC": 312.4492}

caps = {ticker: index_prices[ticker] * index_shares[ticker] for ticker in index_prices}
for ticker, cap in caps.items():
    print(f"{ticker}: market cap GBP {cap:,.1f} million")
