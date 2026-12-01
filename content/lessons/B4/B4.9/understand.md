# Bootstrap methods

Ingrid Solberg sets limits on how far a manager may fall before the firm reviews the holding, and she has a problem
with Halberd. Its worst drawdown over the last three years was $-24.9\%$, from a peak in January 2024 to a trough
in May. Is that what Halberd is like, or one draw from a much wider range? For a mean, B4.3 gave a formula for the
standard error. For a worst drawdown there is no formula at all. The bootstrap replaces the formula with
computation.

## The idea

The sampling distribution of a statistic (B4.2) is how it would vary across all the samples that might have been
drawn. We have one sample. The **bootstrap** treats that sample as a stand-in for the population: draw $n$
observations from it **with replacement**, compute the statistic, and repeat thousands of times. The spread of
those values estimates the statistic's sampling distribution.

```python
rng = np.random.default_rng(20261201)
n = len(x)
idx = rng.integers(0, n, size=(5_000, n))     # one resample per row: shape (trials, items)
means = x[idx].mean(axis=1)                   # the statistic, once per row, vectorised
means.std()                                   # the bootstrap standard error of the mean
```

For Halberd's mean daily return, where a formula exists, the two agree: the bootstrap standard error is 0.000411
and $\hat\sigma / \sqrt{n} = 0.000403$ (with $\hat\sigma$ on $n$ in the denominator, as the bootstrap's own
population uses). That agreement is the reason to trust the method where no formula exists. Indexing with a
`(trials, n)` array of positions, as above, computes every resample at once; a loop over resamples is far slower.

## Bootstrap confidence intervals

The simplest interval is the **percentile interval**: the middle $1 - \alpha$ of the bootstrap values.

$$
\left(\hat\theta^*_{(\alpha/2)},\; \hat\theta^*_{(1-\alpha/2)}\right)
$$

where $\hat\theta^*_{(q)}$ is the $q$ quantile of the bootstrap values of the statistic $\hat\theta$.
`np.quantile(values, [0.025, 0.975])` gives a 95% interval. For Halberd's mean return it matches the t-interval
of B4.3 closely, about $-15\%$ to $+25\%$ a year either way. The percentile interval is honest when the bootstrap
distribution is roughly centred on the estimate; when it is strongly skewed or offset, other bootstrap intervals
(basic, studentised, BCa) correct for that, at the price of more computation.

## Dependent data: the block bootstrap

Resampling single days assumes the days are independent, and returns are not quite. Their signs barely repeat (lag-1
autocorrelation 0.02 for Halberd), but their sizes do: the autocorrelation of absolute returns is 0.28, because
volatile days arrive in clusters, and a bear market is a run of bad days. Resampling single days scatters those
runs across the three years, and a drawdown, which is precisely a run of bad days, comes out too mild.

The **block bootstrap** resamples blocks of consecutive days instead. In the **circular** version, each resample
joins $\lceil n / b \rceil$ blocks of $b$ days, each starting at a day drawn uniformly from the whole sample and
wrapping round from the last day to the first, then cuts the result to $n$ days. Within a block the original
dependence survives; only the joins are random. The block length is a judgement: long enough to hold the
dependence (a month, 21 days, is common for daily returns), short enough that there are many distinct blocks.

```python
k = -(-n // block)                                      # ceil(n / block)
starts = rng.integers(0, n, size=(n_boot, k))
idx = (starts[:, :, None] + np.arange(block)) % n      # each block wraps round the end
idx = idx.reshape(n_boot, k * block)[:, :n]
```

## Halberd's worst drawdown

With 5,000 resamples of Halberd's 782 daily returns, the worst drawdown of each resampled three years gives:

| Resampling | Median | 90% range | Share at or below $-30\%$ |
|---|---|---|---|
| single days | $-26.5\%$ | $-46.4\%$ to $-15.2\%$ | 36% |
| blocks of 21 days | $-28.2\%$ | $-49.6\%$ to $-16.1\%$ | 44% |

Keeping the bad weeks together makes deep drawdowns more likely, as it should. And the observed $-24.9\%$ is not
special: three years of days like Halberd's could easily have produced a fall of 15% or one of 45%.

How to read that range matters. A drawdown is a statement about one path, so its bootstrap range answers "what worst
drawdowns could three years of days like these have produced?", which is exactly Ingrid's question about limits. It
is not a precise interval around a fixed true value, and bootstrap intervals for extremes like this one are known
to be rough.

## The caveat

The bootstrap can only reshuffle what happened. It cannot produce a day worse than the worst one in the sample, a
crisis that unfolds over longer than a block (bad blocks are joined only by chance), or a regime the three years
never saw; Halberd's record holds one bear market. A
bootstrap range is the range implied by these three years, and it is too narrow for anything the three years did
not contain.
