# Briefing: the risk dashboard

**From:** Ingrid Solberg, Head of Risk
**For:** the Quant Lab
**Purpose:** one tested code base behind the weekly risk pack

## The problem

Every week I build the risk pack for each client from five spreadsheets: volatility in one, VaR and ES in another, the
crisis replays in a third. The definitions drift. Two analysts give the same client two VaRs, and nobody can say which
is the firm's. I want **one code base**, built on the C6 sheet, tested so that a change cannot quietly break it, that
produces the same view for every client portfolio in its own base currency, refuses to publish figures that cannot be
right, and draws them for the risk committee. The firm's risk engine will be built on it later, so its interface is
fixed in the sheet's section 15 and must not change.

## The data

| File | What it holds |
|---|---|
| `holdings.csv`, `accounts.csv`, `clients.csv` | every client's shares by account, each account's currency, each client's base currency |
| `prices.csv` | daily closes of the sixty shares in their listing currencies |
| `fx_rates.csv` | US dollars per unit of EUR, GBP and ZAR |
| `index.csv` | the firm's index, for betas |
| `<history>_prices.parquet` | the five crisis histories of the firm's library (section 14) |

The pack covers the shares in `holdings.csv`: no cash, bonds or funds. Say so in every note.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. The engine | `portfolio_returns`, `ewma_volatility`, `historical_var`, `expected_shortfall`, `max_drawdown`, `risk_pack`, and tests | One client's weekly figures from raw custodian rows, in any currency, on any price history. |
| 2. The record and the scenarios | `var_backtest`, `scenario_pack`, `sensitivities`, `hypothetical` | How the VaR has done, what the crisis library would do, and which way the client leans. |
| 3. The weekly pack | `check_pack`, `pack_all`, `dashboard`, `report.md` | Every client, checked, drawn and summarised in one command. |

## Constraints

1. **The C6 sheet is the specification.** Today's weights held constant; base-currency returns on the same day's rates;
   the quantile rule, ES at or below the quantile, the firm's EWMA, drawdowns from a starting value of 1, the backtest's
   forecasts from the returns before each day.
2. **Any price history.** `prices` is a long table with at least `date`, `ticker` and `close`; an environment's parquet,
   with its volumes and spreads, must work unchanged.
3. **Fast.** The whole pack for every client runs in a few seconds: pivot only what each client holds.
4. **Nothing you are given is changed.**

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, no solution to reveal. Hidden cases include
other clients, other base currencies and other price histories. Part 1 also runs your tests against faulty versions of
the engine. From part 2 on, the starter holds the reference code of the earlier parts.

## What the pack is for

It makes the weekly figures the same, checkable and comparable across clients. It does not make them mean more than
they do: a VaR is a quantile of one window, a replay is a history that never happened, and a sensitivity is a first-order
answer to a small question. The questions at the end of part 3 ask what the pack can and cannot tell a client.

I.S.
