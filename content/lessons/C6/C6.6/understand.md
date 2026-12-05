# Factor exposure and risk attribution

The Reyes-Montoya family holds USD 13.00 million in 19 holdings: sixteen shares in dollars and euros, the Meridian
World Equity Index ETF (MWEI), the Stonebridge government bond ETF (SGBE) and the Kestrel gold ETC (KGLD). Ingrid's
pack says its volatility is 11.70% a year. Naledi wants two answers the pack does not give: **which holdings that risk
comes from**, and **how much of it is one big bet on the equity market**. Adding up the holdings' own volatilities,
weighted, gives 22.07%; the portfolio's is about half that, so no holding's risk can simply be read off its own
volatility. The answers come from two decompositions that add up exactly.

Throughout, returns are daily simple returns in US dollars (the family's base currency), the window is every return
from 2023-11-02 to 2026-10-30 (782 days), and the weights are today's, held constant (C6.3).

## Splitting volatility by holding

With $\boldsymbol\Sigma$ the annualised covariance matrix and $\mathbf{w}$ the weights, the portfolio's volatility is
$\sigma_p = \sqrt{\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}}$ (C4.3). Ask what happens to it if a little more of
holding $i$ is bought with riskless cash. Bump $w_i$ by a small $h$ and recompute:

$$
\text{MCR}_i = \frac{\sigma_p(\mathbf{w} + h\,\mathbf{e}_i) - \sigma_p(\mathbf{w})}{h} \;\longrightarrow\; \frac{(\boldsymbol\Sigma\mathbf{w})_i}{\sigma_p}
$$

as $h$ shrinks, with $\mathbf{e}_i$ the vector with a one in place $i$. This is the **marginal contribution to risk**:
volatility added per unit of weight. $(\boldsymbol\Sigma\mathbf{w})_i$ is holding $i$'s covariance with the whole
portfolio, so a holding that moves against the rest has a negative marginal contribution. Multiply by the weight and
the **component contributions** add up to the volatility exactly:

$$
\text{CR}_i = w_i\,\text{MCR}_i, \qquad \sum_i \text{CR}_i = \frac{\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}}{\sigma_p} = \sigma_p
$$

Divided by $\sigma_p$, a component is B1.4's **risk contribution**, the holding's share of variance. The family's
largest three:

| Holding | Weight | Marginal | Component | Share of risk |
|---|---|---|---|---|
| MWEI | 15.4% | 0.150 | 2.30 points | 19.7% |
| Corran Apparel (CRA) | 7.2% | 0.225 | 1.63 points | 13.9% |
| Halcyon Data (HLD) | 5.5% | 0.262 | 1.45 points | 12.4% |
| SGBE | 23.1% | -0.014 | -0.33 points | -2.8% |

Three holdings, 28.1% of the money, carry 45.9% of the risk; SGBE, the largest holding by value, *reduces* it. The two
columns answer different questions. The **component** says where today's risk sits. The **marginal** says what the
next dollar does: Halcyon has the highest, so selling it first cuts the most risk per dollar sold, even though MWEI
carries more of the total.

```python
cov = returns.cov() * 252
w = weights.reindex(cov.index).fillna(0.0)             # by name (C4.3)
sigma = np.sqrt(w @ cov @ w)
marginal = cov @ w / sigma
component = w * marginal                               # sums to sigma
```

## A factor risk model

A covariance matrix of 19 holdings has 190 numbers, each estimated with error, and it says nothing about *why* the
holdings move together. A **factor risk model** explains every holding's return by a few common factors and a
remainder of its own:

$$
r_{i,t} = a_i + \sum_k b_{ik}\, f_{k,t} + e_{i,t}
$$

The factors here are C4's three asset-class factors, `EQUITY`, `BOND` and `GOLD`, the daily excess returns of the
firm's index, a 10-year US government bond and gold. Each holding is regressed on all three together, OLS with an
intercept (C4.7); the loadings $b_{ik}$ form the matrix $\mathbf{B}$. Risk does not depend on means, so plain returns are
regressed, and the intercept absorbs the mean and the risk-free rate. The model's covariance is then

$$
\boldsymbol\Sigma_M = \mathbf{B}\,\boldsymbol\Sigma_f\,\mathbf{B}^\top + \operatorname{diag}(\mathbf{d})
$$

with $\boldsymbol\Sigma_f$ the factors' sample covariance and $d_i$ the sample variance of holding $i$'s residuals, its
**specific variance**, both with `ddof=1` and annualised ×252. Because OLS residuals are uncorrelated with the factors,
each diagonal entry equals the holding's own variance exactly: C4.4's split of a share into systematic and
idiosyncratic risk, with three factors instead of one. The off-diagonal entries are where the model makes its claim:
specific returns are **assumed** independent, so two holdings are related only through the factors.

For the family the model gives 11.60%, against 11.70% from the sample covariance. The gap is what the model throws
away: the euro moves of the six euro shares, and their sector ties, which no factor names.

## Splitting volatility by factor

The portfolio's **exposures** are $\mathbf{b}_p = \mathbf{B}^\top\mathbf{w}$: 0.676 to `EQUITY`, 0.205 to `BOND` and
0.044 to `GOLD`. The model's variance splits into a part for each factor and a specific part, and the same Euler step
turns them into volatility components that add up to $\sigma_M$:

$$
\sigma_M = \sum_k \frac{b_{p,k}\,(\boldsymbol\Sigma_f\mathbf{b}_p)_k}{\sigma_M} + \frac{\sum_i w_i^2 d_i}{\sigma_M}
$$

| | Component | Share of the model's variance |
|---|---|---|
| `EQUITY` | 10.21 points | 88.1% |
| `BOND` | -0.40 points | -3.5% |
| `GOLD` | -0.06 points | -0.5% |
| specific | 1.84 points | 15.9% |

That is Naledi's second answer. 72.3% of the money is in equities, directly or through MWEI, and 88.1% of the risk is
the equity market: one big bet. The bond and gold holdings matter mainly by moving slightly against it.

The components add up to the model's 11.60%, not to the sample's 11.70%. Each decomposition is exact against its
own covariance matrix; mixing them is the usual mistake.

## What the numbers do not say

- **Marginal contributions are first-order.** Moving all of Corran and Halcyon, 12.8% of the portfolio, into SGBE is
  predicted to cut volatility by 3.26 points; recomputing gives 2.92. For a large trade, recompute.
- **The split depends on the window.** On the 163 bear and high-volatility days `EQUITY` is 95.3% of the model's
  variance; on the 296 calm days, 76.7%. In a sell-off correlations rise and the market's share grows (C4.3).
- **A loading is an estimate.** Halcyon's loading on `BOND` is 0.44 with a t-statistic of 1.6: noise, not a rate
  hedge. A share's loading on a factor that does not drive it is mostly estimation error.
- **The model sees only its factors.** Currency, sector and a single company's news are all "specific" here. The
  next lessons name some of them.
