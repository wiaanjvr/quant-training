# Briefing: the factor analysis

**From:** Naledi Dube, Portfolio Manager, with Tobias Harrow
**For:** the Quant Lab
**Purpose:** a standing factor analysis for the investment committee

## The problem

The committee oversees nine portfolios: the firm's five model portfolios, its three direct-equity strategies and one
external fund on the buy list, Wrenfield Smaller Companies. Each quarter it asks three questions of each: **what is
it exposed to, how stable is that exposure, and what is left unexplained?** Today the answers come from whoever is
free, by whatever method they prefer. The committee wants one analysis, run the same way every quarter, with the
method fixed before anyone sees a result.

## Two worlds, two factor sets

The definitions sheet's rule is absolute: the research universe and the firm's market data are different worlds,
and one is never regressed on the other.

| Group | Portfolios | Frequency | Factors |
|---|---|---|---|
| Equity books | Wrenfield Smaller Companies Fund; Vale Quality, Core and Defensive Equity | monthly | `MKT_RF`, `SMB`, `HML`, `MOM`, `QUAL`, `LOWVOL`, built from the research database |
| Model portfolios | `cautious`, `income`, `balanced`, `growth`, `flagship` | daily | `EQUITY`, `BOND`, `GOLD`: asset-class excess returns |

The asset-class factors are the firm's, in `asset_factors_daily.csv`: `EQUITY` is the index's daily return less the
risk-free return; `BOND` is the daily return of a constant-maturity 10-year US government par bond,
$y_{t-1}/252 - D_{t-1}\,(y_t - y_{t-1})$ with $D = \big(1 - (1 + y/2)^{-20}\big)/y$ its modified duration, less the
risk-free return; `GOLD` is the gold price's return less the risk-free return; `RF` is the USD 3M yield dated $t$ over
252. Every factor is an excess return, so an intercept is an alpha and not a bond's interest income in disguise.

## The data

| File | What it holds |
|---|---|
| `screening.db`, `screening.py`, `pit.py` | the research database, its loader, and the firm's reviewed factor functions (C4.8, C4.9) |
| `usd_bills_monthly.csv` | the USD 3M yield on every screening month end (`date`, `yield_3m`): from 30 November 2023 the 3M yield in `yield_curves.csv`, which begins that month; earlier month ends from the firm's cash-desk record |
| `factors_monthly.csv` | the firm's factor file: `MKT_RF`, `SMB`, `HML`, `MOM`, `QUAL`, `LOWVOL`, `RF` |
| `wrenfield_returns.csv`, `strategies_returns.csv` | the equity books' monthly USD returns (Wrenfield net of its charge; the strategies gross) |
| `model_portfolios_daily.csv` | the five model portfolios' daily USD returns, one column each (definitions sheet, section 3) |
| `asset_factors_daily.csv` | `EQUITY`, `BOND`, `GOLD`, `RF`, daily |

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. The factor library | `factor_library` | The six factors and the risk-free rate rebuilt from the database, point in time, reproducing the firm's file. |
| 2. The exposure engine | `exposures`, `rolling_exposures`, `holm` | Any portfolio on any factor set: alpha, loadings, robust standard errors, rolling loadings and a correction for many alphas. |
| 3. The report | `FINDINGS`, `report.md`, a heatmap | Every portfolio analysed the same way, and written up with its limitations. |

## Constraints, fixed before anyone looks

1. **Point in time.** No factor or rolling exposure may use information from after the date it is reported. The
   checks cut the data at several dates and compare.
2. **One method.** Monthly regressions use Newey-West standard errors with 3 lags; daily ones use White's (B4.8).
   Alphas are annualised by 12 or 252. Every factor in a set is fitted at once.
3. **Many portfolios.** Holm's procedure at 5% runs across the four equity books' alphas: they are the hypotheses
   about skill. The model portfolios are combinations of funds with no manager to judge.
4. **Reproducible.** The library reproduces `factors_monthly.csv`; every figure in the report is written from the
   value the code computed.
5. **Nothing you are given is changed.**

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, no solution to reveal. Hidden cases include
simulated portfolios with known exposures, series that start and end on different dates, and residuals that persist.
Part 3's starter includes the reference engine of part 2.

## What the analysis will say, and what it will not

It will say what each portfolio has moved with, how much that has changed, and how much is left over, with honest
standard errors. It will not say what any portfolio will return, and it will not call a residual skill without the
correction for looking at several. Exposures are estimated on short records of one period; the factors themselves are
portfolios whose premia vary. The report's Limitations section says so in its own words.

N.D. and T.H.
