# Minimum variance and maximum Sharpe portfolios

Every allocation review ends with someone asking for "the optimal portfolio". There are two famous answers, and
Naledi wants to know what each needs, what each gives, and how much either can be trusted. Base currency USD; the
four funds MWEI, HAEF, SGBE and KGLD; the investment committee's capital market assumptions and the three-year
covariance matrix (C5.1); $r_f = 3.30\%$, the latest USD 3M yield, because the expected returns are forward-looking.

## Minimum variance: no expected returns at all

The minimum-variance portfolio is C4.5's, now used as a construction method in its own right. Its one virtue is what
it leaves out: it needs only $\boldsymbol\Sigma$, so errors in expected returns, the large errors, cannot reach it.
Long-only on these funds it is 13.5% MWEI, 0.9% HAEF, 79.8% SGBE and 5.8% KGLD, with 3.32% volatility. It loads on
whatever was calm and on whatever moved against the rest: SGBE, whose correlation with the equity funds was $-0.45$.
Its weakness is the same fact turned round: it ignores reward entirely, and with many assets it concentrates in the few
that happened to be quiet.

## Maximum Sharpe: reward per unit of risk

For weights $\mathbf{w}$ the **ex-ante Sharpe ratio** is

$$
S(\mathbf{w}) = \frac{\boldsymbol\mu^\top\mathbf{w} - r_f}{\sqrt{\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}}}
$$

with annual inputs. It is not C4.6's Sharpe ratio, which is measured on a past series of daily excess returns; this
one is a forecast made of assumptions. Without constraints the maximum is C4.5's tangency portfolio,
$\boldsymbol\Sigma^{-1}(\boldsymbol\mu - r_f\mathbf{1})$ scaled to sum to one. Here that is 103% MWEI, $-73\%$ HAEF, 70%
SGBE and $-1\%$ KGLD, with a Sharpe ratio of 0.50: once again, the optimiser sells one equity fund to buy its twin.

With constraints a ratio is awkward to optimise directly, but it has a trick. Write $\mathbf{y} = \mathbf{w}/\kappa$ with
$\kappa > 0$ chosen so that $(\boldsymbol\mu - r_f\mathbf{1})^\top\mathbf{y} = 1$. Then maximising $S$ is minimising the
denominator:

$$
\min_{\mathbf y}\ \mathbf{y}^\top\boldsymbol\Sigma\mathbf{y} \quad \text{s.t.} \quad (\boldsymbol\mu - r_f\mathbf{1})^\top\mathbf{y} = 1,\ \ \mathbf{y} \ge \mathbf{0},\ \ y_i \le c\,\mathbf{1}^\top\mathbf{y}
$$

and $\mathbf{w} = \mathbf{y}/\mathbf{1}^\top\mathbf{y}$. A cap $w_i \le c$ becomes the homogeneous $y_i \le c\,\mathbf{1}^\top\mathbf{y}$.
It is a convex quadratic programme, so C5.1's solvers and checks apply. It needs at least one allowed portfolio that
expects more than cash; if none does, there is no maximum-Sharpe portfolio to report (C4.5's convention: raise
`ValueError`).

Long-only, the answer is 26.7% MWEI and 73.3% SGBE: an expected 5.00% at 4.14% volatility, Sharpe 0.41. The
minimum-variance portfolio's Sharpe ratio on the same assumptions is 0.32.

## How sensitive are the weights?

For the unconstrained tangency the derivatives have a closed form. With $\mathbf{x} = \boldsymbol\Sigma^{-1}(\boldsymbol\mu - r_f\mathbf{1})$
and $\mathbf{w} = \mathbf{x}/\mathbf{1}^\top\mathbf{x}$,

$$
\frac{\partial\mathbf{w}}{\partial\boldsymbol\mu^\top} = \frac{(\mathbf{I} - \mathbf{w}\mathbf{1}^\top)\,\boldsymbol\Sigma^{-1}}{\mathbf{1}^\top\mathbf{x}}
$$

a matrix whose column $j$ says how every weight moves when $\mu_j$ moves. MWEI's entry in HAEF's column is $-64$: half a
point on HAEF's assumption moves MWEI's weight by 32 points. Two nearly identical assets make $\boldsymbol\Sigma$ nearly
singular, and $\boldsymbol\Sigma^{-1}$ amplifies (B1.3).

Constraints tame the size of the positions but not the instability; they turn it into jumps. Raise HAEF's assumed
return and nothing happens until +1.20 points, when HAEF enters; by +1.64 points MWEI has gone entirely and HAEF holds
25.5%. Over that range the maximum Sharpe ratio rises only from 0.411 to 0.424. C4.7 measured HAEF's alpha as
$-0.6\%$ a year with a standard error of 2.34 points, so the whole swap happens inside 0.7 of one standard error of
the one number that decides it. Add MWEF, which tracks MWEI's index for 0.33 points more in charges, and a third of a
point moves the equity sleeve between the two.

| Assumption about HAEF | MWEI | HAEF | SGBE | Sharpe ratio |
|---|---|---|---|---|
| no alpha (the committee's) | 26.7% | 0% | 73.3% | 0.411 |
| +1.20 points | 26.7% | 0% | 73.3% | 0.411 |
| +1.64 points | 0% | 25.5% | 74.5% | 0.424 |

## Reading the instability

The two portfolios in the last rows are very different holdings with almost the same Sharpe ratio: the objective is
**flat** near its top. Where the top is flat, the position of the maximum is decided by small differences in the
inputs, which are exactly the differences the inputs cannot measure. That is why checks compare Sharpe ratios rather
than weights, and why "the optimal portfolio" should never be presented as if it were known.

A professional report therefore shows how far each assumption can move before the answer changes, beside how far
that assumption could plausibly be wrong.

## The caveat

Minimum variance is stable because it ignores the inputs that are hardest to estimate; maximum Sharpe is unstable
because it uses them. Neither is "right". A portfolio chosen by either is only as good as the covariance window and
the assumptions behind it, and a maximum-Sharpe weight that flips on a third of a point is telling you about the
assumptions, not about the funds.
