# Briefing: the firm's first research database

**From:** Tobias Harrow, Head of Research
**For:** the Data Engineering desk
**Requested by:** the investment committee, with Eleanor Vale's agreement

## The problem

Every quarter the investment committee asks the same twelve questions: what each family holds by sector and
currency, which companies are cheap for their sector, how the shares have moved month by month, which
families are over their single-name limit, and what the screener says. Every quarter someone answers them
from exports and spreadsheets that disagree, and the answers are about *today*: today's tickers, today's
figures, today's knowledge.

That is not good enough for a committee that has to account for its decisions. When it approved Kimber
Paper on 24 April 2025 it read a 2024 net income of 341.95 million; Kimber restated it to 303.31 million
in November. A pack rebuilt today from the overwritten table says the committee saw a number nobody had in
April. And Arden Motors has traded under three tickers since the firm began keeping prices, so every report
that joins by ticker loses part of its history.

I want one research database that answers each question **as of the day it would have been asked**: with
the ticker in use that day, the last price known that day, and the figures the firm had received by that
day, as they stood then.

## The sources

Your workspace holds `firm.db`, with these additions for the research database:

| Table | What it holds | As it arrives |
|---|---|---|
| `securities` | the legacy list of securities | one row per ticker the vendor ever sent: Arden appears as AHL, ARD and ARDM, three rows for one company |
| `ticker_changes` | `old_ticker`, `new_ticker`, `effective` (first day under the new ticker) | as the exchange announced them: AHL became ARD on 4 March 2024, ARD became ARDM on 2 June 2025 |
| `prices` | `date`, `ticker`, `close`, `volume` for every business day from 1 November 2023 to 30 October 2026 | under the ticker in use on each date |
| `transactions` | every trade, dividend, fee, deposit and withdrawal | under the ticker in use on each date |
| `filings` | every annual report and restatement the firm received: `ticker`, `fiscal_year`, `received_on`, `document`, nine figures | the ticker printed on the document, the one in use the day it arrived; three reports were later restated |
| `fundamentals` | one row per company and fiscal year | the legacy table the old loader overwrote: it holds only the latest figures, under today's tickers, with no dates. It is the source of the look-ahead problem, not of the answers |
| `holdings` | positions at the close of 30 October 2026 | the firm's book, reconciled nightly with the custodian |
| `clients`, `accounts`, `fx_rates` | families, their accounts, US dollars per unit of EUR, GBP and ZAR on each business day | clean; a dollar is worth one dollar and has no rate |
| `parameters` | one row, `as_of`: the day the question is asked about | every query reads its date from here, so that the same question can be asked about another day by changing one row |

Fiscal years end on 31 December, and each company publishes its annual report between January and May of
the following year. Figures are in millions of the company's own currency, as are prices; a dividend per
share is in units of it.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Schema and load | four tables, their rules, the load, the indexes and an as-at lookup | A security master that survives a ticker change, every price, every version of every figure with the day it became known, and the rules enforced by the database itself. |
| 2. The committee's questions | five views | Exposure, sector ranks on valuation, monthly returns, limit breaches and the positions control, each correct as of the day in `parameters`. |
| 3. Screener v2 | one query | Screener v1's sector-relative ranking, as a query on the research database: the same answer on the day v1 was run, and the right answer for any earlier day. |

## Constraints

1. **No look-ahead.** Nothing that arrived after the day being asked about may influence the answer: not a
   price, not a report, not a restatement. A figure is the firm's from the day it arrived until the day
   the next version of it arrived.
2. **Companies, not tickers.** Everything is keyed by the firm's own number for a company. A ticker is
   translated into a company only together with a date.
3. **The database enforces its own rules.** Constraints, keys and indexes, not a promise in a comment.
4. **Indexes earn their place.** The lookups the questions depend on must be index searches, and every
   index you add must be one a lookup needs: each one is paid for on every write.
5. **Re-askable.** Every answer reads its date from `parameters`. Nothing about today's data may be typed
   into a query.
6. **SQLite.** The workstation runs SQLite 3.53. Dates are ISO text. Where SQLite differs from PostgreSQL,
   the specification says so.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden checks and no solution to reveal. Hidden
checks run your whole script again, load included, on versions of the sources you have not seen: other
days in `parameters`, a ticker change for another company, a document that arrives the day after the day
asked about, a trade that was never booked. A script that is right only for today's data will not pass.

From part 2 onwards the starter includes the reference solution to part 1, so that you can build on it or
keep your own design.

## What this database is for

A point-in-time database makes an honest backtest possible; it does not make any backtest a forecast. It
records what the firm knew, errors included: the 341.95 the committee read was wrong, and the database will
faithfully say that it was what the firm had. And a query that agrees with another query has proved that
the two say the same thing, not that either is right. The questions at the end of part 3 will ask you
about all three.

T.H.
