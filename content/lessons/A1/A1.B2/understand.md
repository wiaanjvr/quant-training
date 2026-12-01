# Briefing: the morning position load

**From:** Dev Raman, Operations and Data
**For:** the Quant Corner
**Acceptance rules agreed with:** Tobias Harrow

## The problem

Every morning before the market opens, the custodian sends one file listing every position in every
client account. Until it has been loaded, nobody at the firm knows what the clients own today: not the
Screener, not Naledi's portfolio sheets, not the month-end returns.

I load it by hand. I open the file, repair what I notice, paste it into the holdings sheet and move on.
That has failed in three ways this year. A transfer cut off halfway and I loaded half a file. A position
arrived with a market value of `#N/A`, and my sheet turned it into a zero and carried on. And a holding
booked in the wrong currency sat in the Marchetti book for a week, valued at a quarter more than it was
worth. None of these produced an error. That is the problem.

I am on leave from Monday. The load has to run without me, and it has to be stricter than I am.

## The files, as they arrive

Three files are in your workspace.

**`positions.csv`**, from the custodian. One position per line:

```text
account,ticker,quantity,price,currency,market_value
VH-1001,ALD,"12,000",66.43,USD,"797,160.00"
VH-1001,NGB,8500,202.85,USD,1724225.00
VH-1001, slp ,14000,46.32, eur,648480.00
VH-1003,BRE,100000,6.23,GBP,#N/A
TRAILER,47
```

| Field | Meaning |
|---|---|
| `account` | the client account, for example `VH-1001` (the Okafor Family Trust) |
| `ticker` | the security, as in the firm's universe |
| `quantity` | number of shares held |
| `price` | the custodian's closing price, in the position's currency |
| `currency` | the currency of the price and the market value: USD, GBP, EUR or ZAR |
| `market_value` | the custodian's own figure for quantity times price, in that currency |

The last line is a **trailer**: the custodian's count of the positions it sent. It is how you tell a
quiet day from half a file.

**`fx_rates.json`**, from the rates vendor: US dollars per one unit of each currency at the previous close.

```json
{"as_of": "2026-11-27", "base": "USD", "rates": {"USD": 1.0, "GBP": 1.271, "EUR": 1.084, "ZAR": 0.0552}}
```

**`universe.csv`**, the company universe you already know from Screener v0. The parser you wrote for it
now lives in the firm package as `vh.universe`, so nobody has to write it twice.

The custodian's file is not clean. What I have seen, so far:

- numbers written with thousands separators, in quotes: `"12,000"`;
- stray spaces and lower case in accounts, tickers and currencies;
- empty lines;
- missing values, `n/a`, and spreadsheet errors such as `#N/A` where a number should be;
- quantities and prices of zero, and negative quantities;
- tickers the firm does not cover, and positions in a currency the security is not listed in;
- a market value that is not quantity times price;
- the same position sent twice;
- files that stop early, and once, a file whose columns had been reordered without notice.

## What is to be built

Three parts, delivered in order. Each part's brief states its functions exactly.

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Read | `read_positions`, `load_fx_rates`, `load_securities` | Get the three files into memory, or refuse a file that cannot be trusted as a whole. |
| 2. Validate | `clean_position`, `ingest` | Judge every row: a clean, typed record, or a reject with a stated reason. |
| 3. Reconcile | `add_weights`, `reconcile`, `run_ingestion` | Write the holdings file, the rejects file and a summary that accounts for every row. |

## Constraints

1. **Nothing dropped, nothing invented.** Every row of the export ends as exactly one holding or exactly
   one reject. Accepted plus rejected equals rows read, and the summary says so.
2. **A bad row costs one row. A bad file costs the load.** A fault in one position is recorded and the
   load carries on. A fault in the file itself (a header that has changed, a trailer that does not match)
   stops everything, and nothing is written.
3. **Every refusal has a reason.** The reasons are a fixed list, so that they can be counted and so that
   whoever picks up the rejects file knows what to ask the custodian.
4. **Untidy is not wrong.** Spaces, capitalisation and thousands separators are repaired. Values are
   never guessed: a missing price stays missing.
5. **Money agrees to the cent, not to the last bit.** Amounts are compared within half a cent. The
   firm's unit conventions hold: US dollars for totals, decimals for weights.
6. **Evidence is kept as it arrived.** The rejects file shows the custodian's text, not your cleaned
   version of it.
7. **Only what you have.** The standard library (`csv`, `json`, `pathlib`, `math`) and the firm package.
   No pandas yet.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, and no solution to reveal. The
hidden cases are the faults listed above and the edges of each rule. From part 2 onwards the starter
includes the reference solution to the earlier parts, so you can build on it or keep your own.

## What the load is for

This script decides what the rest of the firm is allowed to believe about client portfolios each
morning. It can tell you that a row is impossible. It cannot tell you that a row is true: a quantity
that is wrong but plausible passes every rule here. And a rejected position has not gone anywhere. The
client still owns it. Keep both points in mind; the questions at the end of part 3 will ask about them.

Dev
