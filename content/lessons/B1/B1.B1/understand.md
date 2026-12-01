# Briefing: what really drives the model portfolios

**From:** Eleanor Vale, Managing Partner
**For:** the Quant Lab
**Requested by:** Naledi Dube (portfolios) and Ingrid Solberg (risk), for the annual allocation review

## The problem

The firm runs three house models for the families' equities: **conservative**, **balanced** and **growth**,
one for each risk profile. Each is a set of sector targets (`model_portfolios.csv`, the same file A3.4 used),
implemented in the forty names of the equity sleeve. Naledi says the models are diversified across up to forty
names and ten sectors. Ingrid says they are one bet on the market wearing forty names, and that in a stressed
market they are worse than that. Ingrid's risk system cannot settle it, because its stress estimate has stopped
working.

Before the review I want one analysis that both of them accept. It should give covariance estimates that are
valid, each model's risk measured from them over the whole history and in stress, and the statistical drivers of that
risk: how much of each model's variance the first principal component carries, and how many components it
takes to explain most of it.

## The sources

| Source | What it holds |
|---|---|
| `sleeve_history.csv` | the risk system's daily returns for the forty names, one column per ticker, empty where the vendor's feed failed |
| `equity_sleeve.csv` | the forty names, with their sectors and currencies |
| `model_portfolios.csv` | each risk profile's sector targets (`risk_profile`, `sector`, `target_weight`) |
| `regimes.csv` | the market regime on each day: `bull`, `bear`, `high_volatility` or `calm` |

The feed fails most when markets are busiest. Twelve names each lose a block of four to nine days during the
high-volatility spells, eight more lose a single day elsewhere, and Halcyon Data (HLD) is missing for three weeks
around a trading suspension in March 2024.

## The house rules

Naledi and Ingrid have agreed these, and nobody re-opens them at the review.

- **Returns** are the simple daily returns in the file, in each share's own currency. A family invested from
  another currency carries currency risk on top; this analysis leaves it out, as B1.5 did.
- **Estimation.** Each correlation is measured over the days on which both names have a return; each volatility
  over the days on which its name has one; sample statistics throughout (`ddof=1`). The **normal** estimate
  uses every day; the **stress** estimate uses only the high-volatility days in `regimes.csv`.
- **Repair.** If a correlation matrix has an eigenvalue below `1e-6`, it is repaired as in B1.6. Raise every
  eigenvalue below `1e-6` to `1e-6`, rebuild, and restore the unit diagonal. The covariance matrix is then
  $\boldsymbol{\Sigma} = \mathbf{D}\mathbf{C}\mathbf{D}$, with each name's own volatility in $\mathbf{D}$. A matrix that needs no
  repair is used exactly as estimated.
- **The models in the sleeve.** Each sector's target is split equally between the sleeve's names in that sector.
  A model whose target names a sector with no name in the sleeve cannot be implemented and is refused.
- **Risk.** Variances are $\mathbf{w}^\top\boldsymbol{\Sigma}\mathbf{w}$ on daily data. Volatilities are annualised with
  $\sqrt{252}$. A sector's share of a model's variance adds up $w_i(\boldsymbol{\Sigma}\mathbf{w})_i$ over its names and
  divides by $\mathbf{w}^\top\boldsymbol{\Sigma}\mathbf{w}$ (B1.4).
- **Principal components** come from the covariance matrix itself, because a history with gaps has no complete
  returns matrix to decompose. Eigenvalues are taken largest first. Each eigenvector is a column of unit length,
  signed so that its entries add up to a positive number. A model's variance along component $k$ is
  $\lambda_k(\mathbf{v}_k^\top\mathbf{w})^2$ (B1.5). The number of **bets** a model makes is the number of leading
  components, in eigenvalue order, needed to explain at least 90% of its variance.
- **Randomness.** Functions that simulate take `rng` and draw only from it; the analysis uses one generator,
  seeded `20261201`.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. The estimates | two functions and tests | The normal and stress covariance estimates by the house rules, valid by construction, with tests that would catch a broken repair. |
| 2. The models' risk | five functions | Each model's weights in the sleeve, its volatility, its risk by sector as a heatmap, and simulated stress days for all three models. |
| 3. The drivers | three functions and `FINDINGS` | Each model's variance split across the principal components, its number of bets, and the findings for the review. |

## Constraints

1. **Generic where it says so.** Hidden checks run every function on histories, models and matrices you have not
   seen.
2. **Valid matrices only.** Nothing downstream of part 1 may receive a matrix that `np.linalg.cholesky` refuses.
3. **Reproducible.** A simulated figure must come back exactly from its seed.
4. **No false labels.** A principal component is a statistical direction, not a named risk, unless the evidence
   is overwhelming.

## How it will be assessed

Each part is an independent assessment, with three hint levels, hidden checks and no solution to reveal. From
part 2 onwards the starter contains the reference solution to the earlier parts, so that you can build on it or
keep your own. Part 3's `FINDINGS` is checked against your own functions and against the firm's own figures.
Its free text is checked for length only.

## What this analysis is for

It describes how the models' risk behaved over November 2023 to October 2026 as a whole and in its two short
high-volatility spells. It is evidence for the committee's judgement about the models' design, not a forecast
of their risk, and nothing in it is advice to any family.
