# C5 definitions sheet

The one place where module C5 (Portfolio Optimisation) fixes its problems, names and conventions. C5.1 to C5.5 wrote
the first version; C5.6 to C5.10, C5.P1, C5.P2, C5.B1 and CAP04 read it before they start and reuse it verbatim.
Where a lesson needs something else, it says so in its brief and says why. It sits on top of `c4_definitions.md`
(returns, base currency, covariance, risk-free rate, Sharpe ratio, the frontier closed forms and C4.5's KKT
checks) and never contradicts it.

Edit this file with targeted edits; never rewrite it wholesale (several authors keep it).

Notation: $\mathbf{w}$ portfolio weights (decimals of the portfolio's value in the base currency), $\boldsymbol\mu$
annual expected returns, $\boldsymbol\Sigma$ the annualised covariance matrix, $\mathbf{1}$ a vector of ones, $n$ the
number of assets. Generators and every prose figure's script: `content/datasets/generators/lesson_files/c5a/`
(`c5_common.py` holds the shared inputs and the reference solvers).

## 1. Inputs

**Covariance.** Always C4 section 4: the sample covariance (`ddof=1`) of daily simple returns, annualised ×252, in
the base currency, on a common window, aligned by label. The default window is the whole of v1, the 782 returns
dated 2023-11-02 to 2026-10-30.

**Expected returns: three sources, and every brief names which one it uses.**

| Source | What it is | Used in |
|---|---|---|
| historical | mean daily simple return ×252 over the window (C4 section 6) | C4.5; C5 only to show why it is not used |
| capital market assumptions | the investment committee's forward-looking returns, built from today's yields and stated premia | C5.1, C5.2 (funds) |
| equilibrium (implied) | reverse optimisation of the market portfolio, $\boldsymbol\pi = \delta\boldsymbol\Sigma\mathbf{w}_{\text{mkt}}$ (section 6) | C5.5 (shares) |

C4.5 showed that three years of means carry standard errors of 2.5 to 10 points a year, larger than the differences
between the funds; an optimiser fed with them buys noise. C5 therefore pairs a **forward-looking $\boldsymbol\mu$ with a
historical $\boldsymbol\Sigma$**, as practitioners do. Say so in every brief that does it.

**The capital market assumptions** (`capital_market_assumptions.csv`; columns `fund`, `expected_return`, `basis`;
built by `lesson_files/c5a/gen_cma.py`). As of 2026-10-30, annual, decimals, USD, **net of each fund's ongoing
charge and gross of the firm's fee** (like NAV returns):

| Fund | Building blocks | Expected return |
|---|---|---|
| MWEI | cash + 1.00 × ERP − charge 0.0012 | 0.081830 |
| MWEF | cash + 1.00 × ERP − charge 0.0045 | 0.078530 |
| HAEF | cash + 1.05 × ERP − charge 0.0140 (beta 1.050 from C4.7; no alpha assumed) | 0.071530 |
| SGBE | average of the USD 5Y and 10Y par yields as an annual effective rate, $(1 + \bar y/2)^2 - 1$, − charge 0.0015 | 0.038416 |
| KGLD | US CPI inflation over the 12 months to October 2026 (gold assumed to hold its real value) − charge 0.0025 | 0.023400 |

- cash = the USD 3M yield on 2026-10-30, **0.03303**; ERP = 0.05, C4.7's equity risk premium assumption. A bond's
  expected return is taken as its yield, an approximation (it ignores roll-down and yield changes).
- These are **assumptions, not estimates**: no figure here is evidence about future returns, and every report that
  uses them says what the weights depend on.

**Risk-free rate: which one.** Forward-looking problems (capital market assumptions, equilibrium returns) use the
**latest** 3M yield in the base currency, annual (0.03303 for USD on 2026-10-30), as C4.7's CAPM line does. Problems on
historical means use C4 section 6's **mean of the daily 3M yields over the window** (0.0453 for USD). Every brief names
which.

**Base currency.** Named in every brief. C5.1 to C5.3 and C5.5: USD. C5.4: ZAR (rand-listed shares, so no conversion).
Multi-currency universes convert prices with `fx_rates.csv` on the same date (C4 section 3).

## 2. The mean-variance problems in standard form

Every problem is **fully invested**, $\mathbf{1}^\top\mathbf{w} = 1$, unless it holds cash explicitly (section 2.4), and
optimises over a **feasible set** $\mathcal{W}$ written as linear constraints (section 5).

| Name | Problem | Notes |
|---|---|---|
| target return (frontier) | $\min_{\mathbf w}\ \mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$ s.t. $\boldsymbol\mu^\top\mathbf{w} = m$, $\mathbf{w} \in \mathcal{W}$ | C4.5's frontier: an equality. A client's **required return** is a floor, $\boldsymbol\mu^\top\mathbf{w} \ge m$; when it binds the two coincide |
| target volatility | $\max_{\mathbf w}\ \boldsymbol\mu^\top\mathbf{w}$ s.t. $\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w} \le \bar\sigma^2$, $\mathbf{w} \in \mathcal{W}$ | a **ceiling** ("8% and no more"); slack when the most rewarding allowed portfolio is calmer than $\bar\sigma$ |
| utility (risk aversion) | $\max_{\mathbf w}\ U = \boldsymbol\mu^\top\mathbf{w} - \tfrac{\delta}{2}\,\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$ s.t. $\mathbf{w} \in \mathcal{W}$ | one $\delta$ for the whole module, with the $\tfrac12$ (section 6 uses the same $\delta$) |

