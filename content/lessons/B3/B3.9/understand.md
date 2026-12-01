# The Central Limit Theorem

Oriel Capital wants to manage money for the firm's families. Its pitch is 36 months of returns against its
benchmark: the fund beat it by 0.41% a month on average, about 4.9% a year, and the presentation calls that proof
of skill. Tobias calls it 36 numbers. An average of 36 noisy months is itself a random variable: run the same
manager through a different three years and it would come out differently. How differently is the question, and
the Central Limit Theorem is the tool that answers it.

## The standard error of the mean

Write $X_i$ for the excess return in month $i$, the fund's return less the benchmark's, with mean $\mu$ and standard
deviation $\sigma$. Lesson B3.8 showed that if the months are independent, the average $\bar X_n$ has standard
deviation

$$
\text{SE}(\bar X_n) = \frac{\sigma}{\sqrt{n}} \approx \frac{\hat\sigma}{\sqrt{n}}
$$

the **standard error of the mean**, with $\hat\sigma$ the sample standard deviation (`ddof=1`). Oriel's excess
returns have $\hat\sigma = 0.0176$ a month, so the standard error of their 36-month average is
$0.0176 / 6 = 0.0029$. The average, 0.0041, is 1.4 standard errors from zero. Quadrupling the record halves the
standard error; it does not shrink it by four.

## The theorem

The standard error says how spread out $\bar X_n$ is. The **Central Limit Theorem** says what shape it has. If the
$X_i$ are independent and identically distributed, with mean $\mu$ and finite variance $\sigma^2$, then as $n$ grows

$$
\frac{\bar X_n - \mu}{\sigma / \sqrt{n}} \;\longrightarrow\; \mathcal{N}(0, 1)
$$

in distribution, **whatever the shape of the distribution of the $X_i$**. Months may be skewed, lumpy or
fat-tailed; their average still becomes normal, with mean $\mu$ and standard deviation $\sigma/\sqrt{n}$. That is
why a normal distribution appears so often in finance even though daily returns are not normal (lesson B3.4): many
quantities are sums or averages.

It turns questions about averages into normal probabilities. If Oriel had no skill at all, $\mu = 0$, and the same
volatility, how often would 36 months produce an average of 0.0041 or more?

$$
P(\bar X_{36} \ge 0.0041) \approx 1 - \Phi\!\left(\frac{0.0041 - 0}{0.0176 / 6}\right) = 1 - \Phi(1.39) \approx 0.08
$$

About one manager in twelve, from luck alone. The firm meets far more than twelve managers a year, and the ones who
come to pitch are the ones with good records. Turned round, the same arithmetic says how long a record would have
to be before an average this size sat two standard errors from zero: $n \ge (2\hat\sigma / \bar x)^2 = 74.01$, so
75 months, more than six years.

The widget above draws many samples of size $n$ from a parent distribution, averages each, and plots the averages
against $\mathcal{N}(\mu, \sigma^2 / n)$. Try the exponential at $n = 1$, 5 and 30, then the rare-event Bernoulli.

## What the theorem does not promise

**Speed.** The theorem is about a limit. How close to normal the average is at $n = 36$ depends on the parent. If
the parent has skewness $\gamma$ and excess kurtosis $\kappa$, the mean of $n$ independent draws has skewness
$\gamma / \sqrt{n}$ and excess kurtosis $\kappa / n$. A strategy that earns a little most months and loses 15% in
about one month in thirty has skewness near $-5.5$; its 36-month average still has skewness near $-0.9$, and it can
never land more than two standard errors above its mean, which the normal approximation says happens 2.3% of the
time. Rare events and fat tails make convergence slow.

**Finite variance.** The theorem needs $\sigma^2 < \infty$. A Student $t$ with 3 degrees of freedom qualifies, if
slowly. A Pareto with tail index $\alpha = 1.5$ does not: its mean exists, its variance does not, and its averages
never become normal. Their spread shrinks like $n^{1/\alpha - 1} = n^{-1/3}$ rather than $n^{-1/2}$, and
$\hat\sigma / \sqrt{n}$ is not a standard error of anything.

**Independence.** Without it the standard error formula itself is wrong. The variance of an average is a double
sum over every pair of months (lesson B3.7):

$$
\operatorname{Var}(\bar X_n) = \frac{1}{n^2} \sum_{i=1}^{n} \sum_{j=1}^{n} \operatorname{Cov}(X_i, X_j)
$$

If each month is correlated with the last with coefficient $\phi$, and the correlation fades by a factor $\phi$
each month further apart, this is about $\frac{\sigma^2}{n} \cdot \frac{1 + \phi}{1 - \phi}$. Funds that hold
illiquid assets, valued at stale or smoothed prices, show exactly this: one month's mark carries into the next.
Oriel's monthly excess returns have a lag-one correlation of 0.38, so the honest standard error is
$\sqrt{1.38 / 0.62} \approx 1.5$ times the naive one, about 0.0044, and the average is less than one standard error
from zero.

## The caveat

The theorem describes the uncertainty of an average from a sample that behaves like independent draws from a
stable distribution. It does not make 36 months of one market a fair sample of the next 36, and it says nothing
about the managers who did not come to pitch. Lessons B4.3 and B4.4 build intervals and tests on these foundations;
the first step is always to report an average with its standard error.
