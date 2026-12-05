# Briefing: the portfolio optimiser

**From:** Naledi Dube, Portfolio Manager  
**For:** the Quant Lab  
**Purpose:** targets and trades for families, with the rules, costs, assumptions and conflicts visible

## The decision the firm cannot make by spreadsheet

The Ashcombe family is moving a legacy portfolio worth several hundred thousand US dollars into Vale & Harrow's
mandate process. Its holdings include two companies that the family has excluded, several tax lots with very
different bases, and assets in USD, GBP and EUR already translated into the portfolio's USD base currency. The
family has hard limits on positions, sectors, vendor factor beta and currency exposure. The investment committee
has supplied four relative views.

The firm already knows how to solve a single mean-variance problem. The capstone adds the engineering discipline
around it: a mandate that can be read and audited, several methods rather than one unexplained optimum, a refusal
when rules conflict, evidence of sensitivity to input error, a lot-level transition and a report an adviser can
stand behind.

All weights in this capstone are decimals of portfolio value. Expected returns and covariance are annual. Prices
and costs are in USD. The files contain the committee's forward-looking assumptions and a covariance estimate;
they are not a record of which portfolio will perform best.

## A mandate is data, not prose in a solver

One format is used throughout:

```json
{
  "base_currency": "USD",
  "max_position": 0.18,
  "max_sector": 0.42,
  "exclude": ["BWS", "CPM"],
  "beta": [0.82, 1.18],
  "max_currency": {"USD": 0.65, "GBP": 0.42, "EUR": 0.30},
  "max_turnover": 0.90
}
```

A missing key means that rule is absent. Long-only and fully invested always apply. A position limit becomes a
bound; a sector or currency cap becomes one row of $\mathbf{A}\mathbf{w}\leq\mathbf{b}$; an exclusion is an upper
bound of zero. The vendor beta band contributes two rows:

$$
-\boldsymbol\beta^\top\mathbf{w}\leq-\beta_{\min},
\qquad
\boldsymbol\beta^\top\mathbf{w}\leq\beta_{\max}.
$$

Currency rules apply to the holding's listing currency. Prices in the support files are already converted on the
same date to the named USD base, so the optimiser must not convert them again. The row order, labels and original
inputs must stay auditable.

An infeasible mandate is never relaxed. First test feasibility with a linear programme. If it fails, find an
irreducible conflict by deleting one named rule group at a time: `budget`, `long_only`, `max_position`, `exclude`,
`max_sector`, `beta_floor`, `beta_ceiling` or `max_currency:<code>`. Every proper subset of the returned groups
must be feasible. Report the smallest rise in a position cap, if relevant, that restores feasibility while every
other rule stays fixed.

## Views become inputs, not certainty

The committee's relative views follow C5's Black-Litterman convention. With market weights
$\mathbf{w}_{mkt}$, annual covariance $\boldsymbol\Sigma$, equity risk premium 0.05 and risk aversion

$$
\delta=\frac{0.05}{\mathbf{w}_{mkt}^\top\boldsymbol\Sigma\mathbf{w}_{mkt}},
$$

the equilibrium excess return is $\boldsymbol\pi=\delta\boldsymbol\Sigma\mathbf{w}_{mkt}$. A view matrix
$\mathbf P$ and confidence $c_k$ give

$$
\Omega_{kk}=\frac{1-c_k}{c_k}
\mathbf p_k^\top\tau\boldsymbol\Sigma\mathbf p_k,\qquad \tau=0.05,
$$

and the posterior excess return

$$
\boldsymbol\mu_{\mathrm{BL}}
=\boldsymbol\pi+
\tau\boldsymbol\Sigma\mathbf P^\top
(\mathbf P\tau\boldsymbol\Sigma\mathbf P^\top+\boldsymbol\Omega)^{-1}
(\mathbf Q-\mathbf P\boldsymbol\pi).
$$

The posterior is an assumption after combining assumptions. It is not an estimate of next year's return and the
view confidence is not a probability.

## One default, several challengers

The optimiser exposes at least three methods:

