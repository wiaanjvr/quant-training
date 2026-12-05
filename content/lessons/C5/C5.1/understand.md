# Mean-variance optimisation

C4.5 drew the frontier and placed the five model portfolios on it. Naledi now has a client, the Haddad Family, who
will accept **8% volatility a year and no more**, and she wants the actual weights: four USD funds, no short
positions, no fund above 60% (the firm's mandate), base currency USD.

C4.5 also showed why three years of average returns cannot be the inputs: their standard errors (2.5 to 10 points a
year) are larger than the differences between the funds. The firm therefore uses the investment committee's
**capital market assumptions**, forward-looking returns built from today's yields and stated premia, paired with the
three-year covariance matrix (C4 section 4). They are assumptions, not estimates, and every result below depends on
them.

| Fund | Expected return | Built from (as of 2026-10-30, net of the fund's charge) |
|---|---|---|
| MWEI | 8.18% | 3M cash yield 3.30% + equity risk premium 5% |
| HAEF | 7.15% | cash + 1.05 × 5% (beta from C4.7, no alpha) |
| SGBE | 3.84% | its benchmark's 5 to 10 year yield |
| KGLD | 2.34% | US inflation (gold holds its real value) |

## One frontier, three questions

There are three ways to ask for a point on the frontier, and they give the same portfolios:

| Problem | Objective | Constraint |
|---|---|---|
| target return | minimise $\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$ | $\boldsymbol\mu^\top\mathbf{w} = m$ |
| target volatility | maximise $\boldsymbol\mu^\top\mathbf{w}$ | $\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w} \le \bar\sigma^2$ |
| risk aversion | maximise $U = \boldsymbol\mu^\top\mathbf{w} - \tfrac{\delta}{2}\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$ | none beyond the mandate |

All three add the mandate: $\mathbf{1}^\top\mathbf{w} = 1$ and, here, $0 \le w_i \le 0.6$. The Haddads' request is the
second: a **ceiling** on volatility, not an equality. A ceiling is a convex constraint (the set of portfolios with
variance at most $\bar\sigma^2$ is an ellipsoid); "exactly 8%" is the ellipsoid's surface, which is not convex, and a
client never needs it: if the most rewarding allowed portfolio were calmer than 8%, they would want it.

## Risk aversion and its units

$U$ is a **certainty-equivalent return**: the expected return less a charge for variance. $\mu$ is a return and
variance a squared return, so $\delta$ has units of one over return. With $\delta = 4$ a portfolio with 10% volatility
pays $\tfrac{4}{2} \times 0.10^2 = 0.02$, two points of return, for its risk. Small $\delta$ chases return; large $\delta$
approaches the minimum-variance portfolio.

With only the budget constraint the optimum has a closed form, by B2.9's Lagrange method. The gradient of $U$ is
$\boldsymbol\mu - \delta\boldsymbol\Sigma\mathbf{w}$, and at the optimum it is the same number $\eta$ for every asset:

$$
\begin{bmatrix} \delta\boldsymbol\Sigma & \mathbf{1} \\ \mathbf{1}^\top & 0 \end{bmatrix}
\begin{bmatrix} \mathbf{w} \\ \eta \end{bmatrix} =
\begin{bmatrix} \boldsymbol\mu \\ 1 \end{bmatrix}
$$

Its solution is $\mathbf{w}(\delta) = \mathbf{w}_{\text{GMV}} + \frac{1}{\delta}\boldsymbol\Sigma^{-1}\big(\boldsymbol\mu - \tfrac{B}{A}\mathbf{1}\big)$,
with C4.5's $A$ and $B$: the minimum-variance portfolio plus a self-financing bet scaled by $1/\delta$. Its expected
return is $m(\delta) = B/A + D/(A\delta)$, so every $\delta > 0$ is a point on the efficient half, and
$\delta = D / \big(A\,(m - B/A)\big)$ recovers the risk aversion of a frontier return $m$. Here $B/A = 4.37\%$.

Without the mandate the answer is unusable: at $\delta = 4$ it holds 231% MWEI and $-178\%$ HAEF, because the two
funds track almost the same market (correlation 0.973) and the assumptions price HAEF a point lower. With the mandate,
$\delta = 4$ gives 44.6% MWEI and 55.4% SGBE: an expected 5.78% at 6.66% volatility.

## Quadratic programmes

The risk-aversion problem with bounds is a **quadratic programme**:

$$
\min_{\mathbf{x}}\ \tfrac12\mathbf{x}^\top\mathbf{P}\mathbf{x} + \mathbf{q}^\top\mathbf{x} \quad \text{s.t.} \quad \mathbf{G}\mathbf{x} \le \mathbf{h},\ \ \mathbf{A}\mathbf{x} = \mathbf{b}
$$

with $\mathbf{P} = \delta\boldsymbol\Sigma$, $\mathbf{q} = -\boldsymbol\mu$, $\mathbf{A} = \mathbf{1}^\top$, $\mathbf{b} = 1$, and
the bounds stacked in $\mathbf{G}$ and $\mathbf{h}$. Because $\boldsymbol\Sigma$ is positive definite, it is convex: any
point satisfying the KKT conditions (B2.9) is the global optimum. cvxpy writes it almost as the table does, and
handles the volatility ceiling too:

```python
import cvxpy as cp
w = cp.Variable(len(mu))
mandate = [cp.sum(w) == 1, w >= 0, w <= 0.6]
cp.Problem(cp.Maximize(mu @ w - delta / 2 * cp.quad_form(w, cov)), mandate).solve()
ceiling = cp.quad_form(w, cov) <= 0.08 ** 2
cp.Problem(cp.Maximize(mu @ w), mandate + [ceiling]).solve()
```

`scipy.optimize.minimize` with SLSQP also works, with `ftol` tightened (B2.9). Whichever you use, check the answer:
the constraints hold to about 1e-6, and the KKT conditions hold.

## The ceiling's price is a risk aversion

At the Haddads' optimum the ceiling binds. Write its multiplier $\kappa$: the stationarity condition is
$\boldsymbol\mu - 2\kappa\boldsymbol\Sigma\mathbf{w} = \eta\mathbf{1}$ on the funds strictly inside their bounds, the
same condition as the utility problem with $\delta = 2\kappa$. The client's ceiling **is** a risk aversion, and
$\kappa = dm^*/d\bar\sigma^2$, so each extra point of volatility buys about $\delta\bar\sigma \times 0.01$ of return.

On the committee's assumptions the answer is 52.6% MWEI and 47.4% SGBE: an expected 6.13% at exactly 8%, with
$\delta = 3.16$, and about 0.25 points of expected return for each extra point of volatility (6.38% at 9%, 5.87% at
7%). HAEF gets nothing because it is a dearer copy of MWEI; KGLD gets nothing at this risk level because its assumed
return is low, though it enters at higher $\delta$. Below 4.08% no portfolio meets the mandate at all.

## The caveat

The weights are only as good as the inputs. Move MWEI's assumption by a point and the split moves with it; HAEF would
take MWEI's place if it were assumed to earn an alpha it has never shown to be there (C4.7: $-0.6\%$ a year with a
standard error of 2.3). The ceiling is the part of this answer the client controls; the 6.13% is the committee's view
of the future, not a promise.