**Quadratic programme (QP).** Standard form $\min_{\mathbf x} \tfrac12\mathbf{x}^\top\mathbf{P}\mathbf{x} + \mathbf{q}^\top\mathbf{x}$
s.t. $\mathbf{G}\mathbf{x} \le \mathbf{h}$, $\mathbf{A}\mathbf{x} = \mathbf{b}$. The utility problem is a QP with
$\mathbf{P} = \delta\boldsymbol\Sigma$, $\mathbf{q} = -\boldsymbol\mu$, $\mathbf{A} = \mathbf{1}^\top$, $\mathbf{b} = 1$; the target-return
problem has $\mathbf{P} = 2\boldsymbol\Sigma$, $\mathbf{q} = \mathbf{0}$. The target-volatility problem has a quadratic
constraint: it is convex (a second-order cone programme), solved by cvxpy directly (`cp.quad_form(w, Sigma) <= vol**2`),
by SLSQP with an `"ineq"` constraint, or by bisection on $\delta$ over utility QPs.

### 2.1 Risk aversion $\delta$

- $U$ is in units of annual return: a certainty-equivalent return. $\delta$ has units of **one over annual return**
  (return per unit of variance, times two). $\delta = 4$ charges a portfolio with 10% volatility
  $\tfrac{4}{2} \times 0.01 = 0.02$, two points of return.
- **Budget only** (no other constraints), with C4 section 6's $A, B, C, D$:
  $$\mathbf{w}(\delta) = \mathbf{w}_{\text{GMV}} + \frac{1}{\delta}\boldsymbol\Sigma^{-1}\Big(\boldsymbol\mu - \frac{B}{A}\mathbf{1}\Big), \quad m(\delta) = \frac{B}{A} + \frac{D}{A\delta}, \quad \sigma^2(\delta) = \frac{1}{A} + \frac{D}{A\delta^2}$$
  Solve it as the linear system $\begin{bmatrix}\delta\boldsymbol\Sigma & \mathbf{1}\\ \mathbf{1}^\top & 0\end{bmatrix}\begin{bmatrix}\mathbf{w}\\ \eta\end{bmatrix} = \begin{bmatrix}\boldsymbol\mu\\ 1\end{bmatrix}$
  (B2.9's bordered system). Every $\delta > 0$ gives a point on the **efficient** frontier, and
  $\delta = 2\,\dfrac{dm}{d\sigma^2}$ there: risk aversion is twice the frontier's slope in (variance, return). The
  **implied risk aversion** of a frontier return $m > B/A$ is $\delta = D / \big(A(m - B/A)\big)$.
- **Target volatility and $\delta$.** With the ceiling binding, the stationarity conditions of the target-volatility
  problem are those of the utility problem with $\delta = 2\kappa$, $\kappa$ the multiplier of
  $\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w} \le \bar\sigma^2$: the risk aversion is the shadow price of the volatility
  budget (return per unit of variance, times two). Report it as $\delta$.

### 2.2 Minimum variance and maximum Sharpe (C5.2)

- **Minimum variance**: the target-return problem without the return constraint. It uses no expected returns at all.
  Unconstrained it is C4.5's $\boldsymbol\Sigma^{-1}\mathbf{1}/A$; with bounds, C4.5's KKT conditions.
- **Ex-ante Sharpe ratio** of weights $\mathbf{w}$: $S(\mathbf{w}) = (\boldsymbol\mu^\top\mathbf{w} - r_f)/\sqrt{\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}}$,
  annual inputs, with section 1's $r_f$. (C4 section 7's Sharpe is the ex-post ratio on daily excess returns; do not mix
  them.)
- **Maximum Sharpe under constraints** (long-only, caps, any constraints $\mathbf{G}\mathbf{w} \le \mathbf{h}$ that
  hold for a scaled portfolio when written homogeneously). With $\mathbf{y} = \mathbf{w}/\kappa$, $\kappa > 0$: minimise
  $\mathbf{y}^\top\boldsymbol\Sigma\mathbf{y}$ s.t. $(\boldsymbol\mu - r_f\mathbf{1})^\top\mathbf{y} = 1$, $\mathbf{y} \ge 0$,
  $y_i \le u_i\,\mathbf{1}^\top\mathbf{y}$; then $\mathbf{w} = \mathbf{y}/\mathbf{1}^\top\mathbf{y}$. A convex QP. It
  requires an allowed portfolio with $\boldsymbol\mu^\top\mathbf{w} > r_f$; otherwise the function raises `ValueError`
  (C4.5's "no tangency" convention). The unconstrained tangency is C4 section 6.
- **The objective is flat near its optimum.** Checks compare Sharpe ratios and feasibility, never weights to tight
  tolerance.
- **Sensitivity.** The **weight path** of asset $i$ is the optimal weights as $\mu_i$ moves by a shift $s$ (decimals:
  0.005 is half a point), everything else fixed. A **break-even shift** is the shift at which the set of held assets
  changes (a weight reaches zero or leaves it); within an unchanged active set the weights are smooth in $\mu$, so
  break-evens are computed in checks with an exact active-set solver. A holding is "held" when its weight exceeds
  1e-6 on small problems; with sixty or more assets, where interior-point solvers leave zeros of up to about 1e-5,
  count weights above 1e-4 (C5.5) and say so in the brief.

### 2.3 What the weights depend on

Every Master's report or findings says it: the expected returns (an assumption, or an estimate with a standard error),
the covariance window, the constraints, and that a weight is not a forecast.

### 2.4 Cash as an asset

When a brief offers cash, it is an extra asset with return $r_f$ (section 1), zero variance and zero covariance:
$\boldsymbol\Sigma$ gains a zero row and column and becomes singular, so the closed forms fail and a QP solver is
needed. The firm never borrows for a client: cash $\ge 0$.

## 3. Constraints and mandates (C5.4)

**A mandate** is passed as a dict; missing keys mean "no such rule". Long-only and fully invested always apply.

```python
mandate = {
    "max_position": 0.15,            # every holding at most this weight
    "exclude": ["AVP", "CDG"],       # weight exactly zero
    "max_sector": 0.25,              # every sector's total weight at most this
    "beta": (0.95, 1.05),            # portfolio factor beta, sum of w_i * beta_i, inside the band, ends included
}
```

- **Matrix form** (`A_ub @ w <= b_ub`, `A_eq @ w == b_eq`, `bounds`): position limits and exclusions are bounds
  ($0 \le w_i \le u_i$, $u_i = 0$ for an excluded holding); sector caps are rows of the sector membership matrix
  ($S_{ki} = 1$ when holding $i$ is in sector $k$); a beta band is two rows, $\boldsymbol\beta^\top\mathbf{w} \le \beta_{\max}$
  and $-\boldsymbol\beta^\top\mathbf{w} \le -\beta_{\min}$.
- **Factor beta in C5.4 is the vendor beta** (`securities.csv` `beta`): each share's loading on the simulated market
  factor of local-currency log returns (C4 section 7a). A portfolio's vendor beta is linear, $\sum_i w_i\beta_i$. It is
  the risk system's number, not a regression on `index.csv`; say so. Never call it "the" beta.
- **Constraint groups** for diagnosis, by these names: `budget`, `long_only`, `max_position`, `exclude`, `max_sector`,
  `beta_floor`, `beta_ceiling`. Each means exactly its own rows: without `long_only` a weight may be negative but stays
  at most the position limit; `exclude` is an equality to zero (both directions), so it survives dropping `long_only`.
  `budget` and `long_only` are always present; the others only when the mandate has the key.
- **The firm's translation** (`mandate_constraints`, C5.4): `bounds` a list of `(0, cap)` pairs (`(0, 0)` excluded,
  cap 1 without a position limit); `A_eq` one row `"budget"`; `A_ub` rows `"sector:<name>"` in alphabetical order, then
  `"beta_floor"` and `"beta_ceiling"`, with a column per ticker in the universe's order.

