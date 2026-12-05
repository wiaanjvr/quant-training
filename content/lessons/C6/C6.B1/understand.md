# Briefing: the Solberg review

**From:** Ingrid Solberg, Head of Risk, for Eleanor Vale and the partners
**Client:** the Bekker Family Trust (C021), base currency rand
**Valuation date:** Friday 30 October 2026

## The problem

The partners want one family's risk reviewed properly, and I have chosen the Bekkers: ZAR 275 million in eighteen
Johannesburg and New York shares, ZAR 60 million face of the Republic of South Africa's 7.25% 2031 bond, and the gold
ETC. Everything is measured in rand. I want three questions answered: **how much could they lose**, under calm,
stressed and crisis conditions; **how wrong has our model been** about that before; and **what would we change**, with
what the change cannot promise.

## The data

| File | What it holds |
|---|---|
| `bekker_positions.csv` | `holding`, `kind` (`share`, `bond`, `fund`), `currency`, `quantity` (shares, face, units) and `custodian_value` (the bond's dirty value in rand) |
| `prices.csv`, `fund_prices.csv`, `fx_rates.csv` | closes, NAVs and rates on every business day |
| `bond_returns.csv` | the bond's daily total return (C6 sheet, section 13) |
| `regimes.csv` | each day's market regime |
| `regime_change_prices.parquet`, `index.csv`, `bonds.csv`, `rating_pd.csv` | the turn, the market, the bond, the rating table |

## The method, fixed before anyone looks

- **Returns.** Each holding's daily return in rand; today's weights held constant over all 782 days (C6 sheet, section 3).
- **Three conditions** (section 16). *Calm*: the calm days; *stressed*: the bear and high-volatility days. Each gives
  the volatility, 1-day 99% historical VaR and ES, 1-day 99% parametric VaR, the average pairwise correlation and the
  holding with the highest marginal contribution. *Crisis*: the stressed volatilities with their correlations moved
  halfway to one; parametric VaR, and VaR and ES from the multivariate Student $t$ ($\nu = 5$, one $\chi^2$ per scenario)
  with 200,000 scenarios from `np.random.default_rng(20261201)`.
- **The record.** The 1-day 99% historical VaR with a 250-day window, backtested over the family's history (section 9);
  volatility clustering; how a monthly figure scales; the probability of a large drawdown within a year from a circular
  block bootstrap.
- **The recommendation.** The turn replayed on today's holdings; a designed rand crisis; how long the largest and
  thinnest holding takes to sell; the bond's expected credit loss; the dollar exposure.
- Every function that draws takes `rng` and draws only from it.

## The deliverables

| Part | Delivers |
|---|---|
| 1. Three markets | `family_returns`, `condition_figures`, `crisis_covariance`, `mc_var`, and the figures |
| 2. The record | `var_backtest`, `clustering`, `drawdown_probability`, and the figures |
| 3. The recommendation | the stress, liquidity, credit and currency figures, `FINDINGS` and `report.md` |

Each part is an independent assessment: three hint levels, hidden cases, no solution to reveal. Later starters carry
the reference code of earlier parts.

## What I will say, and what I will not

I will say what the trust could lose under each condition, at a stated confidence and horizon, how often our model has
been wrong about it, and which risks dominate. I will not call any figure a worst case, present a stress as a forecast,
or say that a hedge or a sale removes risk it does not remove.

I.S.
