# Briefing: the manager review

**From:** Eleanor Vale, Managing Partner
**For:** the Quant Lab
**Purpose:** the annual review of the firm's buy list

## The problem

Twenty external managers are on the buy list, and our advisers place client money with them. Every one of them
presents a record that looks good, which is how they reached the list. I want one question answered for each,
the same way: **is there evidence of skill that would survive a sceptic?** And I want a recommendation I can defend
to clients, including the uncomfortable parts.

## The data

- `buy_list.csv`: `manager`, `month` (YYYY-MM), `fund_return` and `benchmark_return`, monthly simple returns as
  decimals, every record ending in October 2026. Records run from 35 months to 20 years.
- `managers.csv`: `manager`, `benchmark` and `fee` (the annual ongoing charge, a decimal).

Every fund return is a NAV return, so it is **already net of the fee**: a manager adds value after its fee exactly
when its alpha is above zero, and the review never subtracts the fee a second time. Halberd Active Equity's record is
our own data: its month-end NAVs against month-end levels of the firm's universe index, from December 2023. The other
nineteen are measured against their own benchmarks, published by the index provider Wealdmoor.

## The method, fixed before anyone looks

Every figure is computed the same way for every manager:

- **Alpha.** Regress the fund's monthly return on its benchmark's, with an intercept, by least squares. Alpha is the
  intercept times 12.
- **Its standard error.** Newey-West with 3 lags, Bartlett weights $1 - l / 4$, no small-sample factor, times 12.
  The t-statistic is the intercept over its standard error, and the p-value is two-sided on a t distribution with
  $n - 2$ degrees of freedom.
- **Many managers.** Holm's procedure across all twenty managers' p-values at 5%.
- **Bootstrap.** A percentile interval for alpha from circular blocks of 6 months, each resampled month keeping its
  fund and benchmark returns together.
- **Permutation.** A sign-flip test of the mean monthly active return (fund minus benchmark), with the p-value rule
  of lesson B4.10.
- **Years needed.** How many years of data would give 80% power, at 5% two-sided, to detect a difference in alpha
  equal to the fee: the gap between a manager with no skill, whose net alpha is minus its fee, and one that just
  earns its fee, whose net alpha is zero. This is the one place the fee enters, as the size of an edge before fees.
  The residual volatility of the regression (the square root of RSS over $n - 2$, times $\sqrt{12}$) as
  is the tracking error, and the normal approximation gives:

$$
\text{years} = \left( \frac{(z_{0.975} + z_{0.80})\, \text{TE}}{\text{fee}} \right)^2
$$

- **A Bayesian view.** My prior for any manager's true annual alpha, net of fees, is $N(0, 0.02^2)$: centred on
  adding nothing after fees, with about two managers in three within 2% a year of it. Combine it with the alpha and
  its standard error, and report the probability that the true alpha is above zero: the probability that the manager
  adds value after its fee.

## The verdict rule

- **skill**: a positive alpha, that is value added after the fee, significant at 5% after Holm's correction across
  the twenty;
- **luck**: a positive alpha significant at 5% on its own, but not after the correction: a record of that strength
  is what the best of twenty managers without skill often shows;
- **cannot tell**: everything else, including any negative alpha. A significantly negative alpha would be a
  different conversation, and none of the twenty has one.

## Constraints

- numpy, pandas and scipy only. Every function that draws takes `rng` last and draws only from it; arrays of draws are
  shaped (trials, items). Every random figure in the findings comes from its own `np.random.default_rng(20261201)`.
- Three parts, each building on the last: one manager, with tests that pin down the years-needed calculation; the
  twenty; the verdict. Each starter carries the reference code of the parts before it.

## What I will say, and what I will not

A track record is evidence about the past, not a forecast. I will say which managers show evidence of skill under a
method fixed in advance, how strong it is after allowing for the number of managers examined, and how long a record
would be needed to tell. I will not say that any manager will outperform, and I will not present a ranking of past
returns as a recommendation. The buy list is itself a selected sample: managers reach it because their records
looked good, and the review must be read with that in mind.
