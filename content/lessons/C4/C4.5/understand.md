# Modern Portfolio Theory and the efficient frontier

The firm's five model portfolios are built from four dollar funds: world equities (MWEI), an active equity fund
(HAEF), government bonds (SGBE) and gold (KGLD). Naledi wants to see where each model sits against the best trade-off
between risk and return the four funds allow, and then how far that "best" moves when its inputs are nudged. The
second question turns out to matter more than the first.

Inputs follow C4's definitions sheet. From the daily NAV returns of 2 November 2023 to 30 October 2026 (782 returns,
net of fund charges): $\boldsymbol\mu$, the mean daily return $\times 252$; $\boldsymbol\Sigma$, the sample covariance
$\times 252$; and $r_f = 4.53\%$, the mean of the USD 3M yield over the same days.

| Fund | $\hat\mu$ | $\hat\sigma$ |
|---|---|---|
| MWEI | 5.41% | 16.6% |
| HAEF | 5.00% | 17.9% |
| SGBE | 5.38% | 4.4% |
| KGLD | $-0.77\%$ | 14.8% |

## The frontier in closed form

Markowitz's question: among fully invested portfolios ($\mathbf{1}^\top\mathbf{w} = 1$) with expected return $m$, which
has the smallest variance $\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$? With short positions allowed, the answer
has a closed form (it comes from Lagrange multipliers, which C5 develops). Write

$$
A = \mathbf{1}^\top\boldsymbol\Sigma^{-1}\mathbf{1}, \quad B = \mathbf{1}^\top\boldsymbol\Sigma^{-1}\boldsymbol\mu, \quad C = \boldsymbol\mu^\top\boldsymbol\Sigma^{-1}\boldsymbol\mu, \quad D = AC - B^2
$$

Then the frontier is $\sigma^2(m) = (Am^2 - 2Bm + C)/D$, a hyperbola in the $(\sigma, m)$ plane, with weights
$\boldsymbol\Sigma^{-1}(\lambda\mathbf{1} + \gamma\boldsymbol\mu)$, $\lambda = (C - Bm)/D$, $\gamma = (Am - B)/D$. Its leftmost
point is the **global minimum-variance** portfolio, $\mathbf{w}_{\text{GMV}} = \boldsymbol\Sigma^{-1}\mathbf{1}/A$, with return
$B/A$. The **efficient frontier** is the upper half, $m \ge B/A$: below it, the same risk buys more return.

```python
x = np.linalg.solve(cov, np.ones(len(cov)))      # Sigma^-1 1, without forming the inverse (B1.3)
w_gmv = x / x.sum()
```

Here the GMV portfolio is 13.5% MWEI, 0.9% HAEF, 79.8% SGBE and 5.8% KGLD, with an expected return of 5.03% at 3.3%
volatility.

## The risk-free asset and the capital market line

Add cash at $r_f$. Every mix of cash and one risky portfolio lies on a straight line from $(0, r_f)$; the steepest
such line touches the frontier at the **tangency** portfolio,

$$
\mathbf{w}_T = \frac{\boldsymbol\Sigma^{-1}(\boldsymbol\mu - r_f\mathbf{1})}{\mathbf{1}^\top\boldsymbol\Sigma^{-1}(\boldsymbol\mu - r_f\mathbf{1})}
$$

and that line, $\mathbb{E}[r] = r_f + S_T\,\sigma$, is the **capital market line**, with slope
$S_T = \sqrt{(\boldsymbol\mu - r_f\mathbf{1})^\top\boldsymbol\Sigma^{-1}(\boldsymbol\mu - r_f\mathbf{1})}$, the highest Sharpe
ratio available. The formula has a condition hidden in it: the tangency is on the efficient half only when the GMV
return $B/A$ is above $r_f$. If it is not, the denominator is negative, and the "tangency" weights describe the worst
portfolio, not the best. Check before you report.

On these inputs, $B/A = 5.03\% > 4.53\%$, and the tangency portfolio is 66% MWEI, $-48\%$ HAEF, 136% SGBE and $-54\%$
KGLD: an expected 8.9% at 9.9% volatility, Sharpe ratio 0.44. It is short an equity fund to buy more of an almost
identical one, because MWEI and HAEF correlate at 0.973 and the optimiser treats their 0.4-point difference in
average return as information. B1.3's warning applies: $\boldsymbol\Sigma$'s condition number is 75; add MWEF, which
tracks the same index as MWEI, and it becomes 23,736, and the tangency weights become $\pm 65$.

## Where the models sit

| Model | $\mathbf{w}^\top\boldsymbol\mu$ | Volatility | Frontier volatility at that return |
|---|---|---|---|
| cautious | 4.78% | 4.5% | 3.4% |
| income | 5.09% | 5.9% | 3.3% |
| balanced | 4.78% | 8.4% | 3.4% |
| growth | 5.10% | 13.8% | 3.3% |
| flagship | 4.72% | 8.6% | 3.4% |

Read literally, every model is inefficient and the firm should hold four-fifths of everything in government bonds.
That is not a recommendation. It is what three years in which bonds and equities happened to earn the same return
say, fed to a machine that believes them.

## Estimation error: why optimised portfolios disappoint

B4.3 gave the standard error of an annualised mean: volatility over the square root of the years. Over 3.1 years that
is 9.4 points for MWEI and 2.5 points for SGBE. A nudge of one standard error is therefore the uncertainty the data
already admits, and it moves everything:

- MWEI's return one standard error higher: the tangency holds 423% MWEI and $-374\%$ HAEF.
- SGBE's return one standard error lower: the GMV return falls to 3.03%, below $r_f$, and **there is no tangency
  portfolio at all**.

A block bootstrap of the 782 days (B4.9, 21-day blocks) finds a tangency portfolio in only 60% of resamples, with
SGBE's weight anywhere from 0.16 to 3.64 (5th to 95th percentile). The optimiser is not wrong; it is precise about
inputs that are not. It loads on whichever means happen to be high and covariances happen to be low, which are
exactly the estimates most likely to be errors, and so its portfolios disappoint out of sample.

## Constraints

Real mandates forbid short positions and cap any one holding. Then there is no closed form, but the problem is still
a quadratic programme: minimise $\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$ subject to $\mathbf{1}^\top\mathbf{w} = 1$,
$\boldsymbol\mu^\top\mathbf{w} = m$, $0 \le w_i \le c$. cvxpy states it almost as written (`scipy.optimize.minimize` with
`method="SLSQP"` and tight tolerances also works):

```python
import cvxpy as cp
w = cp.Variable(len(mu))
constraints = [cp.sum(w) == 1, mu @ w == m, w >= 0, w <= cap]
cp.Problem(cp.Minimize(cp.quad_form(w, cov)), constraints).solve()
weights = w.value
```

Its optimum satisfies the
KKT conditions: every holding strictly inside its bounds has the same value of $(\boldsymbol\Sigma\mathbf{w})_i - \gamma\mu_i$,
a holding at zero has a value at least as high, and one at the cap a value at least as low. With no shorting and a
60% cap, the minimum-variance portfolio becomes 22% MWEI, 60% SGBE and 18% KGLD, at 4.1% volatility. Constraints
are not only rules: they stop the optimiser from betting heavily on its own estimation errors.

## The caveat

A frontier drawn from three years of returns is a description of three years. Its shape depends on means that are
estimated with errors larger than the differences between them. Use it to see trade-offs and to compare portfolios on
the same inputs, never to read off "the optimal portfolio" as if it were known.
