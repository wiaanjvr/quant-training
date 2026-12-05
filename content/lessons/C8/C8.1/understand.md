# Hypothesis development: research before data

Tobias has an idea: **companies whose founders still run them outperform**. He wants it tested by Friday, and the
research database has 2,000 companies, five years of filings and a new file of founder data. Eleanor's answer is a
rule, not a deadline: nobody opens the data until the test is written down. This lesson is about why she is right, and
how to write the test.

## Why the order matters

A test of an idea involves dozens of choices: which companies, which months, a founder who is chief executive or a
founding family that owns shares, equal or value weights, one month's returns or twelve, with or without banks. Every
choice is reasonable on its own. Made **after** seeing the data, each one is a small test, and the version that works is
the one that gets reported. B4.5 showed what that does: with 20 independent tries at 5%, the chance that at least one
passes by luck alone is $1 - 0.95^{20} = 0.64$. Researchers call this the **garden of forking paths**; the multiple
testing is real even when nobody counts the tests.

**Pre-registration** is the cure: write the hypothesis, the data, the signal, the test and what would count as failure
**before** the data is opened, and count every variation you intend to try. Anything decided later is still allowed,
but it is labelled **exploratory**, and it needs new data to become evidence.

## Where alpha could come from

A hypothesis needs a **mechanism**: a reason the market would pay a premium that the firm can earn. C4.7 defined alpha as
the return a benchmark does not explain; there are three broad sources of it, and each predicts something different.

| Source | Founder version | What it predicts |
|---|---|---|
| **Risk**: a reward for bearing something investors dislike | founder companies are small, young and fragile; the premium pays for failures | the premium is explained by known factors (size, value), and it comes with crashes |
| **Behaviour**: investors misprice something | the market underrates owners with long horizons and their own money at stake | a premium beyond the factors, which shrinks as the idea is published and crowded (C4.9) |
| **Structure**: a constraint stops capital from correcting a price | founder families hold large stakes, so the free float is small and index funds underweight the shares | the premium depends on the constraint: it lives in low-float shares and disappears where the constraint does not bind |

The mechanism decides the test. A risk story must be tested **against** the factors; a behavioural story should show
alpha **after** them; a structural story should be strongest where the constraint is.

## The plan

A research plan fixes, before any data:

| Field | Tobias's idea |
|---|---|
| Hypothesis and null | $H_1$: the founder signal's mean information coefficient is not zero; $H_0$: it is zero |
| Mechanism | which of the three sources, and what else it predicts |
| Universe | every company listed at each month end, **including** those that later delisted |
| Signal | exactly how founder ownership becomes a number on each date, using what was published by then |
| Test | the statistic, the horizon, one- or two-sided, the level (5%) |
| Variations | how many versions will be tried, and the hurdle that number implies |
| Failure | the result that would mean "not supported", written as a number |

The **information coefficient** (IC) is the correlation, across companies on one date, between the signal and the
next month's return; C8.4 builds it properly. The firm's test is its mean over $n$ months, with

$$
t = \frac{\overline{IC}}{s_{IC} / \sqrt{n}}
$$

where $s_{IC}$ is the standard deviation of the monthly ICs.

## Power: can the test find it at all?

B4.5's power analysis belongs in the plan. Before opening the data, Tobias can assume a monthly IC standard deviation
of about $\sigma = 0.05$, typical of signals on a universe this size. For a true mean IC of $\mu$, a two-sided test at
level $\alpha$ with power $1 - \beta$ needs

$$
n = \left( \frac{(z_{1-\alpha/2} + z_{1-\beta})\,\sigma}{\mu} \right)^2
$$

months, rounded up. With $\mu = 0.02$, $\alpha = 0.05$ and 80% power: $((1.960 + 0.842) \times 2.5)^2 = 49.1$, so 50 months.
Turned round, the smallest IC the data can reliably detect with $n$ months is

$$
\mu_{\min} = \frac{(z_{1-\alpha/2} + z_{1-\beta})\,\sigma}{\sqrt{n}}
$$

The database's filings start in April 2021 and its prices end in October 2026, so a monthly test has 65 formation
months: $\mu_{\min} = 2.802 \times 0.05 / \sqrt{65} = 0.0174$. A founder effect smaller than that may well exist and
still not be found; a plan that says so in advance cannot later call a null result proof of absence.

```python
from scipy import stats

z = stats.norm.ppf
need = ((z(0.975) + z(0.80)) * 0.05 / 0.02) ** 2      # 49.06: 50 months
```

## Counting the variations

If the plan allows $m$ variations, the **hurdle** for any one of them is Bonferroni's: a two-sided p-value below
$\alpha / m$, which is $|t| > z_{1 - \alpha/(2m)}$ (B4.5's Holm procedure is the sharper version when the results are
in). Ten variations raise the hurdle from 1.96 to 2.81; thirty raise it to 3.14. The hurdle enters the power
calculation too: with ten variations the smallest detectable IC over 65 months rises to $(2.807 + 0.842) \times 0.05 /
\sqrt{65} = 0.0226$, and detecting an IC of 0.02 would take 84 months. Every variation tried costs power. That is the
real price of "let me just try one more thing".

## What counts as failure

The plan says, as a number, what result means "not supported": for example, **the primary signal's mean IC has a
Newey-West $t$ below the hurdle**, whatever the best variation shows. Without that sentence, any result can be
explained away: too short a sample, the wrong weighting, a bad year for small companies.

## The caveat

Pre-registration does not make a result true, and it does not forbid curiosity. Its job is to keep two kinds of work
apart: the confirmatory test that the plan describes, and the exploration that suggests the next plan. A finding from
exploration is a hypothesis, not evidence. And a test that fails is a result, worth writing up: the firm learns as much
from an idea that did not survive as from one that did.
