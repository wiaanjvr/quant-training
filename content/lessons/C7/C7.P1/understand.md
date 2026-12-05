# Briefing: the rates and options module

**From:** Ingrid Solberg, Head of Risk
**For:** the Markets desk
**Purpose:** proper pricing and shocks for bonds, options and hedged positions in the firm's risk engine

## The problem

The firm's risk engine was built for shares. It applies the equity shock to every holding, so a gilt falls 30% in the
crash scenario, and it does not know that options exist, so Isobel Penrose's collar is invisible and her downside is
reported as if she held 1.5 million unprotected shares. I need a library the engine can call, with three abilities: price
and shock bonds off the firm's own curves, price and shock options, and revalue whole positions that mix shares, options
and bonds under any scenario.

## The data and the engine you are given

| File | What it holds |
|---|---|
| `yield_curves.csv` | daily government quotes, 3M to 30Y, for USD, GBP, EUR and ZAR |
| `bonds.csv` | the firm's 64 bonds with clean prices on 30 October 2026 |
| `vh_curves.py` | the firm's reviewed engine: `cash_flows`, `accrued_interest`, `quotes_on`, `bootstrap_curve`, `discount_factor` |

Import `vh_curves`; do not rewrite or change it. Its conventions are C7.1's and C7.3's.

## The house rules

- **Bonds** are dicts: `{"currency": "USD", "coupon": 0.03875, "frequency": 2, "maturity": "2034-04-15"}`. Prices are
  dirty, per 100 of face: every payment discounted on the curve bootstrapped from the quotes, times $e^{-s t}$ for a
  continuously compounded spread $s$ (C7.4's Z-spread).
- **Duration and convexity** are measured against a parallel shift of the continuously compounded zero curve, which is
  the same as a shift of the spread: $D = -\frac{1}{P}\frac{dP}{ds}$ in years and $C = \frac{1}{P}\frac{d^2P}{ds^2}$ in years
  squared. The estimate of a change is C7.2's, $\Delta P \approx P\left(-D\,\Delta + \tfrac{1}{2} C \Delta^2\right)$.
- **Key-rate durations** are C7.3's: bump one quote by plus and minus one basis point, rebuild the whole curve, reprice.
- **Options** are European, priced by Black-Scholes-Merton (C7.7) with $T$ = calendar days / 365. Greeks are plain
  derivatives in the units of C7.8: per unit of spot, of volatility and of rate, and theta per year.
- **Scenarios** move the curve's quotes (the curve is then rebuilt), the spot of each underlying by a proportion, and
  volatilities by an absolute amount. A rate scenario is designed: the firm's history moves almost entirely in level,
  so a steepener must be written down, not found in the data.
- **Tests.** Each of parts 1 and 2 asks for `test_` functions. They must pass on correct code and fail on the faults the
  part names. The checks swap the named function for faulty versions and run your tests.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Bonds | `bond_price`, `bond_risk`, `bond_shock` and tests | Any bond off any curve, with a spread: price, duration, convexity, key-rate durations, and a shock two ways. |
| 2. Options | `option_risk`, `option_shock` and tests | Price and Greeks, and a shock by full revaluation beside the Greeks' estimate. |
| 3. Positions and scenarios | `revalue`, `FINDINGS` | Shares, options and bonds together, revalued under the firm's scenarios, including a designed steepener. |

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden checks and no solution to reveal. Hidden checks run
your code on bonds, curves, dates, options, positions and shocks you have not seen. From part 2 the starter carries the
reference code of the earlier parts, which you may keep or replace with your own.

## What the module is for

A risk number is a statement about a model under a scenario, never a forecast. Full revaluation is the answer to "what
if"; duration, convexity and the Greeks are the explanation of it. The module must say which it is reporting.

I.S.
