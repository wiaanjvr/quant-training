# Sampling and inference

The firm has bought a database of global equity funds. Tobias ran one query on it: over 2016 to 2025, the average
fund beat its benchmark by 0.48% a year. That cannot be true of funds in general. Before costs, the investors in a
market together *are* the market, so their average return is the market's; after fees and trading costs, the
average actively managed pound must trail. If the database says otherwise, the database is not a fair picture of
funds in general, and this lesson is about how to tell what a sample can and cannot say about the thing it was
drawn from.

## Populations and samples

The **population** is everything you want to make a statement about: every global equity fund that existed in
those ten years. A **sample** is the part you observe. **Inference** is the step from one to the other, and it is
only as good as the way the sample was drawn. A random sample of funds would be representative on average. This
database is not random: it contains only the funds still open in 2026. A fund that performed badly lost its
investors and was closed or merged away, and when it went, its history left the database with it.

That is **survivorship bias**: the sample was selected on the very outcome being measured. Its relatives are just
as common in investment data. **Backfill bias** arises when a fund joins a database after a good start and brings
its flattering early record with it. **Look-ahead bias** arises when a backtest uses a list of companies chosen
with knowledge of the future, such as today's index members.

## Estimators

An **estimator** is a rule that turns a sample into a number: the sample mean, the sample median, the sample
standard deviation. Written $\hat\theta$, it estimates a population quantity $\theta$. Because the sample is random,
so is $\hat\theta$, and we judge the rule by how it behaves across all the samples it might have been given:

| Property | Definition | Meaning |
|---|---|---|
| Bias | $\mathbb{E}[\hat\theta] - \theta$ | does it aim at the right value? |
| Standard error | $\sqrt{\operatorname{Var}(\hat\theta)}$ | how far does it scatter? |
| Mean squared error | $\mathbb{E}[(\hat\theta - \theta)^2] = \text{bias}^2 + \text{SE}^2$ | both together |
| Consistency | $\hat\theta \to \theta$ as $n \to \infty$ | does more data fix it? |

The sample mean $\hat\mu$ is unbiased, with standard error $\sigma / \sqrt{n}$ (B3.9), and consistent by the law of
large numbers (B3.8). The variance that divides by $n$ is biased: on average it is $\frac{n-1}{n}\sigma^2$,
because the deviations are measured from $\hat\mu$, which sits closer to the sample than the true mean does.
Dividing by $n - 1$ removes that bias, which is the whole reason for `ddof=1`. Even then, the sample standard
deviation is slightly biased low (a square root of an unbiased estimate is not unbiased), but the bias fades as $n$
grows. One exception to `ddof=1`: when the "population" is a finite list you hold in full, such as the 782 days of
the index treated as everything that could happen, its own variance divides by $N$, because nothing about it is
being estimated.

Survivorship bias is a property of an estimator applied to a selected sample. The database average is a perfectly
good mean of the database; as an estimator of the average fund, it is biased, and no amount of extra data from the
same source removes the bias. It is not consistent.

## Sampling distributions

The distribution of $\hat\theta$ over repeated samples is its **sampling distribution**. You rarely get a second
sample from markets, but you can simulate one. Draw many samples at once as a `(trials, n)` array, one sample per
row, and apply the estimator along each row:

```python
rng = np.random.default_rng(20261201)
samples = rng.choice(returns, size=(10_000, 21))      # 10,000 months of 21 days, drawn with replacement
means = samples.mean(axis=1)                          # one estimate per sample
means.mean() - returns.mean()                         # bias: close to 0
means.std(ddof=1)                                     # standard error: close to returns.std() / sqrt(21)
```

Drawing with replacement from the observed days treats them as the population. For the index's daily returns, the
standard deviation of 21-day means is 0.00228, exactly $\sigma / \sqrt{21}$. The same arithmetic gives a sobering
result for the whole record: the annualised mean of 782 days, 5.6%, has a standard error of about 9.4% a year.
Three years of data barely locate an expected return at all.

## Simulating a survivor

A sampling distribution can also be built from a model of how the sample was made. Suppose no fund has any skill:
each year its return relative to the benchmark is $-f + \sigma_A Z$, with $f$ the fee, $\sigma_A$ the tracking
error and $Z$ standard normal. Close every fund whose cumulative shortfall passes 10%, and average the survivors:

```python
active = -0.01 + 0.05 * rng.standard_normal((300, 10))     # 300 funds, 10 years: no skill, 1% fees
alive = (active.cumsum(axis=1) >= -0.10).all(axis=1)        # never closed
active[alive].mean()                                        # positive, although every fund trails on average
```

The survivors beat their benchmarks, because the funds that did not were removed. The size of that effect, under a
model you can state, is what the database's 0.48% should be compared with.

## The caveat

Simulation answers "what would this rule produce if the world worked like my model?". It cannot tell you that the
world works like your model. The no-skill benchmark depends on the fee, the tracking error and the closure rule
you assume, and real closures follow outflows, mergers and fashion as well as performance. The honest statement is
conditional: under these assumptions, survivorship alone would produce this much apparent outperformance.
