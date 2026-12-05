# Briefing: the rebalancing engine

**From:** Naledi Dube, Portfolio Manager
**For:** the Quant Lab
**Purpose:** one engine that keeps every account inside its mandate, at the least cost and tax

## The problem

The firm runs 72 client accounts, each in one currency, each holding shares listed in that currency. Every account
has a mandate in the register, and prices move every day, so some accounts drift outside their rules: a holding grows
past its cap, a sector past its limit, cash runs low or piles up. Today an adviser notices, guesses a fix and sells
whichever lot comes first on the custodian's screen. The firm needs an **engine** that does it properly for every
account, every morning: the cheapest trades that restore the mandate, each explained, and a clear refusal when a
mandate cannot be met.

## The data

| File | What it holds |
|---|---|
| `transactions.csv` | every account's deposits, withdrawals, purchases, sales, dividends and fees, in order |
| `prices.csv` | daily closes of the 60 shares, in their listing currencies |
| `securities.csv` | each share's sector, listing currency and vendor beta |
| `cost_model.csv` | the desk's typical quoted spread per share; one-way cost = half the spread + 10 bp commission |
| `mandates.json` | the register: an account id to its mandate |
| `fx_rates.csv` | US dollars per unit of each currency, for totals across accounts |

A mandate uses C5.4's keys and four more:

```python
{"max_position": 0.20, "max_sector": 0.40, "cash": [0.01, 0.06], "max_turnover": 0.30, "tax_rate": 0.20,
 "exclude": ["GWC"], "beta": [0.9, 1.1], "target": {"ABE": 0.097, ...}, "band": 0.05}
```

`cash` is the range for the account's cash weight; `max_turnover` limits the value bought and sold together, as a
share of the account; `target` with `band` asks every share to stay within the band of
its target weight (a share the target leaves out has target zero); `tax_rate` is the client's rate under the firm's
simplified rule (C5.7: each lot sold is taxed on its positive gain; losses earn nothing; charities pay 0).

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. The book | `build_book`, `book_weights`, and tests | Each account's lots (sales matched first in, first out), cash and value, from the records. |
| 2. The proposal | `propose_trades` | For one account, the cheapest trades in spreads, commission and tax that restore every rule, each with the rule it restores. |
| 3. The run | `run_engine`, a report | Every account in the register, each proposal checked before it is accepted, one page for the partners. |

## Constraints

1. **The records are the truth.** Lots come from the transactions; the custodian's average cost is never used.
2. **Weights are shares of the account's value before trading.** Costs are paid from cash when trading; tax is
   reported, not paid from cash today. Fractional shares are allowed.
3. **The engine never opens a position on its own.** It trades only shares the account holds or its target names, and
   never buys an excluded share. Choosing a new holding is an investment decision for a person.
4. **Every trade has a reason.** A trade names a rule that binds after trading and that the trade moves towards, from
   `exclude`, `max_position`, `max_sector`, `beta_ceiling`, `beta_floor`, `band`, `cash_floor` and `cash_ceiling`.
5. **What cannot be done is refused.** A mandate no trades can meet raises `ValueError` beginning `"infeasible"` for
   one account, and is recorded with its reason in a run, which carries on.
6. **Nothing is accepted unchecked.** The run checks every proposal against its mandate; a proposal that breaks it is
   rejected, never executed.
7. **Nothing you are given is changed.**

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, no solution to reveal. Hidden cases include
accounts with beta bands, targets that name shares the account does not hold, lots at gains and losses, mandates that
contradict themselves, another day's prices and a changed register. Part 1 runs your tests against faulty versions of
the book. From Part 2 onwards the starter includes the reference solution of the earlier parts.

## What the engine is for

It restores rules at the least cost and says why. It does not decide whether the rules, the targets or the tax are
right: a cap that forces the sale of a family's best performer is a conversation for the adviser, and the engine's
job is to price it honestly. Its costs are the desk's proportional estimates and its tax rule is simplified; the
report says so.

N.D.
