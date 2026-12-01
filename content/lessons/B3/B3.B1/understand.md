# Briefing: the Pryces' retirement

**From:** Camille Laurent, Head of Client Advisory
**For:** the Quant Lab
**Meeting:** Thursday, with Margaret and Owen Pryce

## The problem

Margaret and Owen Pryce retire this year with GBP 3,000,000 in a balanced portfolio, 60% equities and 40% bonds.
They want to spend GBP 100,000 in the first year and the same amount in today's money every year after that, for
30 years. Owen's question is the one every client asks in the end: what are the odds that our money outlasts us?

I need, before Thursday:

1. **The odds.** The probability that every year's spending is met for 30 years, under research's assumptions, with
   its Monte Carlo standard error.
2. **What is left.** The median and the mean of the wealth remaining after 30 years, in today's money, and which of
   them belongs in front of a family.
3. **The sequence.** How the odds change if the first five years go badly.
4. **The sensitivity.** How far the odds move if returns are a point lower, if returns have fat tails, or if the
   Pryces spend 10% more.
5. **The limits.** A plain statement of what the simulation cannot know.

## The model

Research's assumptions, all in GBP and nominal (before inflation), are fixed for this exercise. A model is a dict
with these keys:

| Key | Meaning | Research's value |
|---|---|---|
| `"w_equity"` | weight in equities, rebalanced every year; the rest is in bonds | 0.6 |
| `"mu_e"`, `"sd_e"` | mean and standard deviation of a year's equity return | 0.07, 0.17 |
| `"mu_b"`, `"sd_b"` | mean and standard deviation of a year's bond return | 0.035, 0.06 |
| `"rho"` | correlation between a year's equity and bond returns | 0.2 |
| `"df"` | `None` for normal shocks, or the degrees of freedom of Student t shocks | `None` |

A year's equity return is $\mu_E + \sigma_E Z_E$ and its bond return $\mu_B + \sigma_B Z_B$. The shocks have mean 0,
variance 1 and correlation $\rho$, and are built from two independent shocks $Z_1$ and $Z_2$ as
$Z_E = Z_1$ and $Z_B = \rho Z_1 + \sqrt{1 - \rho^2}\, Z_2$. With `"df": None` each of $Z_1$ and $Z_2$ is standard
normal; otherwise each is a Student t with `df` degrees of freedom, multiplied by $\sqrt{(\text{df} - 2)/\text{df}}$
to give it variance 1. The portfolio's return is $w R_E + (1 - w) R_B$. Years are independent of each other.

**The plan, year by year.** Start with the wealth. In year $t = 1, \ldots, 30$:

- at the start of the year, withdraw that year's spending, GBP 100,000 times $1.025^{t-1}$: inflation is a constant
  2.5% a year;
- if the wealth before the withdrawal is less than the spending, the plan has **failed**: the wealth is 0 from then
  on, and it stays 0;
- otherwise the rest grows by the year's portfolio return. A return below -100% counts as -100%.

A path **succeeds** if every year's spending is paid in full. Ending wealth in today's money is the wealth after
year 30 divided by $1.025^{30}$.

**A poor start** is a path whose growth factor over its first five years, the product of $1 + R_t$ for those
years, is at or below the 25% quantile of that factor across all the simulated paths (`np.quantile`).

## Constraints

- numpy, scipy and pandas only. Every function that draws takes `rng`, a `numpy.random.Generator`, last, and draws
  only from it. Arrays of draws are shaped `(paths, years)`.
- Every case uses 100,000 paths from its own `np.random.default_rng(20261201)`. A case must run in a few seconds:
  loop over the 30 years if you like, never over the paths.
- Three parts, each building on the last: the model and tests that pin it down; the odds; the sensitivity and the
  findings. Each starter carries the reference code of the parts before it.

## What I will say, and what I will not

These odds are the output of a model under research's assumptions. They are not a forecast and never a promise:
returns may be lower, crises longer, inflation higher, and the Pryces may live longer than 30 years or need money
for care. I will present the probability with its range, the sensitivity beside it, and what the model leaves out.
I will not put a figure for "average wealth left over" on the first page.

Research considered resampling the firm's own three years of market data instead of assuming a distribution, and
rejected it: three years of one market, mostly calm or rising, cannot stand in for thirty years, and the
resampled years would be independent draws that ignore the regimes the data itself shows.
