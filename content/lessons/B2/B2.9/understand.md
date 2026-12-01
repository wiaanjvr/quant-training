# Constrained optimisation

The Goldfarb Family Office's mandate for its US equity sleeve has three rules: fully invested, no short
positions, and no more than 10% in any one holding. Naledi builds the sleeve as the lowest-volatility portfolio
the rules allow, and the family's trustees have asked her what the third rule is costing them. Answering needs
an optimum found *subject to constraints*, and the numbers that measure each constraint's price: the
**multipliers**.

## One equality constraint: Lagrange

To minimise $f(\mathbf{x})$ subject to $g(\mathbf{x}) = c$, picture the constraint as a surface you must stay on.
At the best point on it, $f$ cannot be lowered by moving along the surface, so its gradient points straight out
of it, parallel to $\nabla g$:

$$
\nabla f(\mathbf{x}^*) = \lambda\, \nabla g(\mathbf{x}^*), \qquad g(\mathbf{x}^*) = c
$$

The number $\lambda$ is the **Lagrange multiplier**. Equivalently, the point is stationary for the
**Lagrangian** $L(\mathbf{x}, \lambda) = f(\mathbf{x}) - \lambda\,\big(g(\mathbf{x}) - c\big)$ in every variable.

For the minimum-variance portfolio, $f = \mathbf{w}^\top \boldsymbol{\Sigma}\,\mathbf{w}$ with gradient $2\boldsymbol{\Sigma}\mathbf{w}$ (B2.8), and
the budget is $g = \sum_i w_i = 1$ with gradient $(1, \ldots, 1)$. The conditions say that **every holding has the
same marginal variance**, $2(\boldsymbol{\Sigma}\mathbf{w})_i = \lambda$. With two assets, volatilities $\sigma_1, \sigma_2$
and covariance $\sigma_{12} = \rho\,\sigma_1\sigma_2$, they solve by hand:

$$
w_1 = \frac{\sigma_2^2 - \sigma_{12}}{\sigma_1^2 + \sigma_2^2 - 2\sigma_{12}}, \qquad w_2 = 1 - w_1, \qquad
\sigma^2_{\min} = \frac{\sigma_1^2 \sigma_2^2 - \sigma_{12}^2}{\sigma_1^2 + \sigma_2^2 - 2\sigma_{12}}, \qquad \lambda = 2\sigma^2_{\min}
$$

Nothing stops $w_1$ from exceeding 1: with $\sigma_1 = 0.10$, $\sigma_2 = 0.20$ and $\rho = 0.9$, the formula sells the
riskier asset short. Lagrange knows only the constraints you give it.

With more assets the conditions are a linear system. Stack the stationarity equations and the budget:

$$
\begin{bmatrix} 2\boldsymbol{\Sigma} & -\mathbf{1} \\ \mathbf{1}^\top & 0 \end{bmatrix}
\begin{bmatrix} \mathbf{w} \\ \lambda \end{bmatrix} = \begin{bmatrix} \mathbf{0} \\ 1 \end{bmatrix}
$$

where $\mathbf{1}$ is a column of ones. Build the matrix with NumPy and solve it with `np.linalg.solve`. A second
equality, such as an expected return of exactly $t$ with $\sum_i \mu_i w_i = t$, adds a second multiplier $\gamma$, a
column $-\boldsymbol{\mu}$ and a row $\boldsymbol{\mu}^\top$.

## The multiplier means something

Let $V^*(c)$ be the minimum value as a function of the constraint's level. Then

$$
\frac{dV^*}{dc} = \lambda
$$

The multiplier is the **shadow price** of the constraint: how much the optimum changes per unit of loosening it.
For a return target $t$, $\gamma = dV^*/dt$ is the extra variance each unit of required return costs, the slope of
the efficient frontier. You can check it numerically: re-solve at $t + h$ and $t - h$ and take a central difference
(B2.2).

## Inequality constraints: the KKT conditions

The mandate's other rules are inequalities: $0 \le w_i \le u$ with $u = 0.10$. An inequality either **binds** (the
optimum sits on it) or is **slack** (it does not matter). The **Karush-Kuhn-Tucker (KKT) conditions** say what an
optimum looks like. Each inequality gets a multiplier $\mu_j \ge 0$, and the multiplier is zero unless the
constraint binds (**complementary slackness**). For minimum variance with a budget and bounds:

| At the optimum | Marginal variance $2(\boldsymbol{\Sigma}\mathbf{w})_i$ | Multiplier |
|---|---|---|
| $0 < w_i < u$: free | equals $\lambda$ | none |
| $w_i = u$: capped | at most $\lambda$: the holding would like more | $\mu_i = \lambda - 2(\boldsymbol{\Sigma}\mathbf{w})_i \ge 0$ |
| $w_i = 0$: excluded | at least $\lambda$: it would raise risk | $\eta_i = 2(\boldsymbol{\Sigma}\mathbf{w})_i - \lambda \ge 0$ |

The cap's multiplier is its price: raising holding $i$'s cap by a small $\delta$ lowers the minimum variance by about
$\mu_i\,\delta$. Raising every cap together by $\delta$ lowers it by about $\delta \sum_i \mu_i$.

Variance is convex and every one of these constraints defines a convex set (B2.8), so a point that satisfies the
KKT conditions is the **global** optimum, not merely a local one.

## Constrained solvers

`scipy.optimize.minimize` with `method="SLSQP"` handles bounds and constraints:

```python
from scipy.optimize import minimize

n = len(cov)
res = minimize(lambda w: w @ cov @ w, np.full(n, 1 / n), jac=lambda w: 2 * cov @ w, method="SLSQP",
               bounds=[(0.0, 0.10)] * n,
               constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)}],
               options={"ftol": 1e-12, "maxiter": 500})
```

An `"ineq"` constraint means `fun(w) >= 0`. The default `ftol` stops early, at weights accurate to only two or
three decimals, so tighten it. In this version of SciPy, SLSQP does not report multipliers, so recover them from
the KKT conditions. Classify each weight as free, capped or excluded, with a small tolerance; $\lambda$ is the
marginal variance of the free holdings; the table gives the rest.

A solver's weights carry its stopping error. To **polish** them, keep the classification it found, fix the
capped and excluded weights at their bounds, and solve the equality-constrained system above for the free weights
and $\lambda$ exactly. Then check every sign in the table. If one fails, the classification was wrong.

## The caveat

A shadow price is local: it holds while the same constraints bind, and a large change in a cap moves the
optimum to a different set of binding constraints. The covariance matrix is an estimate from three years of
data. A cap that "costs" about 1.7 points of volatility on that estimate also protects the family against the
estimate being wrong, which no multiplier measures.
