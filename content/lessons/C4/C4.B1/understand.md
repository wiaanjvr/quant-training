# Briefing: the model portfolio review

**From:** Eleanor Vale, Managing Partner, with Naledi Dube
**For:** the Quant Lab
**Purpose:** the partners' review of the flagship balanced portfolio

## The problem

The flagship balanced portfolio (MWEI 0.40, HAEF 0.15, SGBE 0.35, KGLD 0.10, rebalanced at each month end) has
beaten its benchmark, the firm's index, since it launched on 1 November 2023. The partners will ask why: **market
exposure, a factor tilt, or skill?** The answer must be a decomposition with honest uncertainty, not a story.

The flagship's record, and its funds' NAVs, begin in November 2023: three years, with a bear market in each of the first two.
The review uses that record and says how little three years can settle.

## The data

| File | What it holds |
|---|---|
| `model_portfolios_daily.csv` | the five model portfolios' daily USD returns (definitions sheet, section 3), net of fund charges |
| `fund_prices.csv` | the four funds' NAVs |
| `index.csv` | the firm's index, in US dollars: the benchmark on the fact sheet |
| `yield_curves.csv` | the USD 3M yield; over 252, the daily risk-free return |
| `asset_factors_daily.csv` | the asset-class excess returns `EQUITY`, `BOND`, `GOLD`, and `RF` (as the factor analysis uses them) |
| `regimes.csv` | the market regime on each day |

## The method, fixed before anyone looks

- **Two kinds of return.** The compound (geometric) return is what a client experienced; the arithmetic mean of daily
  returns times 252 is what regressions decompose. Report both, for the flagship and the index, and the gap between
  them.
- **The outperformance** is the arithmetic mean daily active return (flagship minus index) times 252, with a 90%
  interval from a circular block bootstrap of the active returns: blocks of 21 days, 5,000 resamples.
- **The market.** The CAPM regression of the flagship's daily excess return on the index's, White standard errors; the
  identity outperformance = alpha + (beta - 1) x the market's mean excess return; the Treynor ratio.
- **The asset classes.** The regression of the flagship's excess return on `EQUITY`, `BOND` and `GOLD` together,
  White standard errors, and each exposure's contribution, loading times the factor's mean times 252.
- **The hedge.** The correlation of `EQUITY` and `BOND` within each regime.
- **Concentration.** The effective number of bets of the four funds' covariance matrix (definitions sheet, section 5).
- Every function that draws takes `rng` and draws only from it.

## The deliverables

| Part | Delivers |
|---|---|
| 1. The record | `record`, `active_interval`, and tests |
| 2. The decomposition | `market_split`, `factor_split`, `regime_correlation`, `effective_bets` |
| 3. The verdict | `FINDINGS` and `report.md` for the partners |

Each part is an independent assessment: three hint levels, hidden cases, no solution to reveal. Later starters carry
the reference code of earlier parts.

## What I will say, and what I will not

I will say what the flagship's record was, what explains it and how precisely. I will not say that it will beat its
benchmark again, and I will not call a residual skill when its standard error says otherwise. Three years is one
period; the hedge between shares and bonds that served the flagship can fail, as it did in our rate-shock stress
history, where shares and bonds fell together.

E.V.
