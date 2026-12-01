# Briefing: the financial data ingestion pipeline

**From:** Dev Raman, Operations and Data
**For:** the Quant Corner
**Specifications by:** Dev (part 1) and Tobias Harrow (parts 2 and 3)

## The problem

The ingestion script you wrote in your first weeks read one custodian file and wrote three. It now feeds
the research database, which feeds everything else: Naledi's exposure report, Tobias's backtests, the
figures on Camille's client statements. In the meantime the morning has grown to three feeds, and the
script has not grown with it. This week showed what that costs.

- **Monday.** The server restarted while the load was running. Dev ran it again and had to work out by
  hand which rows had gone in twice.
- **Tuesday.** The price vendor sent Monday's close for Pennant Financial (PNF) again as Tuesday's. On
  Thursday it sent the correction, and the script wrote over the old figure. Nobody can now say what the
  firm believed on Tuesday evening, which is exactly what a backtest of Tuesday needs to know.
- **Wednesday.** Lindisfarne Retail became Lindisfarne Group: ticker LDR became LFG. Everything keyed by
  ticker lost the company's history.
- **Thursday.** The custodian sent one position twice, with two different quantities. The script kept
  whichever came last.

None of these raised an error. That is the problem.

## The deliveries

Every business day, three senders deliver into one folder in the inbox, named by the business date:

| File | From | Holds |
|---|---|---|
| `securities.csv` | the data vendor | `security_id, ticker, name, currency`: the whole universe, every day |
| `prices.csv` | the data vendor | `price_date, ticker, close`: every close for the day, plus a row for any earlier close it corrects |
| `positions.csv` | the custodian | `account_id, ticker, quantity`: every position at the close, as the custodian writes it |
| `manifest.json` | the senders | the business date, the delivery number, each file's row count, and the custodian's control totals |

The **security id** (`SEC0026`) is the vendor's permanent identifier: a company keeps it when its ticker
changes. Tickers and quantities arrive as the custodian types them: ` Hrl`, `"12,000"`. Closes are in the
security's listing currency (USD, GBP, EUR or ZAR).

The manifest is written last, so a folder without one is still arriving. A sender that has to correct a day
resends it with the next delivery number; the custodian's resend of the 29th is delivery 2.

```json
{"business_date": "2026-10-28", "delivery": 1,
 "files": {"securities.csv": 60, "prices.csv": 60, "positions.csv": 607},
 "controls": {"positions.quantity": 18999859, "market_value.USD": 276933710.3, "...": "..."}}
```

The controls are the custodian's own figures: the total number of shares it holds for the firm, and its
valuation of those shares in each currency, at its own closing prices.

Your workspace holds the week of 26 to 30 October 2026 as it arrived (`inbox/`), the custodian's resend of
the 29th (`redelivery/`), and `research_schema.sql`, the tables of the research database. The schema grows
with each part; its tables and columns are part of every specification.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Land | `land` | Each delivery read, tidied and typed into staging exactly once, whatever happened last time. |
| 2. Publish | `publish` | Each staged day checked; if it passes, published into a point-in-time security master, price history and positions. |
| 3. Reconcile | lineage, `reconcile`, `lineage_gaps`, `run_pipeline`, tests | Every published day compared with the custodian's controls, every row traced to its line, and one report per run. |

Each part builds on the last. From part 2 onwards the starter contains the reference solution to the
earlier parts, so you can build on it or keep your own.

## Constraints

1. **Running twice is running once.** A second run over the same inbox adds nothing and changes nothing.
2. **A failure leaves no half.** If anything stops a batch, whether a bad file or the database failing
   half-way, nothing of that batch remains, the failure is logged, and the next run picks it up.
3. **Nothing is overwritten.** A ticker change or a corrected close adds a version and dates the one it
   replaces. What the firm knew on any day can always be recovered.
4. **Nothing doubtful is published.** A batch that fails a quality check publishes nothing at all, and
   no later day is published over it.
5. **Every published row has an address.** It can be traced to a batch and a line of a delivered file.
6. **The deliveries are evidence.** They are read, never changed or moved.
7. **The tools you have.** Python's `sqlite3`, pandas, `json` and `pathlib`. The dialect is SQLite: dates
   are ISO text, booleans are 0 and 1, and a `STRICT` table refuses a value of the wrong type.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases and no solution to reveal. The
checks build their own inboxes from the week's files, run your code on them more than once, and make the
database fail part of the way through a batch (a trigger that raises, as a full disk or a power cut
would). Then they open the database and look.

## What a pipeline can and cannot prove

A pipeline can prove that a file arrived whole, that every row was read once, that nothing it published
broke a stated rule, and that what it published agrees with the sender's own totals. It cannot prove that
a figure is true. A stale close passes every rule. A figure that the vendor and the custodian both have
wrong reconciles perfectly. The questions at the end of part 3 will ask you exactly how much your
pipeline's "ok" is worth.

Dev
