# Confidence intervals

Thursley Global Equity's pitch book leads with one line: "+2.0% a year above the benchmark over 36 months." Eleanor
does not doubt the arithmetic. Her question is what range of *true* skill is consistent with that record: a
manager with no skill could produce three good years, and so could a manager with a great deal. A confidence
interval is the standard answer, and this lesson builds one, says exactly what it means, and shows when it fails.

Throughout, a fund's **active return** in period $t$ is $r^A_t = r^{\text{fund}}_t - r^{\text{index}}_t$, the
difference of the two simple returns. Its true mean is $\mu_A$, estimated by the sample mean $\hat\mu_A$; its
standard deviation, annualised, is the **tracking error**.

## From a sampling distribution to an interval

By the central limit theorem (B3.9), the sample mean of $n$ independent returns is approximately normal around the
true mean, with standard error $\sigma / \sqrt{n}$. So in 95% of samples, $\hat\mu$ lands within $1.96$ standard
errors of $\mu$. Turn that round: the interval

$$
\hat\mu \pm 1.96 \, \frac{\sigma}{\sqrt{n}}
$$

contains $\mu$ for 95% of the samples you might have drawn. The 95% is the **confidence level**; $1.96$ is the
normal quantile $z_{0.975}$, and for a level $1 - \alpha$ the multiplier is $z_{1 - \alpha/2}$.

## Small samples and the t distribution

The formula needs $\sigma$, which nobody knows. Replacing it by the sample standard deviation $\hat\sigma$
(`ddof=1`) adds a second source of error, and with few observations it matters. W. S. Gosset worked out the
exact consequence for normal data: $(\hat\mu - \mu) / (\hat\sigma / \sqrt{n})$ follows a **Student t distribution
with $n - 1$ degrees of freedom**, which has heavier tails than the normal (B3.4). The interval becomes

$$
\hat\mu \pm t_{n-1,\,1-\alpha/2} \, \frac{\hat\sigma}{\sqrt{n}}
$$

| $n$ | 5 | 12 | 36 | 252 | very large |
|---|---|---|---|---|---|
| $t_{n-1,\,0.975}$ | 2.776 | 2.201 | 2.030 | 1.969 | 1.960 |

```python
from scipy import stats

t = stats.t.ppf(0.975, df=n - 1)                       # the multiplier
low, high = mean - t * se, mean + t * se
stats.t.interval(0.95, n - 1, loc=mean, scale=se)      # the same interval, for checking
```

With 36 monthly observations the t multiplier is 2.03, 3.6% wider than the normal's; with five it is 42% wider.
Using 1.96 on a small sample gives an interval that covers the truth less often than it claims.

## Thursley's range

Thursley's 36 monthly active returns average $\hat\mu_A = 0.00166$ with $\hat\sigma_A = 0.0175$. The monthly
interval is $0.00166 \pm 2.030 \times 0.0175 / 6$, and annualising an arithmetic mean multiplies it, and both ends
of its interval, by 12:

$$
\text{annual } \mu_A \in (-5.1\%,\; 9.1\%) \quad \text{at 95\%}
$$

The record is consistent with a manager who loses 5% a year against the benchmark and with one who adds 9%. It
does not distinguish skill from its absence: zero is comfortably inside.

## Precision comes from years, not observations

Annualised, the standard error of a mean is the annual volatility over the square root of the number of years:

$$
\text{SE}_{\text{annual}} = \frac{m\,\sigma}{\sqrt{n}} = \frac{\sigma\sqrt{m}}{\sqrt{n / m}} = \frac{\sigma_{\text{annual}}}{\sqrt{T}}
$$

with $m$ periods a year and $T = n / m$ years. The frequency cancels: daily data has about 21 times as many
observations as monthly data over the same years, and gives almost the same interval for the mean. For Halberd
(HAEF) over the same three years, daily active returns give an interval 9.4 percentage points wide and monthly ones
10.6, the monthly one a little wider because 35 observations estimate $\sigma$ less well and need a larger t
multiplier. To halve the width you need four times the years.

## What the interval says, and what it does not

The 95% describes the **procedure**: across all the samples that might have been drawn, 95% of the intervals built
this way contain $\mu_A$. Once one interval has been computed, $\mu_A$ is either in it or not; the interval is not
a 95% probability statement about where $\mu_A$ lies (that is a Bayesian credible interval, lesson B4.11). In
practice:

- **An interval containing zero** says the record is consistent with no skill. It does not show the manager has
  none: absence of evidence is not evidence of absence.
- **An interval excluding zero** says the record would be unusual for a manager with no skill. It does not say the
  manager will outperform next year, nor by how much.
- **A narrow interval far from zero** can still be economically trivial: an edge of 0.1% a year, measured very
  precisely, does not pay a 1% fee.

## Where the theorem breaks

The interval rests on the CLT (B3.9) and inherits its limits. With few observations from a fat-tailed or skewed
distribution, the sample mean is not yet normal, and one extreme month can move both $\hat\mu$ and $\hat\sigma$.
With **dependent** returns, such as the smoothed monthly figures of a fund holding assets with no market price,
consecutive months repeat each other, the effective sample is smaller than $n$, and the interval is too narrow.
And a record that arrives in a pitch book was chosen because it looks good: an interval computed on a selected
sample inherits the selection, which no formula corrects.

## The caveat

A confidence interval measures one kind of uncertainty, sampling error, under assumptions about how the data were
generated. It says nothing about whether the past process will continue, and it is only as honest as the sample
it was given.
