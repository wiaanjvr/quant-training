# Briefing: the comprehensive portfolio risk engine

**From:** Ingrid Solberg, Head of Risk  
**For:** the Quant Corner, with Naledi Dube and Eleanor Vale  
**Client book:** mixed private-client portfolios in GBP, USD, EUR and ZAR  
**Valuation date:** Friday 30 October 2026

## The problem

The firm's risk view is a weekly spreadsheet. It marks a bond with the same method as a share, values a
currency forward at zero because its notional is not cash, ignores a put until expiry and converts all foreign
positions at today's rate. Then it calculates one VaR percentile from whichever days happened to remain in a
short price history. The result is easy to produce, easy to format and difficult to defend.

Vale & Harrow needs one engine for the whole client book. A portfolio may hold equities, funds, fixed income,
currency forwards and vanilla options in several currencies. Histories may be short, incomplete or fat-tailed.
Pairwise histories can produce a correlation matrix that is inconsistent, so a Cholesky factorisation may fail.
Some positions are concentrated, and some cannot be sold at one day's market close. The engine must show not
only how much risk it estimates, but also the route by which that number was produced and the places where the
measurement is weak.

CAP05 has four independent parts. From part 2 onwards, the starter carries the firm's reference implementation
of earlier parts so a design choice cannot block later work. All functions use only the specified inputs. Nothing
passed in may be changed. All random draws must come from the `np.random.Generator` supplied by the caller.

## The controlled client book

The engine uses four small text fixtures rather than a vendor feed.

| File | What it holds |
|---|---|
| `cap05_book.json` | one multi-asset book, with quantities, contracts, currencies and asset-class labels |
| `cap05_market.json` | spots, net asset values, FX to GBP, zero rates, credit spreads, option data and liquidity observations |
| `cap05_factor_returns.csv` | 420 business days of seven factor returns, with missing observations and fat-tailed moves |
| `cap05_backtest.csv` | dated one-day VaR forecasts and subsequent losses for the live model record |
| `cap05_scenarios.json` | two kinds of designed stress and a severe direction for reverse stress |

Money is reported in GBP. A rate, yield, spread, return or factor shock is a decimal. A basis point is 0.0001.
The book value may contain a negative derivative value, but the total portfolio must remain non-negative.
Derivative value is not liability exposure: each report distinguishes market value from the notional or risk
that produced it.

## Part 1: instrument prices and sensitivities

Build the instrument layer first. Equities and funds are quantity times local market value times the base
conversion. A bond is discounted cash flows at its currency's risk-free rate plus the named credit spread. Use
the bond's coupon frequency and fractional first period. A GBP/USD forward is the present value in GBP of the
dollar amount at spot minus the agreed sterling amount at the strike. A vanilla option uses Black-Scholes-Merton,
with its own dividend yield and volatility.

The engine must expose sensitivities as pounds of P&L for a unit move in the relevant factor. For a return of
$x$, a linear exposure $b$ contributes $bx$. With gamma exposure $g$, the first two terms contribute

$$
\Delta P\&L = bx + \tfrac{1}{2}g x^2.
$$

Here the bond loadings are derivatives with respect to a decimal change in yield, not a one-basis-point display.
The option's delta loading is value delta times spot, quantity and FX, while its gamma loading is option gamma
times spot squared, quantity and FX. Report DV01 separately as the positive money loss for a one-basis-point
rise in yield.

Every full repricing in the stress module must independently check the sensitivity layer: for a small move, the
Taylor change and the repriced change should agree; for a large move, the difference is allowed and must remain
visible.

## Part 2: VaR and Expected Shortfall

Do not delete every gap by forward filling. Historical VaR uses rows for which every factor required by the
portfolio is present and returns the number of complete rows alongside the figure. Covariance uses each
available pair after a fixed 2.5% winsorisation of each factor. The resulting pairwise matrix can be invalid:
repair it by symmetric eigenvalue clipping and report that it was repaired. A repaired matrix is a modelling
choice, not a recovery of unobserved covariance.

For losses $\ell$ and confidence $\alpha$, define the positive VaR and Expected Shortfall as

