# Briefing: the portfolio analytics library

**From:** Naledi Dube, Portfolio Manager
**For:** the Quant Lab
**Purpose:** one tested library behind every client report

## The problem

Every quarter, Naledi's team rebuilds the same numbers for every client report: what the portfolio returned in the
client's currency, which holdings earned it, how risky it was, and how good the return was for the risk. Each analyst
does it slightly differently. Last quarter three analysts produced three Sharpe ratios for the same portfolio. The
firm needs **one library**, built on the definitions sheet, tested so that a change cannot quietly break it, and used
by every report.

## The data

| File | What it holds |
|---|---|
| `fund_prices.csv` | daily `nav` of the six funds (`fund_id`); NAV returns are net of each fund's charge |
| `fx_rates.csv` | US dollars per unit of EUR, GBP and ZAR on every business day |
| `yield_curves.csv` | government yields by currency and tenor; the 3M yield over 252 is the daily risk-free return |
| `index.csv` | the firm's index of the sixty shares, in US dollars |

The firm's five model portfolios (definitions sheet, section 3) hold four funds in fixed target weights, rebalanced at
the close of the last business day of each month, invested at the close of their launch date:

| Model | MWEI | HAEF | SGBE | KGLD | Launch |
|---|---|---|---|---|---|
| `cautious` | 0.30 | | 0.60 | 0.10 | 2023-11-01 |
| `income` | 0.40 | | 0.55 | 0.05 | 2026-02-02 |
| `balanced` | 0.55 | | 0.35 | 0.10 | 2023-11-01 |
| `growth` | 0.85 | | 0.10 | 0.05 | 2023-11-01 |
| `flagship` | 0.40 | 0.15 | 0.35 | 0.10 | 2023-11-01 |

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Returns | `log_returns`, `base_returns`, `portfolio_returns`, `contributions`, `time_weighted_return`, and tests | Returns in any currency, portfolios that drift and rebalance, contributions that add up, and returns across flows. |
| 2. Risk and reward | `annualised_covariance`, `portfolio_volatility`, `sharpe`, `sortino`, `tracking_error`, `information_ratio`, `max_drawdown`, `sharpe_interval` | Risk from the covariance matrix, the firm's ratios exactly as defined, and how uncertain a Sharpe ratio is. |
| 3. The pack | `analytics_pack`, `pack_chart` | One command: any model, any currency, every figure and a page of charts. |

## Constraints

1. **The definitions sheet is the specification.** Sample statistics use `ddof=1`; the Sortino ratio's downside
   deviation does not. Annualise by 252. The risk-free rate is the 3M yield **of the client's currency**, dated the same
   day as the return.
2. **Currency first.** A return in a client's currency compounds the fund's dollar return with the move in the price
   of a dollar; it is never the sum of the two.
3. **Contributions add up.** The holdings' contributions sum exactly to the compound return.
4. **Randomness is reproducible.** Every function that draws takes `rng`, a `numpy.random.Generator`, and draws only
   from it.
5. **Nothing you are given is changed.**

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, no solution to reveal. Hidden cases include
other models, other currencies, other rebalance dates and series that start and end on different days. Part 1 also
runs your tests against faulty versions of the library. From part 2 onwards the starter includes the reference solution
of the earlier parts.

## What the library is for

It makes every report's arithmetic the same and checkable. It does not make the numbers mean more than they do: three
years of returns describe three years, a Sharpe ratio has a wide interval, and a model portfolio's past is not its
future. The questions at the end of part 3 ask what the pack can and cannot tell a client.

N.D.