**Infeasibility.**
- A function that returns **one portfolio** raises `ValueError` whose message begins `"infeasible"` and names the
  problem, never a "nearest" portfolio. (C4.5's `tangency_weights` set the precedent.)
- A function that returns a **table over several targets** gives a row of NaN for each target no allowed portfolio
  reaches (C4.5's constrained frontier).
- **Feasibility** is decided by a linear programme with a zero objective (`scipy.optimize.linprog`, HiGHS); status 2
  means infeasible.
- **Attainable range** of a linear exposure $\mathbf{a}^\top\mathbf{w}$ under a set of constraints: its minimum and
  maximum over that set, two linear programmes.
- **A conflicting set** is a set of constraint groups that is infeasible while every proper subset is feasible (an
  irreducible infeasible set). It need not be unique in general; checks test the property, or the brief's mandate is
  built so that it is unique (C5.4's is, confirmed by enumeration in `c54_figures.py`). The **deletion filter** finds
  one: drop each group in turn and keep it dropped if the rest is still infeasible.
- **Smallest relaxation** of one rule, the others held: the least change to its limit that makes the set feasible, one
  linear programme with the limit as a variable (for example: minimise the common sector cap $s$ subject to every
  sector's total $\le s$).

**Shadow prices.** For the minimum-variance problem with objective $V^* = \min \mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$
(annual variance, **without** a factor of one half), the price of a constraint is the rise in $V^*$ per unit of
tightening, always $\ge 0$ and zero when the constraint is slack: $-\partial V^*/\partial b$ for an upper limit $b$
(a cap), $+\partial V^*/\partial b$ for a floor. It equals the constraint's KKT multiplier in
$L = \mathbf{w}^\top\boldsymbol\Sigma\mathbf{w} + \nu(\mathbf{1}^\top\mathbf{w} - 1) + \sum_k \lambda_k(\mathbf{a}_k^\top\mathbf{w} - b_k)$.
cvxpy's `constraint.dual_value` for `cp.quad_form(w, Sigma)` is on this scale; B2.9's $2\boldsymbol\Sigma\mathbf{w}$ is
the same objective's gradient; a solver that minimises $\tfrac12\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$ returns half
these. In volatility terms, $\partial\sigma^*/\partial b = (\partial V^*/\partial b)/(2\sigma^*)$. A price is local: it
holds while the same constraints bind. The price of a rule applied to every holding or every sector at once (one common
limit, as C5.4's `mandate_portfolio` reports) is the **sum** of its rows' multipliers, which is unique even when the
individual multipliers are not; checks compare it with a central difference of the exact optimum.

## 4. Equal weight, risk contributions and risk parity (C5.3)

- **Equal weight** $w_i = 1/n$: no estimates at all; the benchmark every optimised portfolio must beat out of sample
  to justify its inputs.
- **Risk contributions** (Euler; C4 section 4's share): with $\sigma_p = \sqrt{\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}}$,
  - marginal contribution $\text{MRC}_i = \partial\sigma_p/\partial w_i = (\boldsymbol\Sigma\mathbf{w})_i/\sigma_p$;
  - total contribution $\text{RC}_i = w_i(\boldsymbol\Sigma\mathbf{w})_i/\sigma_p$, with $\sum_i \text{RC}_i = \sigma_p$ exactly;
  - share $\text{RC}_i/\sigma_p = w_i(\boldsymbol\Sigma\mathbf{w})_i/\sigma_p^2$, summing to one. A share can be **negative**:
    a holding that hedges the rest (SGBE in a 60/40 with MWEI) lowers the portfolio's volatility.
  - In code: columns `weight`, `marginal`, `contribution`, `share`, indexed by asset.
- **Inverse volatility** $w_i \propto 1/\sigma_i$: equal risk contributions only when every pairwise correlation is
  equal; for two assets it is exactly ERC.
- **Equal risk contribution (ERC, risk parity)**: long-only, fully invested, every share $= 1/n$. For a positive-definite
  $\boldsymbol\Sigma$ it exists and is unique. Solve it by root finding on $w_i(\boldsymbol\Sigma\mathbf{w})_i = \sigma_p^2/n$
  with the budget, or by the strictly convex problem $\min_{\mathbf y > 0}\ \tfrac12\mathbf{y}^\top\boldsymbol\Sigma\mathbf{y} - \sum_i b_i\ln y_i$,
  $\mathbf{w} = \mathbf{y}/\mathbf{1}^\top\mathbf{y}$ (Spinu 2013), or by SLSQP on the squared differences of the
  contributions. **Checked by the contributions themselves**: every share within 1e-6 of $1/n$, weights positive and
  summing to one within 1e-9.
- **Risk budgeting** generalises ERC: shares equal to given budgets $b_i > 0$, $\sum b_i = 1$ (same convex problem
  with $b_i$). A budget of zero is not allowed (the holding would be zero and its share undefined); a brief that needs
  an asset excluded removes it.
- **Hierarchical risk parity (HRP**, López de Prado 2016), fixed exactly so that checks can compare weights:
  1. correlation $\rho$ from $\boldsymbol\Sigma$; distance $d_{ij} = \sqrt{(1 - \rho_{ij})/2}$ (zero diagonal);
  2. `scipy.cluster.hierarchy.linkage(squareform(d, checks=False), method="single")`: the **condensed** distance
     vector (a square matrix passed to `linkage` is read as observations, a different and wrong algorithm);
  3. order the assets by `scipy.cluster.hierarchy.leaves_list` of that linkage;
  4. recursive bisection of the ordered list: split every list of two or more at `len // 2` (the left part is the
     smaller when the length is odd); each part's variance uses **inverse-variance weights within the part**
     ($\propto 1/\Sigma_{ii}$, summing to one); the left part's weights are multiplied by
     $\alpha = 1 - V_{\text{left}}/(V_{\text{left}} + V_{\text{right}})$ and the right part's by $1 - \alpha$.
  Weights are positive and sum to one. HRP inverts no matrix, which is why it stays stable with many assets.

## 5. Black-Litterman (C5.5)

- **Universe and base**: the 60 shares of `v1/market`, in **USD** (closes converted with the same day's
  `usd_per_unit`), $\boldsymbol\Sigma$ as section 1.
- **Market weights** $\mathbf{w}_{\text{mkt}}$: `index.csv`'s weights at the close of 2026-10-30, FY2025 `shares_m` ×
  close × `usd_per_unit`, normalised (C4 section 7a). They are concentrated: PNF, SBT and GRB hold 44% between them.
- **Risk aversion** $\delta = \text{ERP}/\sigma_m^2$, ERP = 0.05 (C4.7), $\sigma_m^2 = \mathbf{w}_{\text{mkt}}^\top\boldsymbol\Sigma\mathbf{w}_{\text{mkt}}$.
  The same $\delta$ as section 2: the risk aversion at which the market portfolio is the utility optimum.
- **Equilibrium (implied) excess returns** $\boldsymbol\pi = \delta\boldsymbol\Sigma\mathbf{w}_{\text{mkt}}$ (reverse
  optimisation), annual, over cash. Equivalently $\pi_i = \text{ERP}\times\beta^{\text{eq}}_i$ with the **equilibrium beta**
  $\beta^{\text{eq}}_i = (\boldsymbol\Sigma\mathbf{w}_{\text{mkt}})_i/\sigma_m^2$, each share's beta against the
  constant-weight market portfolio of the 60 in USD: C4.7's CAPM line. It is neither the vendor beta nor a regression
  on `index.csv` (C4.7 compares those). Total expected return $= r_f + \pi_i$, $r_f$ the latest USD 3M yield.
- **Prior** $\boldsymbol\mu \sim N(\boldsymbol\pi, \tau\boldsymbol\Sigma)$ with $\tau = 0.05$.
- **Views**: $\mathbf{P}$ ($k \times n$), $\mathbf{Q}$ ($k$). An absolute view has one 1 in its row and $Q$ the asset's
  annual **excess** return; a relative view has +1 on the outperformer and −1 on the underperformer (rows sum to zero)
  and $Q$ the annual outperformance. Column order follows $\boldsymbol\Sigma$'s labels.
- **Confidence** $c_k \in (0, 1]$ (Idzorek's), mapped to the view's variance
  $$\Omega_{kk} = \frac{1 - c_k}{c_k}\,\mathbf{p}_k^\top\tau\boldsymbol\Sigma\mathbf{p}_k, \qquad \boldsymbol\Omega \text{ diagonal}$$
  $c = 1$ gives $\Omega_{kk} = 0$ (the view is held exactly); $c = 0.5$ gives He and Litterman's $\mathbf{p}^\top\tau\boldsymbol\Sigma\mathbf{p}$.
- **Posterior mean**, in the update form (valid when $\boldsymbol\Omega$ is singular, so at $c = 1$):
  $$\boldsymbol\mu_{\text{BL}} = \boldsymbol\pi + \tau\boldsymbol\Sigma\mathbf{P}^\top(\mathbf{P}\tau\boldsymbol\Sigma\mathbf{P}^\top + \boldsymbol\Omega)^{-1}(\mathbf{Q} - \mathbf{P}\boldsymbol\pi)$$
  The precision form $[(\tau\boldsymbol\Sigma)^{-1} + \mathbf{P}^\top\boldsymbol\Omega^{-1}\mathbf{P}]^{-1}[(\tau\boldsymbol\Sigma)^{-1}\boldsymbol\pi + \mathbf{P}^\top\boldsymbol\Omega^{-1}\mathbf{Q}]$
  is the same number when $\boldsymbol\Omega$ is invertible, and fails at $c = 1$. Posterior covariance of the mean
  $\mathbf{M} = \tau\boldsymbol\Sigma - \tau\boldsymbol\Sigma\mathbf{P}^\top(\mathbf{P}\tau\boldsymbol\Sigma\mathbf{P}^\top + \boldsymbol\Omega)^{-1}\mathbf{P}\tau\boldsymbol\Sigma$;
  predictive covariance $\boldsymbol\Sigma + \mathbf{M}$ (reported, not used for the weights below).
- **Weights** $\mathbf{w}_{\text{BL}} = (\delta\boldsymbol\Sigma)^{-1}\boldsymbol\mu_{\text{BL}}$ (solve, do not invert),
  unconstrained, with $\boldsymbol\Sigma$ rather than $\boldsymbol\Sigma + \mathbf{M}$ so that with no views they are
  exactly the market's. The remainder $1 - \mathbf{1}^\top\mathbf{w}_{\text{BL}}$ is cash at $r_f$ (absolute views change
  it; relative views do not). Then
  $$\mathbf{w}_{\text{BL}} - \mathbf{w}_{\text{mkt}} = \mathbf{P}^\top\frac{\tau}{\delta}(\mathbf{P}\tau\boldsymbol\Sigma\mathbf{P}^\top + \boldsymbol\Omega)^{-1}(\mathbf{Q} - \mathbf{P}\boldsymbol\pi)$$
  Properties every check may rely on (verified in `c55_figures.py`):
  - a share named in **no** view keeps its market weight exactly (its expected return still moves, through correlation);
  - for a **single** view the tilt is exactly $c$ times the full-confidence tilt; with several views it is only roughly so;
  - with $\boldsymbol\Omega$ proportional to $\tau$, $\tau$ cancels from $\boldsymbol\mu_{\text{BL}}$ and $\mathbf{w}_{\text{BL}}$
    (it still scales $\mathbf{M}$).
- Long-only or mandate-constrained BL portfolios feed $\boldsymbol\mu_{\text{BL}}$ to section 2's utility problem with the
  same $\delta$; say so.

## 6. Tolerances for checks

| Quantity | Tolerance | Why |
|---|---|---|
| closed forms (utility weights with the budget only, $\boldsymbol\pi$, $\boldsymbol\mu_{\text{BL}}$, $\mathbf{w}_{\text{BL}}$, risk contributions) | `numerical`, relative 1e-6 | linear solves in different orders and by different routes differ by more than `closed_form` on matrices with condition numbers in the hundreds |
| feasibility of optimiser output | every constraint within **1e-6** (budget, bounds, sector sums, beta band, volatility ceiling) | Clarabel (`solver=cp.CLARABEL`) and SLSQP with a tight `ftol` (1e-12 or below) reach it. cvxpy sends quadratic programmes to OSQP by default, which reached it on C5.1 to C5.3's problems but missed by about 1e-6 on C5.4's many-constraint mandate, so C5.4's Master brief names Clarabel; SLSQP's default `ftol` and SCS at its defaults often miss |
| optimality of optimiser output | objective no worse than the reference optimum by **relative 1e-5** (variance, expected return or Sharpe ratio) | the reference is exact (closed form, active-set enumeration, or the active-set QP in `c5_common.py` with a KKT certificate) |
| utility optimality (risk-aversion problems) | utility no more than **1e-7** below the reference optimum, absolute, in annual return units | utilities are a few per cent, so a relative margin is awkward near zero; C5.1 and C5.5 use this |
| ERC and risk budgets | every share within **1e-6** of its budget | checked by the contributions themselves |
| shadow prices | relative **1e-3** (absolute 1e-8 when zero) | solver duals carry the solver's accuracy |
| break-even shifts | absolute **1e-5** (a tenth of a basis point) | a bisection on a 1e-8-accurate solver gets within 1e-7 |

A brief states the feasibility and optimality tolerances in words ("feasible to 1e-6, and no more than 0.001% worse
than the best allowed portfolio").

## 7. Data used by C5.1 to C5.5 (to avoid repeats)

| Lesson | Data |
|---|---|
| C5.1 | MWEI, HAEF, SGBE, KGLD; capital market assumptions; a client with an 8% volatility ceiling; the five models' volatilities (Master, with cash) |
| C5.2 | the same four funds; capital market assumptions; Halberd's assumed alpha (break-evens +1.20 and +1.64 points, Apply); the five funds with MWEF and a 50% cap (stability intervals, Master) |
| C5.3 | MWEI, SGBE, KGLD as asset classes (60/40, ERC); the 60 shares in USD (HRP, Apply); C4.3's stress regimes (Master) |
| C5.4 | the Kloofwater Foundation, a new rand client: the 12 rand-listed shares, vendor betas, sectors; fossil-fuel exclusion (AVP, CDG), 15% position and 25% sector caps, beta band 0.95 to 1.05 (infeasible; 0.90 floor in the Master); the Sinclair Trust's sterling shares (drill) |
| C5.5 | the 60 shares in USD; `index.csv` market weights; Eleanor's four views on six shares (`views.csv`) and three revised views (`views_revised.csv`, Master, long-only with a 15% cap) |

## 8. Robust optimisation (C5.6)

Written by the second C5 author (C5.6 to C5.8, C5.P1). Generators and every prose figure's script:
`content/datasets/generators/lesson_files/c5b/` (`c5b_common.py` holds the inputs and the reference solvers).

- **Universe and base.** The 24 USD-listed shares of `v1/market` (local closes are USD, so no conversion), daily simple
  returns of `prices.csv`.
- **Quarter ends.** The last business day of each complete calendar quarter whose date has at least 252 daily returns
  up to and including it: 2024-12-31 to 2026-09-30, eight dates. (2026-10-30, the last date of v1, is not a quarter
  end.) Each recommendation uses the **252 returns ending on its quarter end**, so it is point in time; checks apply
  `s.expect_no_lookahead` to deterministic recommendations (not to resampled ones, whose random draws depend on how
  many quarters the data holds).
- **The firm's quarterly optimiser (the naive baseline).** On each window: historical $\hat{\boldsymbol\mu}$ = mean daily
  return × 252 and $\hat{\boldsymbol\Sigma}$ = sample covariance × 252 (section 1; historical means are used here
  **only** as the baseline whose instability the lesson measures); the utility problem of section 2 with $\delta = 4$,
  long-only, fully invested, every share at most 10%.
- **Turnover between two recommendations** $\sum_i |w^{\text{new}}_i - w^{\text{old}}_i|$, aligned by label, a missing
  label counting as zero (C4 section 8's measure, applied to recommendations directly: no drift). The **share of the
  portfolio replaced** is half the turnover (what is sold is what is bought). The naive optimiser's mean quarterly
  turnover over the eight quarter ends is 0.54: it replaces about 27% of the portfolio every quarter.
- **Standard error of an annualised mean** $s_i = \hat\sigma_i/\sqrt{\text{years}}$, $\hat\sigma_i$ the annualised sample
  volatility (`ddof=1`) and years = returns / 252 (C4 section 6). On a 252-day window $s_i = \hat\sigma_i$.
- **Shrinking expected returns** (B4.11's normal-normal posterior, asset by asset): prior mean $m_i$, prior standard
  deviation $\tau$, $B_i = s_i^2/(s_i^2 + \tau^2)$, $\tilde\mu_i = B_i m_i + (1 - B_i)\hat\mu_i$. The prior is the
  **point-in-time equilibrium** total expected return at the quarter end: section 5's reverse optimisation of the 60-share
  USD market with market weights FY2025 `shares_m` × USD close on that date, the covariance of the 252 daily USD returns
  of the 60 ending on that date, $\delta_{\text{mkt}} = 0.05/\sigma_m^2$, $\boldsymbol\pi = \delta_{\text{mkt}}\boldsymbol\Sigma\mathbf{w}_{\text{mkt}}$,
  plus the USD 3M yield on that date. The firm's file is `equilibrium_quarterly.csv` (columns `date`, `ticker`,
  `expected_return`). The committee's $\tau = 0.02$ (as B4.11's prior on alphas).
- **Shrinking the covariance**: $\boldsymbol\Sigma_\lambda = (1 - \lambda)\hat{\boldsymbol\Sigma} + \lambda\mathbf{F}$ with the
  **constant-correlation target** $F_{ii} = \hat\Sigma_{ii}$, $F_{ij} = \bar\rho\,\hat\sigma_i\hat\sigma_j$, $\bar\rho$ the
  average pairwise correlation (C4 section 4: the mean of the off-diagonal correlations). The intensity $\lambda$ is
  always an input (the committee's is 0.5); Ledoit and Wolf's estimated intensity is mentioned, never assessed. The
  shrunk matrix keeps every variance and is positive definite whenever $\hat{\boldsymbol\Sigma}$ is.
- **Uncertainty sets** (the worst case of the utility over a set of $\boldsymbol\mu$):
  - box $\{|\mu_i - \hat\mu_i| \le \kappa s_i\}$: for long-only weights the worst case is $(\hat{\boldsymbol\mu} - \kappa\mathbf{s})^\top\mathbf{w}$,
    a haircut of $\kappa$ standard errors on every mean;
  - ellipsoid with independent errors $\{\sum_i (\mu_i - \hat\mu_i)^2/s_i^2 \le \kappa^2\}$: worst case
    $\hat{\boldsymbol\mu}^\top\mathbf{w} - \kappa\lVert \mathbf{s} \circ \mathbf{w}\rVert_2$. The **robust utility problem** is
    $\max_{\mathbf w}\ \hat{\boldsymbol\mu}^\top\mathbf{w} - \kappa\lVert \mathbf{s} \circ \mathbf{w}\rVert_2 - \tfrac{\delta}{2}\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}$
    over the mandate: a second-order cone programme (cvxpy: `cp.norm(cp.multiply(s, w))`; or SLSQP). Its exact reference
    in checks solves $s = \lVert \mathbf{s} \circ \mathbf{w}_{\text{QP}}(s)\rVert$ by `brentq`, each $\mathbf{w}_{\text{QP}}(s)$ the exact QP with the
    extra penalty $\tfrac{\kappa}{2s}\mathbf{w}^\top\operatorname{diag}(\mathbf{s}^2)\mathbf{w}$ (`c5b_common.robust_qp`).
  - With errors correlated like the returns ($\boldsymbol\Omega = \boldsymbol\Sigma/\text{years}$) the penalty is
    $\kappa\sqrt{\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}/\text{years}}$, a function of volatility alone, so the robust portfolio
    is an ordinary mean-variance portfolio with a larger risk aversion. Say so where it matters.
- **Resampled efficiency** (Michaud): $B$ resamples of the window's days, each drawn with replacement, as many as the
  window has (the iid bootstrap of B4.9, rows kept whole so that the assets stay aligned); on each, re-estimate
  $\hat{\boldsymbol\mu}^*$ (×252) and $\hat{\boldsymbol\Sigma}^*$ (×252, `ddof=1`) and solve the same optimiser; the resampled
  weights are the average. Functions take `rng` and draw only from it. Checks use `expect.estimate` against expectations
  precomputed offline with 20,000 resamples (`c56_truth.py`), with the standard error from the player's $B$ (the spread
  of the per-resample weights over $\sqrt B$, combined with the reference's own). A resample's weight is almost always 0 or the
  10% cap, so its average behaves like a count of rare events where the truth is near either end: the check tests only
  shares whose expected resampled weight is between 2% and 8% (29 of 48 share-dates in C5.6's Master), at z = 4.5.
  Resampling each column separately is caught deterministically instead: a stand-in generator whose every draw is a
  different rotation of the window's rows makes one resample of whole rows equal to the window, so its weights must be
  the naive ones.
- **Nearest PSD** stays B1.6's repair (clip eigenvalues of the correlation matrix at a floor, rebuild, restore the unit
  diagonal); C5.6 uses it where a perturbed or stitched covariance breaks.
- **Tolerances from C5.6 on** (they replace section 6's 1e-6 and 1e-7 for C5.6 to C5.P1; measured in
  `c5b/solver_tolerances.py`): every constraint within **2e-4** and a utility no more than **1e-4** (one basis point of
  certainty-equivalent return) below the exact optimum. cvxpy's SCS at its defaults leaves weights about 2e-5 outside
  their bounds, and the common clean-up `np.clip(w, 0, cap)` then breaks the budget by up to 1e-4 and costs up to 5e-5 of
  utility; SLSQP at its default `ftol` stops up to 2e-6 short. No brief names a solver. Every wrong formulation tried
  (no half on the risk term, a box instead of an ellipsoid, a diagonal shrinkage target, a window that looks ahead)
  misses by 1e-3 or more. Figures derived from weights (turnover) are checked to 5e-3; a figure that is not stationary
  in the weights (one portfolio's objective evaluated under another problem) is checked against the player's own
  weights tightly and against the reference loosely.

## 9. Costs, turnover and tax (C5.7)

- **The firm's cost table** `cost_model.csv` (built by `c5b/gen_cost_model.py` from `v1/environments/liquidity_crisis`):
  per ticker, `spread_bps` (median quoted spread over that history's bull and calm days), `crisis_spread_bps` (median
  over its bear days), `volume` and `crisis_volume` (median shares a day, likewise). The **one-way cost** of trading a
  share, as a decimal of the value traded, is half its quoted spread plus C1.3's 10 bp commission (its minimum ignored):
  $c_i = \text{spread}_i / 2 / 10{,}000 + 0.0010$. Costs are **proportional** to value traded (no market impact; C1.3's
  square-root model is mentioned as the reason large trades cost more).
- **The rebalancing objective.** The committee's target $\mathbf{w}^\star$ is taken as given; the cost of being away from
  it is the **tracking utility** $U_T(\mathbf{w}) = -\tfrac{\delta}{2}(\mathbf{w} - \mathbf{w}^\star)^\top\boldsymbol\Sigma(\mathbf{w} - \mathbf{w}^\star)$,
  annual, in certainty-equivalent return. It equals section 2's utility up to a constant when
  $\boldsymbol\mu = \delta\boldsymbol\Sigma\mathbf{w}^\star$ (the target's implied returns, section 5's reverse optimisation),
  so it is the same objective with the target's own expected returns. One-off costs are charged against a **horizon** of
  $H$ years (default 1): maximise $U_T(\mathbf{w}) - \big(\sum_i c_i|w_i - w^0_i| + \text{tax}/V\big)/H$ over the mandate.
  $\delta = 4$.
- **Turnover limit**: $\sum_i |w_i - w^0_i| \le \tau$ (C4 section 8's turnover: buys and sells both counted).
- **Weights in C5.7** are of the invested portfolio (positions only; the account's cash is left aside), valued at the
  2026-10-30 closes. C5.P1 adds cash.
- **Tax lots and basis.** A **lot** is one purchase: `ticker`, `acquired`, `quantity`, `cost` (price per share paid).
  Lots come from the account's BUY and SELL history, past sales matched **first in, first out** (the firm's record);
  the custodian's `average_cost` in `holdings.csv` is a pooled average and is **never** mixed with lots. A sale may
  choose which lots it sells (specific identification).
- **The firm's simplified capital gains rule.** Each lot sold realises `quantity × (price − cost)` in the account's
  currency; tax is the rate times the **positive** gains of the lots sold, lot by lot:
  $\text{tax} = t\sum_k q_k\max(0, p - \text{cost}_k)$. A loss is **not** netted against gains and earns no credit (real
  rules let losses offset gains and carry forward; the convention makes the optimiser slightly reluctant to sell, and it
  removes any reason to sell a share and buy it straight back). Selling costs do not reduce the gain. Families pay
  $t = 0.20$; charities and foundations 0. Because a lot's tax per unit sold is fixed, the cheapest lots to sell are the
  ones with the highest cost (and the loss lots, at zero tax): a lot-level optimiser chooses them by itself.
- **Exact reference in checks** (`c5b_common.qp_psd`): the lot-split quadratic programme in $(\mathbf{w}, \mathbf{b}, \mathbf{s})$
  (buys, lot sales), whose Hessian is only positive semi-definite, solved by the proximal point method over exact
  active-set QPs and certified by a Frank-Wolfe gap from `linprog` (at most 1e-12 on every case used).

## 10. Rebalancing policies (C5.8)

- **Simulation** follows `qcheck.backtest` exactly (C4 section 8), with the conventions a player must reproduce:
  - the portfolio is bought at its targets at the close **before** the first return; that purchase is a trade
    (turnover 1.0 on the first row, charged on that row);
  - each row: gross $= \sum_i w_i r_i$ (no cash return), net = gross − turnover × cost, then
    $w_i \leftarrow w_i(1 + r_i)/(1 + \text{net})$. Costs are **paid from cash**: the holdings are not reduced, so after
    a trade the weights sum to slightly more than one (the cost is carried as a small negative cash balance, earning
    nothing) until the next trade sets them back to targets that sum to one;
  - a decision taken at the close of date $t$ takes effect on the next row; its turnover is
    $\sum_i |w^{\text{new}}_i - w_i|$ against the weights as they stand at that close; a decision on the last date has no
    effect.
- **Policies.**
  - **calendar**: trade back to the targets at the close of the last date of every month (`"M"`), quarter (`"Q"`) or
    year (`"Y"`) in the returns' index;
  - **band** (tolerance band): at every close, measure each holding's weight as its value over the value of all
    holdings ($w_i/\sum_j w_j$, so the cash line does not count); if any is more than `band` (absolute, decimals) from
    its target, trade at that close;
  - `to="target"` trades back to the targets; `to="edge"` trades to the **edge of the no-trade region**:
    $\mathbf{w}^{\text{new}} = \mathbf{t} + (\hat{\mathbf{w}} - \mathbf{t})\,\text{band}/\max_i|\hat w_i - t_i|$, the deviation scaled
    back until the largest one equals the band (it sums to one and keeps every holding inside the band). Under
    proportional costs, trading only to the edge of a no-trade region is the cheaper way to stay inside it.
- **Measures of a policy** (all on the simulated series, never on performance):
  - **cost**: the mean of gross − net over the rows from the second (the opening purchase is common to every policy),
    × 252: annual cost as a decimal;
  - **tracking error**: the sample standard deviation (`ddof=1`) of the policy's gross return minus the gross return of
    the same targets **rebalanced daily** at no cost, over every row, × $\sqrt{252}$: how far drift took the client from
    the mix they chose;
  - **trades**: the number of rows, from the second, with positive turnover; **turnover** per year: the sum of turnover
    from the second row over years = rows / 252.
- **Model portfolios at 10 bp**: the five models' funds are ETFs and funds whose dealing the firm costs at 10 bp per unit
  of turnover (half-spread and commission together).

## 11. The rebalancing engine (C5.P1): the data contract

C5.B1 and CAP04 may call these functions; keep their signatures.

- **Book** (`build_book(transactions, account, prices)`): a dict with `account`, `currency`, `lots` (DataFrame
  `ticker`, `acquired`, `quantity`, `cost`, sorted by ticker then date, the open lots with past sales matched first in,
  first out), `cash` (the sum of the account's `amount`: deposits, withdrawals, purchases, sales, dividends, fees),
  `prices` (latest close of each held share, sorted Series) and `value` (shares at those prices plus cash).
  `book_weights(book)`: each held share's value and `"CASH"` over the value.
- **Costs**: a Series of one-way costs by ticker, decimals of value traded (section 9, `cost_model.csv`).
- **Mandate** (dict; missing keys mean no such rule): C5.4's `max_position`, `exclude`, `max_sector`, `beta` (floor,
  ceiling on the vendor beta, cash at zero), plus `cash` (floor, ceiling on the cash weight), `target` (ticker to
  weight) with `band` (every share in the universe within the band, a share the target leaves out at target zero),
  `max_turnover` (buys and sales together, as a share of $V$; a limit on the trades, never a trade's reason), and
  `tax_rate` (section 9's rule). The register is `mandates.json` (`c5b/gen_p1.py`): rules by risk profile
  (conservative 0.20 / 0.35 / cash 2-8%; balanced 0.20 / 0.40 / 1-6%; growth 0.25 / 0.45 / 0.5-5%), tax 0 for the two
  foundations and 0.20 otherwise, an exclusion of extractive industries (Energy and Materials) for the foundations, and
  the committee's US target (×0.97, a 5% band) for the Haddad Family's ACC0068.
- **The engine's problem** (`propose_trades(book, mandate, securities, costs, prices)`): one linear programme per
  account. Weights are shares of the value **before** trading, $V$; after trading
  $w_i = w^0_i + b_i - \sum_{k \in i} s_k$ and cash $= c_0 - \sum_i (1 + c_i) b_i + \sum_k (1 - c_{i(k)}) s_k$ (costs
  paid from cash; tax reported, not paid today). Minimise $V\big(\sum_i c_i b_i + \sum_k (c_{i(k)} + t\,g_k) s_k\big)$
  subject to every rule. The **universe** is the shares held plus those the target names: the engine never opens a
  position on its own and never buys an excluded share. An infeasible mandate raises `ValueError("infeasible ...")`.
- **Output**: a dict with `trades` (DataFrame `ticker`, `side` `"buy"`/`"sell"`, `quantity`, `value`, `cost`, `tax`,
  `reason`), `sales` (`ticker`, `acquired`, `quantity`), `weights` (after trading, universe plus `"CASH"`), `cost`,
  `tax`. **Reasons**, in the firm's order: `exclude`, `max_position`, `max_sector`, `beta_ceiling`, `beta_floor`,
  `band`, `cash_floor`, `cash_ceiling`. A sale may serve exclude, max_position, max_sector, beta_ceiling, band or
  cash_floor; a purchase band, beta_floor or cash_ceiling; the rule must bind after trading (within 2e-4). Checks test
  membership, not the order.
- **The run** (`run_engine(transactions, prices, securities, costs, mandates)`): a DataFrame by account with
  `currency`, `status` (`"trades"`, `"none"`, `"infeasible"`, `"rejected"`), `trades` and `turnover` (trades worth more
  than 1e-4 of $V$), `cost`, `tax`, `message`. Every proposal is checked against its mandate before it is accepted;
  a failure is `"rejected"`. On 2026-10-30: 31 accounts trade, 39 need nothing, two are infeasible (ACC0009, the Vale
  Charitable Foundation, whose exclusion leaves four shares capped at 20%; ACC0065, the Whitcombe Family, whose five
  shares in three sectors can hold at most 80% of the account under its caps, with cash capped at 6%); about USD 43,100 of costs and USD 422,200 of tax, the largest the Nakamura
  Family Trust's ACC0028.
- **Tolerances**: rules and consistency within 2e-4 of $V$; the total of cost and tax within 2e-6 of $V$ of the
  `linprog` optimum (an LP: every solver tried meets it). Totals are compared, never trade by trade, because the
  cheapest proposal need not be unique.

## 12. Data used by C5.6 to C5.P1 (to avoid repeats)

| Lesson | Data |
|---|---|
| C5.6 | the 24 USD shares, eight quarter ends 2024-12-31 to 2026-09-30, 252-day windows; `equilibrium_quarterly.csv`; the sterling shares (drill); `regime_change` (Master, hidden) |
| C5.7 | the committee's US target (`target.csv`, C5.6's shrunk recommendation for 2026-09-30); the Goldfarb Family Office ACC0013 (`lots_goldfarb.csv`, Implement and Apply); the Chen-Whitfield Family ACC0020 (`lots_chen_whitfield.csv`, crisis spreads and volumes, Master); `cost_model.csv`; a Garrowby Bank sale for a house (drill) |
| C5.8 | the four model portfolios with three years of history at 10 bp; `bear`, `high_volatility` and `regime_change` shares in hidden checks; the Okonjo family's three funds (drill) |
| C5.P1 | all 72 accounts' transactions, `mandates.json`, `cost_model.csv`, `fx_rates.csv`; 2026-09-30 closes in a hidden check |
