# Position, sector and factor constraints

The **Kloofwater Foundation**, a South African education charity and a new client, has a custody account in rand, so
it can hold only the twelve rand-listed shares (an account trades only shares listed in its currency). Base currency
ZAR, so no conversion. Its trustees' mandate reads:

> No fossil fuels (Avalon Petroleum and Cinder Gas). No company above 15% of the portfolio. No sector above 25%. A
> beta between 0.95 and 1.05, as the firm's risk system measures it.

Naledi ran the minimum-variance optimiser and it reported that no such portfolio exists. Her job, and yours, is to
find out why, rather than loosen rules until it runs.

## Rules as constraints

Every rule in a mandate is linear in the weights, so the allowed portfolios are a convex polytope:

| Rule | Form | Kind |
|---|---|---|
| fully invested | $\mathbf{1}^\top\mathbf{w} = 1$ | equality |
| no short positions | $w_i \ge 0$ | bound |
| position limit | $w_i \le 0.15$ | bound |
| exclusion | $w_i = 0$ (upper bound zero) | bound |
| sector cap | $\mathbf{s}_k^\top\mathbf{w} \le 0.25$, with $s_{ki} = 1$ if share $i$ is in sector $k$ | linear inequality |
| beta band | $0.95 \le \boldsymbol\beta^\top\mathbf{w} \le 1.05$ | two linear inequalities |

Stacked, the sector rows form a membership matrix $\mathbf{S}$, and the inequalities read
$\mathbf{A}_{\text{ub}}\mathbf{w} \le \mathbf{b}_{\text{ub}}$, the form `scipy.optimize.linprog` and `minimize` take
(a floor $\boldsymbol\beta^\top\mathbf{w} \ge 0.95$ becomes $-\boldsymbol\beta^\top\mathbf{w} \le -0.95$).

The beta here is the **vendor beta** from `securities.csv`: each share's loading on the simulated market factor of its
local-currency returns (C4.7). A portfolio's vendor beta is the weighted sum $\sum_i w_i\beta_i$, which is what makes it
a linear constraint. It is the risk system's number, not a regression on any index; a factor exposure of this kind
(C4.8) is the general case, and a value or quality exposure would be constrained the same way.

## Feasibility is a question about constraints only

Whether any portfolio satisfies the rules has nothing to do with the objective. A **linear programme** with a zero
objective answers it: `linprog(np.zeros(n), A_ub=..., b_ub=..., A_eq=..., b_eq=..., bounds=...)` returns status 2 when
the constraints are infeasible. For Kloofwater it does.

## Diagnosing the conflict

Three tools, each a small linear programme:

- **Attainable range.** Drop the beta band and ask for the lowest and highest beta the other rules allow (minimise and
  maximise $\boldsymbol\beta^\top\mathbf{w}$). The answer is 0.776 to 0.929: the floor of 0.95 is out of reach. Without
  the two oil and gas shares, the rand universe's high-beta names are one miner (1.17) and two industrials (1.30 and 1.11);
  the caps stop the portfolio holding enough of them, and the rest are utilities, a food producer, a property company and a
  drug maker with betas from 0.40 to 0.83.
- **A conflicting set.** Group the constraints (budget, long-only, position cap, exclusion, sector cap, beta floor,
  beta ceiling) and run the **deletion filter**: drop each group in turn and keep it dropped if what remains is still
  infeasible. What survives is an irreducible infeasible set: infeasible, while every proper subset is feasible. Here it
  is {budget, position cap, exclusion, sector cap, beta floor}: four of the trustees' rules conflict, and relaxing any
  one of them would do. (In general there can be more than one such set; this mandate has exactly one.)
- **The smallest relaxation of each rule.** Make the rule's limit a variable and minimise how far it moves: the beta
  floor would have to fall to 0.929, the sector cap rise to 28.9%, or the position cap rise to 16.4%. The exclusion is an
  ethical rule, not a parameter, and is not offered.

That is a decision for the trustees, presented as three priced options, not a rule quietly loosened.

## When it solves: binding constraints and their prices

Suppose the trustees lower the floor to 0.90. The minimum-variance portfolio is now a quadratic programme over the
polytope, solved as in C5.1 and C5.2. At the optimum some constraints bind, and each binding constraint has a KKT
multiplier (B2.9) that is its **shadow price**: how much the minimum variance $V^* = \mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$
would fall per unit of loosening. With the Lagrangian
$L = \mathbf{w}^\top\boldsymbol\Sigma\mathbf{w} + \nu(\mathbf{1}^\top\mathbf{w} - 1) + \sum_k\lambda_k(\mathbf{a}_k^\top\mathbf{w} - b_k)$,
stationarity is $2\boldsymbol\Sigma\mathbf{w} + \nu\mathbf{1} + \sum_k\lambda_k\mathbf{a}_k = \mathbf{0}$, each $\lambda_k \ge 0$, and
$\lambda_k = 0$ for every slack constraint. cvxpy returns the $\lambda_k$ as `constraint.dual_value`, on this scale.

For Kloofwater the floor binds exactly (beta 0.900), Industrials and Utilities sit at 25%, and Amberley Mining at
15%. Volatility is 15.5%, against 14.0% with no beta rule at all. The beta floor's price is 0.056 of variance per unit of
beta: by the chain rule, $0.056 / (2 \times 0.155) \approx 0.18$ points of volatility for each 0.01 of required beta.

## The caveat

A shadow price is local: it holds while the same constraints bind. The beta it prices is a model loading, not a
measured sensitivity to any index the trustees can see. And a mandate's rules interact: the conflict here came from four
reasonable rules together and from the one currency the account can hold, not from any rule on its own.
