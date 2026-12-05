# Briefing: the Bellweather mandate

**From:** Naledi Dube, Portfolio Manager
**For:** the Quant Lab
**Purpose:** a target portfolio, a path to it and a committee decision the family can understand

## The family

The Bellweather family has moved its discretionary account to Vale & Harrow. The account is worth USD 12 million at
the 30 October 2026 closes and holds ten US-listed shares in 20 tax lots. Two of the shares are on the family's
ethical exclusion list. Several of the largest positions were bought years ago and now carry substantial unrealised
gains.

The family's long-term capital is intended for the grandchildren, while distributions support the parents. That
creates three goals that do not have a single answer: enough income, growth of the real capital and a controlled
risk budget. Tax and trading costs make the *path* important as well as the destination. A target that is attractive
on paper but requires an avoidable tax bill today is not necessarily a good plan.

Naledi has also received Eleanor's four relative views on eight holdings. Each view has a confidence. Those
confidences are model weights, not probabilities and not a forecast of the chance that a trade succeeds. The
Bellweathers have not asked the firm to turn these opinions into a concentrated speculative book.

## Inputs and fixed definitions

Base currency is USD. Use daily simple returns from `prices.csv`. Covariance is the sample covariance
(`ddof=1`), annualised by 252. A return is a decimal. The universe and its approved metadata are in
`family_universe.csv`: ticker, sector, listing currency, vendor beta, market weight, income yield and
`ethical_allowed`.

Eleanor's `views.csv` follows the C5 convention exactly. A relative view has 1 on the first holding and -1 on the
second; $Q$ is annual outperformance. Confidence $c$ maps to the diagonal Black-Litterman variance

$$
\Omega_{kk} =
\frac{1-c_k}{c_k}
\mathbf{p}_k^\top \tau \boldsymbol\Sigma \mathbf{p}_k,
$$

with $\tau=0.05$. The prior is the equilibrium excess return
$\boldsymbol\pi=\delta\boldsymbol\Sigma\mathbf{w}_{\text{mkt}}$, where
$\delta=0.05 / (\mathbf{w}_{\text{mkt}}^\top\boldsymbol\Sigma\mathbf{w}_{\text{mkt}})$ and the market weights
are renormalised over the approved universe. The forward-looking risk-free rate is the latest USD 3M yield,
0.03303.

Portfolio volatility is $\sqrt{\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}}$. Vendor beta is
$\sum_i \beta_i w_i$; it is the risk system's factor loading, not a regression beta on the index.

## The mandate

`mandate.json` fixes the rules that a recommended portfolio must meet:

- fully invested and long-only;
- no holding above 18%;
- no sector above 34%;
- BSA and KMP excluded;
- vendor beta between 0.75 and 1.18;
- portfolio income yield at least 1.8%;
- annual volatility no more than 19%;
- one-year turnover no more than 0.85 in any proposed transition;
- tax at 20%, at the firm's simplified capital-gains rule.

The target must use the full approved universe in `family_universe.csv`. Missing keys in another test mandate mean
that rule is absent. An impossible set of rules is reported with a `ValueError` whose message begins
`"infeasible"`. A solver's closest point is not a mandate portfolio.

## The old book and costs

`legacy_lots.csv` contains each open purchase lot. The firm's sales record is already first in, first out, so this
file holds only open lots. A sale may choose which lot to sell. Tax is 20% of each lot's positive per-share gain,
with no loss offset or carry-forward. This is deliberately the firm's simplified rule, not a claim that it matches
every jurisdiction's law.

`cost_model.csv` gives a quoted spread. The one-way cost is half the spread in decimal plus 10 bp commission:

$$
c_i = \frac{\text{spread}_{i}}{2\times 10{,}000} + 0.0010.
$$

It is proportional to value traded. It excludes price impact, the bid-ask spread a large order may create and
operational timing risk.

## Three decisions

**Part 1, the target.** Compare sensible construction methods, state the method chosen and construct a target under
every rule. The output must reveal the prior, the posterior, the method's expected dependence on the data and the
risk contributions. Equal weight and risk parity are challengers, not decorations. Input changes must be
observable, and a target's KKT conditions and feasibility must be testable.

**Part 2, the transition.** Work lot by lot from the book to the target over a chosen horizon. The path must
include transaction costs and the firm's tax rule, respect the mandate on each material proposal and use the
fractional-Kelly and position-sizing work only as a limit on conviction, never as a promise. Each transition
solution must return its tax, trading cost, weights and lot sales, and must explain infeasibility rather than
relax a client rule.

**Part 3, the committee.** Trace several horizon choices to expose the cost-tax-tracking trade-off. No point is
ranked on expected performance. Scalarise the family goals to choose a recommendation, but report the other
Pareto-efficient paths. State the family goals, what the optimiser does and does not satisfy, the assumptions behind
the recommendation and the limitations.

## Acceptance

Every part is an independent, open boss assessment with three hints and hidden cases. Visible and hidden cases
check:

- labels, units and non-mutation of inputs;
- feasibility to $2\times10^{-4}$;
- an optimiser's objective no more than $10^{-4}$ below a separately derived optimum, in annual certainty-equivalent
  return units;
- Black-Litterman, risk contributions and KKT conditions by independent arithmetic;
- lot-level consistency, the tax rule and a cheapest valid transition;
- findings, a reproducible Pareto table and a report whose figures agree with the code.

## What this paper will not claim

The covariance is one three-year estimate. Expected returns, views and confidences are assumptions. An optimiser's
weights are conditional on them, not forecasts. The target's volatility is not a maximum drawdown and no return or
tax figure is guaranteed. A one-off 20% tax rate may differ from the family's real liability after allowances and
losses. A robust method buys less dependence on noisy inputs by giving those inputs less influence; it does not
show that the portfolio will perform better.