$$
\text{VaR}_\alpha = Q_\alpha(\ell), \qquad
\text{ES}_\alpha = \mathbb{E}[\ell \mid \ell \geq \text{VaR}_\alpha].
$$

The historical method uses observed factor moves and the linear-quadratic P&L. The parametric method is
delta-normal, with zero mean assumed at a one-day horizon. The Monte Carlo method uses the repaired covariance
and a multivariate Student $t$ with five degrees of freedom. One chi-square draw is shared by all factors in a
scenario. Scale the $t$ draw by $\sqrt{(\nu-2)/\nu}$ so its covariance is the covariance supplied to the
function. The Monte Carlo P&L keeps the quadratic equity term, which the closed-form parametric method does not.

A VaR is not a maximum loss. Its disagreement with historical and Monte Carlo figures is evidence about
assumptions, not permission to select the smallest value.

## Part 3: the model's record and the risk's owners

Backtest the live forecasts in `cap05_backtest.csv`: count a breach only when the positive actual loss is
strictly greater than the positive forecast. Return the breach rate, the likelihood-ratio statistic and p-value
for Kupiec coverage, and Christoffersen's independence test. A low p-value is reported without hiding the
offending dates behind an average.

Risk decomposition uses the factor covariance and the holding loadings:

$$
\sigma_p = \sqrt{\boldsymbol{\beta}_p^\top \boldsymbol{\Sigma}\boldsymbol{\beta}_p},
\qquad c_i = \frac{\boldsymbol{\beta}_i^\top\boldsymbol{\Sigma}\boldsymbol{\beta}_p}{\sigma_p}.
$$

Here $c_i$ is holding $i$'s contribution to volatility in pounds, and the holding contributions must sum to
$\sigma_p$. Factor contributions use the same Euler rule. Aggregate the holding contributions by currency and
asset class; none of those aggregates may be treated as independent views. The test requires both the arithmetic
reconciliation and the independent matrix computation.

Concentration uses gross market-value weights, HHI $\sum w_i^2$, the effective number $1/\text{HHI}$ and the top
one and top three shares. Liquidity days are quantity divided by 20% of the observed average daily volume for
shares. Named fixed terms in the market fixture govern the less transparent instruments. Today's liquidity is
not a promise about liquidity in a stress.

## Part 4: stress, overnight processing and the report

Apply each scenario through full repricing, not only through a linear beta. The two hypotheticals are designed
stories. The historical entry is a replay vector, not a forecast and not a claim that the same episode will recur
with the same correlations. Reverse stress is a scale on the stated joint direction, found by bisection, such
that the repriced loss is the requested fraction of today's value. If the direction never reaches the requested
loss before the search ceiling, raise a `ValueError` instead of fabricating a scale.

The overnight engine must reuse one set of common Monte Carlo factor shocks across client books, process
scenario chunks and keep no giant clients-by-scenarios matrix. A defensible bound for the controlled benchmark
is 250 clients, 50 holdings each and 50,000 common scenarios, completed in no more than 1,800 seconds with
aggregate retained scenario state below 64 MB, excluding file ingestion. The scaling is linear in clients once
the common paths exist. This is an engineering bound for the fixture, not a guarantee on a vendor platform.

Write `report.md` with sections for **Scope**, **Pricing and sensitivities**, **VaR and Expected Shortfall**,
**Backtests**, **Decomposition**, **Stress and liquidity**, **Overnight bounds**, **Assumptions** and
**Limitations**. Every figure in the report must come from the code's own objects. State the horizon, confidence,
currency, covariance estimator, Student $t$ degrees of freedom, covariance repair, participation rate, scenario
meaning and overnight bounds. Include actual losses and exceedance statistics even when the percentile looks
favourable.

The final report may guide a risk review, but it cannot prove a future worst case, a true probability of a
scenario or a selling price. Short and gappy history, fat-tail model choice, linear sensitivities, fixed
correlations, stale marks, estimated liquidity and the next unseen crisis all remain assumptions. The figure is
useful because its evidence and its limits arrive together.
