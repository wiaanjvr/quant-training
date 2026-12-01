# Convexity

Naledi ran the same allocation search twice, from different starting weights, and got two different "optimal"
portfolios. Either the search is broken, or the problem has more than one answer, or it has none. Which of those
is true depends on one property of the problem: **convexity**.

## Convex sets

A set of portfolios is **convex** if the straight line between any two of its members stays inside it: for $0 \le \theta \le 1$,
$\theta \mathbf{w} + (1 - \theta)\mathbf{v}$ is in the set whenever $\mathbf{w}$ and $\mathbf{v}$ are. Mixing two
allowed portfolios gives an allowed portfolio.

| Constraint | Convex? |
|---|---|
| fully invested, $\sum_i w_i = 1$ | yes |
| no short positions, $w_i \ge 0$; at most 10% in each holding | yes |
| volatility at most 12% a year | yes, because volatility is a convex function of the weights |
| at most five holdings | no: two five-stock portfolios can mix into a ten-stock one |
| each holding either 0 or at least 2% | no: halfway between 0% and 2% is 1% |

## Convex functions

A function is **convex** if every chord lies on or above its graph:

$$
f\big(\theta \mathbf{x} + (1 - \theta)\mathbf{y}\big) \le \theta f(\mathbf{x}) + (1 - \theta) f(\mathbf{y}), \qquad 0 \le \theta \le 1
$$

It is **concave** if $-f$ is convex, so its chords lie below. $x^2$, $e^x$ and $-\ln x$ are convex; $\ln x$ and
$\sqrt{x}$ are concave; a straight line is both.

**Testing convexity.** In one variable, a twice-differentiable $f$ is convex on an interval exactly when
$f''(x) \ge 0$ throughout it (B2.3 called such a curve convex). In several variables the test is the Hessian:
$f$ is convex where $\mathbf{H}$ is **positive semi-definite**, meaning $\mathbf{d}^\top \mathbf{H}\, \mathbf{d} \ge 0$
in every direction $\mathbf{d}$, which is the same as every eigenvalue being at least zero (`np.linalg.eigvalsh`,
B2.6). For a quadratic the Hessian is constant, so one check settles it everywhere. A numerical test that tries
random chords can disprove convexity by finding a chord below the graph. It can never prove convexity, only fail
to find a counterexample.

## Why convexity settles the argument

For a convex differentiable $f$, the tangent plane at any point lies below the graph:

$$
f(\mathbf{y}) \ge f(\mathbf{x}) + \nabla f(\mathbf{x}) \cdot (\mathbf{y} - \mathbf{x})
$$

At a point where $\nabla f = \mathbf{0}$, this says $f(\mathbf{y}) \ge f(\mathbf{x})$ for every $\mathbf{y}$. So for a convex
function, **every stationary point is a global minimum**, and every local minimum is a global one. The
optimiser's starting point cannot matter. If $\mathbf{H}$ is positive definite (every eigenvalue strictly
positive) the minimum is unique. If some eigenvalue is zero, the function is flat along that direction, and a
whole line of portfolios shares the same best value. Two runs can then stop at different points that are equally
right. For a concave function, to be maximised, everything holds with the signs reversed.

Without convexity none of this holds. A point with zero gradient can be a saddle (B2.6), and a search can stop at
it, or wander off to ever larger positions, depending on where it started.

## Portfolio variance

With weights $\mathbf{w}$ and covariance matrix $\boldsymbol{\Sigma}$ of returns, the portfolio's variance is

$$
\sigma_p^2(\mathbf{w}) = \mathbf{w}^\top \boldsymbol{\Sigma}\, \mathbf{w} = \sum_i \sum_j w_i w_j \Sigma_{ij}
$$

in NumPy `w @ cov @ w`, and its Hessian is $2\boldsymbol{\Sigma}$. A covariance matrix estimated from one common
sample of returns is always positive semi-definite, because $\mathbf{d}^\top \boldsymbol{\Sigma}\,\mathbf{d}$ is the sample
variance of the portfolio $\mathbf{d}$, and no variance is negative. So portfolio variance is convex, and the
utility that Naledi's search maximises,

$$
U(\mathbf{w}) = \mathbf{w}^\top \mathbf{m} - \frac{\lambda}{2}\, \mathbf{w}^\top \boldsymbol{\Sigma}\, \mathbf{w}
$$

(expected excess returns $\mathbf{m}$, risk aversion $\lambda$, the rest in cash), is concave. Its gradient is
$\mathbf{m} - \lambda \boldsymbol{\Sigma} \mathbf{w}$. If $\boldsymbol{\Sigma}$ is positive definite, the unique maximum
solves $\boldsymbol{\Sigma}\mathbf{w} = \mathbf{m}/\lambda$, which `np.linalg.solve(cov, m / lam)` returns.

Matrices **stitched** together from pairs estimated over different periods carry no such guarantee. One
correlation from a crisis, another from a calm decade, and the matrix can have a negative eigenvalue: a
"portfolio", its eigenvector, with negative variance. Then $U$ is not concave, its stationary point is a saddle,
and along that eigenvector $U$ rises without limit. A search can stop at the saddle or run off along that
direction; neither result is an optimum, because none exists.

## Jensen's inequality and volatility drag

Convexity also compares averages. For a convex $f$, weights $\theta_i \ge 0$ adding up to one, and points $x_i$,
**Jensen's inequality** says

$$
f\Big(\sum_i \theta_i x_i\Big) \le \sum_i \theta_i f(x_i)
$$

with the inequality reversed for a concave $f$. Take $f = \ln(1 + r)$, which is concave, and a fund's yearly
returns $r_t$. The average log return, the growth rate that actually compounds your money (B2.1), is at most
the log of the average return. A fund that makes +50% and then -50% has an average return of 0 and a compound
growth of $\sqrt{1.5 \times 0.5} - 1 = -13.4\%$ a year.

The gap is **volatility drag**. Second-order Taylor (B2.3), $\ln(1 + r) \approx r - r^2/2$, gives

$$
\text{growth} \approx \bar{r} - \tfrac{1}{2}\sigma^2
$$

Variance itself costs compound growth.

## The caveat

Convexity is a property of the model, not of the market. A convex problem built on a wrong covariance matrix
converges reliably to the wrong portfolio. And volatility drag measured on a past sample describes that sample's
path; it is not a forecast of the next one.
