# Hypothesis testing and p-values

Tobias has a belief he would like to act on: companies that raise their dividend go on to outperform over the
following year. He has looked at last year's evidence and it agrees with him. In the research universe, the
companies that raised their FY2023 dividend returned 10.6% over the following year, and those that did not
returned 2.0%. Before the idea goes anywhere near a client portfolio, Eleanor wants it tested properly: is an
8.6-point gap evidence of anything, or the kind of gap that chance produces all the time?

## Null and alternative

A test starts by stating what "nothing is going on" would mean, the **null hypothesis** $H_0$, and what the claim
is, the **alternative** $H_1$. Writing $\mu_R$ and $\mu_O$ for the true mean one-year returns of raisers and of
the others:

$$
H_0: \mu_R = \mu_O \qquad H_1: \mu_R \ne \mu_O
$$

That alternative is **two-sided**: a gap in either direction counts against the null. A **one-sided**
alternative, $\mu_R > \mu_O$, is legitimate only if it was chosen before the data were seen and a gap the other
way would genuinely be treated as no evidence. Choosing the side after looking halves the p-value without adding
any evidence. The firm's convention is two-sided, with a **significance level** $\alpha = 0.05$, unless the
business problem says otherwise.

## The test statistic

A test reduces the data to one number whose distribution under $H_0$ is known. For a mean, it is the estimate's
distance from the null value in standard errors. The **one-sample t statistic** for $H_0: \mu = \mu_0$ is

$$
t = \frac{\hat\mu - \mu_0}{\hat\sigma / \sqrt{n}}
$$

which, for independent normal data, follows a t distribution with $n - 1$ degrees of freedom under $H_0$. For two
groups with possibly different spreads, the **Welch two-sample t statistic** is

$$
t = \frac{\hat\mu_1 - \hat\mu_2}{\sqrt{\hat\sigma_1^2 / n_1 + \hat\sigma_2^2 / n_2}}, \qquad
\nu = \frac{\left(\hat\sigma_1^2 / n_1 + \hat\sigma_2^2 / n_2\right)^2}{\dfrac{(\hat\sigma_1^2 / n_1)^2}{n_1 - 1} + \dfrac{(\hat\sigma_2^2 / n_2)^2}{n_2 - 1}}
$$

with $\nu$, usually not a whole number, its approximate degrees of freedom. The older **pooled** t-test assumes the
two groups share one variance. When they do not, and the smaller group is the more volatile, it rejects a true
null far more often than 5% of the time, which is why the firm uses Welch's version.

## The p-value, precisely

The **p-value** is the probability, computed as if $H_0$ were true, of a test statistic at least as extreme as the
one observed. Two-sided, "at least as extreme" means at least as far from zero in either direction:

$$
p = P\big(|T_\nu| \ge |t_{\text{obs}}|\big) = 2\,P\big(T_\nu \ge |t_{\text{obs}}|\big)
$$

```python
from scipy import stats

p = 2 * stats.t.sf(abs(t_obs), df)                 # sf(x) = 1 - cdf(x), accurate far into the tail
stats.ttest_ind(raisers, others, equal_var=False)   # Welch's test, for checking your own
```

For the FY2023 cohort, $t = 0.81$ on 51.8 degrees of freedom, and $p = 0.42$. If raising a dividend made no
difference at all, a gap at least this many standard errors from zero, in one direction or the other, would turn up in about 42% of
cohorts like this one. The result is not significant at 5%.

A p-value is **not** the probability that the null hypothesis is true. It is a probability of data given a
hypothesis, $P(\text{data this extreme} \mid H_0)$, and B3.3 showed how different that can be from
$P(H_0 \mid \text{data})$. Suppose one in ten of the ideas research tests is real, tests catch a real effect half
the time, and $\alpha = 0.05$. Then of every 1,000 ideas, 50 are significant because they are real and 45 because
of chance: only about 53% of significant results are true discoveries, although each one has $p < 0.05$.

## Two ways to be wrong

| | $H_0$ true | $H_0$ false |
|---|---|---|
| Reject $H_0$ | **Type I error** (false positive), probability $\alpha$ | correct; the probability is the **power** |
| Do not reject | correct | **Type II error** (false negative) |

Lowering $\alpha$ buys fewer false positives with more false negatives. With 54 noisy one-year returns, a test
can miss a real effect of several points a year; lesson B4.5 measures how often.

## Intervals and tests are the same calculation

A two-sided test at level $\alpha$ rejects $H_0: \mu = \mu_0$ exactly when the $1 - \alpha$ confidence interval
(B4.3) excludes $\mu_0$. FY2023's 95% interval for the gap is $(-12.6\%, 29.8\%)$: it contains zero, so $p > 0.05$,
and it shows what the p-value hides, that the data are consistent with raisers lagging by twelve points or leading
by thirty.

## What the test assumes

The t-test treats each company's return as an independent draw, and relies on the CLT to make the means close to
normal. Neither is comfortable here. Sixty companies in one market over one year share the same market and
sector moves, so their returns are not independent. And one raiser, Arden Motors, returned 217%; without it the
raisers' mean falls from 10.6% to 3.7%. A result that one company can create or destroy is fragile whatever its
p-value. Lesson B4.10 builds a test that assumes far less.

## The caveat

The next cohort, FY2024, reversed the gap: raisers returned 9.9 points *less* than the others ($p = 0.26$). Neither
year is significant, and the two together are what noise looks like. Not rejecting $H_0$ does not prove it: with
this little data, a real but modest effect would usually go undetected. And a significant result would not be
an important one until its size, its cost and its persistence had been weighed too.
