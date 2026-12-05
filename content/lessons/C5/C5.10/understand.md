# Multi-objective optimisation

Camille Laurent is preparing a family meeting. The parents need dependable income, the grandchildren's trust wants
growth, the family dislikes tax and the advisers do not want the named stress loss to exceed 15%. Those are four
objectives, but "equally important" is not a solution. Multi-objective optimisation makes the alternatives visible:
which plans are impossible or dominated, which are efficient, and which preference produces each one.

## Pareto efficiency

Write portfolio outcomes as numbers where **more is better** for return and income, and **less is better** for
volatility, scenario loss and one-off cost. Portfolio $A$ **dominates** $B$ when $A$ is at least as good on every
objective and strictly better on at least one. A portfolio is **Pareto efficient** if no feasible portfolio dominates
it.

The Pareto front is a menu, not a ranking. If one point gives more income and more growth, the inferior point can be
discarded. If a point gives more growth but more risk, both can remain: the remaining choice depends on the family's
preferences.

In a simple two-objective portfolio problem, C4.5's efficient frontier is the Pareto front between expected return and
variance under the stated investment universe and constraints. A mean-variance point on the lower branch is
dominated because the same or more expected return is available with less variance.

## Scalarising the objectives

An optimiser normally takes one objective. **Scalarisation** combines several objectives into one score. For expected
return $\boldsymbol\mu^\top\mathbf w$, income $\mathbf y^\top\mathbf w$ and variance
$V=\mathbf w^\top\boldsymbol\Sigma\mathbf w$, a simple scalarisation is

$$
\max_{\mathbf w\in\mathcal W}\quad
\alpha_g\boldsymbol\mu^\top\mathbf w+\alpha_y\mathbf y^\top\mathbf w-\frac{\delta}{2}V,
$$

where $\mathcal W$ is the feasible mandate, $\alpha_g+\alpha_y=1$ and $\delta>0$ is C5's risk-aversion parameter. It
has units of one over annual return, so the risk term is a return after multiplication. Varying the weights and
$\delta$ traces efficient choices. The preference is visible and can be changed by the family; it is not estimated
from the data.

Different units require care. A 1% change in income, a 1% change in one-off tax and a 1% change in variance are not
comparable raw numbers. Here income and expected return are annual decimals, $\delta$ prices variance in annual-return
units, and C5.7's one-off trading cost is divided by the holding horizon:

$$
\frac{1}{H}\sum_i c_i|w_i-w_i^0|.
$$

If the client wants income of at least 2.5%, that is a **hard constraint**, not merely a positive scalar weight. A
weight can trade income away for enough growth; a floor cannot.

```python
score = (growth_weight * mu @ w
         + income_weight * income @ w
         - delta / 2 * w @ covariance @ w
         - float(cost @ np.abs(w - current)) / horizon)
```

## The inputs are uncertain

C5.6 treated expected-return uncertainty with an uncertainty set. In a box set of radius $\kappa$,
$|\mu_i-\hat\mu_i|\le\kappa s_i$, long-only weights face the lower endpoint in every asset:

$$
(\hat{\boldsymbol\mu}-\kappa\mathbf s)^\top\mathbf w.
$$

The scalarised plan can therefore use a robust growth term, replacing $\boldsymbol\mu$ with
$\hat{\boldsymbol\mu}-\kappa\mathbf s$. That is useful, but it is not a conservative market forecast. It says only
what happens if every expected return lies at the adverse edge of this particular box.

Covariances still come from a historical window. Expected returns and standard errors are still assumptions or
noisy estimates. A robust weight is no more a forecast than an ordinary mean-variance weight.

## A mandate turns goals into feasible choices

The fully invested budget, long-only rule and C5.4's position or sector caps are constraints. Income can be a floor,
and a tax budget can be a hard maximum. Named stress outcomes can be linear rows: if scenario $j$ has holding
returns $\mathbf r_j$, a 15% scenario-loss ceiling is

$$
\mathbf r_j^\top\mathbf w\ge -0.15
$$

for every scenario. This is a clear modelled limit, but it does **not** guarantee that a future sequence of returns
will never cause a drawdown of more than 15%. The scenarios omit shocks the firm did not list, and a constraint
using incorrect covariance or scenario returns can still be precisely wrong.

## Goals-based allocation

A family's goals are not one homogeneous account. The parents' income target, the trust's growth horizon and a house
purchase reserve differ in amount, risk and timing. A goals-based plan either gives each goal its own sleeve, or
states a scalarised aggregate with explicit hard constraints for the shared portfolio. In this lesson the family uses
one common portfolio for simplicity, but the decisions still name the income floor, stress ceiling, holding cap,
tax horizon and preference weights.

The plan's output should therefore report:

| Item | Question answered |
|---|---|
| weights | which assets fund the goals and remain inside the mandate |
| robust expected return | what the uncertainty haircuts leave |
| income | which annual cash yield the plan allocates |
| volatility | how much annualised covariance risk the inputs imply |
| trade cost | what one-off spread and tax estimate pays for the move |
| worst named scenario | how close the plan is to its modelled loss ceiling |

Those measures can conflict. A portfolio with low computed volatility can still breach an income floor or cost too
much to reach; a high-scoring point may sit on a position cap. The optimiser reports the compromise, but the client
decides whether that compromise serves the goals.

## The caveat

A Pareto front describes the model and its inputs. It cannot prove that a future return will be higher, that an
uncertainty set contains the truth or that a 15% scenario ceiling is a worst case. Scalar weights encode judgement.
Tax is simplified, transaction costs may rise and covariance regimes can change. The client-facing result is a
transparent set of choices, each with an assumptions statement, not a promise from the optimiser.
