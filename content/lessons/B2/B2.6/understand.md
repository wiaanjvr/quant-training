# Optimisation: finding the best

The Abiodun family pay school fees for two children over the next eight years and want to retire in twenty.
They asked Camille for "the savings rate that gives us the best chance of doing both". Before anyone can
compute that rate, someone has to say what "best" means, as a number.

## From a goal to an objective

An optimisation problem has three parts: the **decision variables** you choose (here the savings rate $s$, a
decimal share of income), the **objective** you make as large or as small as possible, and the **domain** of
choices that are allowed ($0 \le s \le s_{\max}$).

Research's planning simulations give the chance that both goals are funded, as a function of $s$. It is
close to a logistic curve:

$$
p(s) = \frac{1}{1 + e^{-(s - s_{50})/w}}
$$

where $s_{50}$ is the rate that gives an even chance and $w$ sets how steeply the chance rises around it.

"Maximise the chance" is not a usable objective: $p$ rises with $s$, so its best rate is to save everything
the domain allows. Saving costs the family something, today's spending, and the objective must weigh that
cost in the same units as the benefit. One honest way is a trade-off $\lambda$: an extra unit of savings rate is worth having
only if it raises the chance by at least $\lambda$ units. With $\lambda = 2$, one more percentage point of
income saved must buy two percentage points of chance. The objective to maximise is

$$
U(s) = p(s) - \lambda s
$$

Writing $\lambda$ down is the hard part, and it belongs to the family, not to the analyst.

## One variable: first- and second-order conditions

At an interior maximum or minimum of a smooth $f$, the tangent is flat. This is the **first-order condition**:

$$
f'(x^*) = 0
$$

A point where it holds is a **stationary point**. The **second-order condition** says which kind it is:

| At a stationary point | Then |
|---|---|
| $f''(x^*) > 0$ | a local minimum: the curve bends up |
| $f''(x^*) < 0$ | a local maximum: the curve bends down |
| $f''(x^*) = 0$ | inconclusive: $x^3$ and $x^4$ both have $f'' = 0$ at 0 |

An extremum needs $f'$ to change sign as $x$ passes $x^*$. For $x^3$ the derivative $3x^2$ touches zero and
rises again, so 0 is neither a minimum nor a maximum. Finding stationary points numerically therefore means
scanning for sign changes of $f'$ and refining each with `brentq` (A3.11).

For the logistic curve, the chain rule (B2.3) gives $p'(s) = p(1 - p)/w$ and
$p''(s) = p(1 - p)(1 - 2p)/w^2$, so

$$
U'(s) = \frac{p(1 - p)}{w} - \lambda
$$

$p(1-p)$ peaks at $1/4$ when $p = 1/2$. If $\lambda w < 1/4$, $U'$ is zero at two rates, where
$p(1 - p) = \lambda w$: a local minimum below $s_{50}$ (where $p < 1/2$, so $U'' > 0$) and a local maximum above it.
If $\lambda w > 1/4$, $U$ falls everywhere.

## Boundaries and the global optimum

A **local** optimum is the best point in its neighbourhood; the **global** optimum is the best over the whole
domain. On a closed interval $[a, b]$ the global optimum of a smooth function is at a stationary point or at
an end, so the candidates are the stationary points and both endpoints. Compare their values.

For $s_{50} = 0.15$, $w = 0.03$ and $\lambda = 2$, the local maximum is $s = 0.2304$ with $U = 0.475$, well above
$U(0) = 0.007$. With $\lambda = 4.5$ the local maximum still exists, at $s = 0.1996$, but $U$ there is $-0.059$:
the best choice on $[0, s_{\max}]$ is the endpoint $s = 0$. Saving a little buys almost no chance, and the
local minimum in between is the worst plan of all.

## Several variables

With several decision variables $\mathbf{x}$, the first-order condition is that every partial derivative is
zero: $\nabla f(\mathbf{x}^*) = \mathbf{0}$. The second-order condition uses the Hessian $\mathbf{H}$ (B2.5).
Along a direction $\mathbf{d}$ the curvature is $\mathbf{d}^\top \mathbf{H}\,\mathbf{d} = \sum_i \sum_j H_{ij} d_i d_j$.
A symmetric matrix has real **eigenvalues**, and the smallest and largest are the smallest and largest curvature
over all unit directions. `np.linalg.eigvalsh(H)` returns them in increasing order.

| Eigenvalues of $\mathbf{H}$ at $\mathbf{x}^*$ | Stationary point |
|---|---|
| all positive | local minimum |
| all negative | local maximum |
| some positive, some negative | **saddle**: up in one direction, down in another |
| some zero, the rest of one sign | inconclusive |

For a $2 \times 2$ Hessian the determinant $H_{11}H_{22} - H_{12}^2$ is the product of the two eigenvalues: if
it is negative the point is a saddle; if it is positive, the sign of $H_{11}$ says minimum or maximum. The
function $f = x^2 - y^2$ has $\nabla f = (2x, -2y)$, zero at the origin, and Hessian with eigenvalues $2$ and $-2$:
a saddle. A gradient of zero is necessary for an optimum, never sufficient.

## Local optimisers and scipy

`scipy.optimize.minimize` walks downhill from a starting point `x0` until the gradient is nearly zero:

```python
from scipy.optimize import minimize

res = minimize(lambda x: (x[0] - 3) ** 2 + 2 * (x[1] + 1) ** 2, x0=[0.0, 0.0])
res.x, res.fun, res.success, res.jac     # the point, its value, whether it stopped normally, the gradient there
```

To maximise, minimise $-f$. Passing the exact gradient as `jac=` makes it faster and more accurate. It finds
a **local** minimum: the bottom of whichever valley `x0` sits in, or a point where it gave up. Start it
elsewhere and it may find another, so a professional checks its answer:
- is the gradient at `res.x` close to zero?
- does the Hessian there have the right signs?
- is the value at least as good as every other candidate, including the edges of the domain?

`minimize` knows nothing about the domain unless told. Asked to maximise $U(s)$ without bounds, it
can wander to negative savings rates, where $-\lambda s$ grows without limit.

Different optimisers, and different starting points, stop at slightly different places. Compare their values
and their optimality conditions, not their tenth decimal place.

## The caveat

An optimiser finds the best answer to the question you wrote down. Here, $p(s)$ is research's model and
$\lambda$ is the family's judgement. Change either and the "best" rate moves, sometimes from the middle of the range
to its end. Near a maximum the objective is flat, so rates a little either side are almost as good. Report the
optimum together with how much it depends on what was assumed.