| Method | Objective |
|---|---|
| `minimum_variance` | minimise $\mathbf w^\top\boldsymbol\Sigma\mathbf w$ |
| `utility` | maximise $\boldsymbol\mu^\top\mathbf w-\tfrac{\delta}{2}\mathbf w^\top\boldsymbol\Sigma\mathbf w$ |
| `robust_utility` | maximise $\boldsymbol\mu^\top\mathbf w-\kappa\|\mathbf s\circ\mathbf w\|_2-\tfrac{\delta}{2}\mathbf w^\top\boldsymbol\Sigma\mathbf w$ |

The firm defaults to `robust_utility`, because the committee's expected returns carry standard errors
$\mathbf s$. The box and ellipsoid penalties do not predict that an error will occur; they describe a worst
case within the chosen uncertainty radius $\kappa$. A risk contribution, feasibility test and first-order
optimality certificate are still needed for every result. A solver status alone proves nothing.

For a differentiable objective at an optimum, the active constraints have non-negative multipliers and stationarity
holds. For a minimum-variance portfolio under a budget,

$$
2\boldsymbol\Sigma\mathbf w+\nu\mathbf1+
\sum_j\lambda_j\mathbf a_j=\mathbf0,\qquad \lambda_j\geq0,
$$

with $\lambda_j=0$ for every slack rule. This certificate is how the engine distinguishes an approximately
feasible set of weights from an actual solution to the stated problem.

## Robustness is a question about the inputs

A stable weight under the input errors in a chosen scenario set is conditional on that set. It says nothing about
an error outside it. The capstone uses deterministic scenarios so an adviser can reproduce them:

1. add or subtract one standard error from each asset's expected return;
2. shrink pairwise correlations towards a constant-correlation target at 25%, 50% and 75%;
3. optimise the same mandate in every scenario.

The principal figures are each holding's range, the mean absolute change from the base target, the largest
scenario turnover and the number of scenarios in which a rule binds. Large weights at input-insensitive caps may
be policy, not confidence. A stable output can also be wrong if every scenario shares the same omitted assumption.

## The path matters as much as the destination

The legacy book is held lot by lot. The firm's simplified tax rule is 20% of each lot's positive gain,
calculated as quantity times $\max(0,p-\text{cost})$. Losses receive no tax credit. A one-way trading cost is
the supplied proportional rate times value traded. Fractional shares are allowed. The target's tracking utility
is

$$
U_T(\mathbf w)
=-\frac{\delta}{2}
(\mathbf w-\mathbf w^\star)^\top
\boldsymbol\Sigma
(\mathbf w-\mathbf w^\star),
$$

and the transition maximises $U_T$ minus costs and tax spread over a stated horizon. This is a trade-off, not a
claim of future improvement. A direct, FIFO rebalance is the naive challenger; the cost-aware plan must not be
worse under the same net-of-cost objective.

Every trade also needs an explanation. `exclude`, `max_position`, `max_sector`, `beta_floor`, `beta_ceiling` and
`max_currency` are binding causes; an expected return or historical fact is never called a constraint. The output
shows how close the final weight is to each relevant limit, which rules bind and why that line may matter to an
adviser. It must also distinguish an objective preference from a rule that forces a weight.

## What you deliver

| Part | Deliverable |
|---|---|
| 1. Mandate contract | A labelled matrix-and-bounds builder, a feasibility test and an infeasibility diagnosis |
| 2. Construction | Black-Litterman inputs, three mandate-constrained methods and one stated default |
| 3. Robustness | Reproducible input scenarios, weight ranges and a report on binding-rule frequency |
| 4. Trades and advice | A lot-level cost-and-tax transition, binding explanations, figures and `report.md` |

Each part is an independent, open assessment. A starter in a later part carries the firm's reference implementation
of the earlier work, so one design choice cannot block the next. Every solution must do the work in under five
seconds for one portfolio. Hidden mandates and small books are used to reject hard-coded answers.

## Limitations

The covariance is one historical estimate and the expected returns are assumptions built from the committee's
views. A robust choice is conditional on the error set and scaling chosen. The cost model is proportional and
omits market impact, timing risk and taxes outside the simplified rule. The target is a conditional allocation,
not advice on the next period's return. An adviser remains responsible for checking the client's objective, the
source of each restriction and whether a model reduction is worth the real tax and operational consequences.

N.D.
