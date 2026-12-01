# Permutation tests

Tobias's dividend idea (B4.4) was tested with Welch's t-test, and he is the first to admit that the data mock the
test's assumptions. In the FY2023 cohort one raiser, Arden Motors, returned 217%; the cohort's returns have a
skewness of 2.75; and companies in the same sector raised or held together, Real Estate and Consumer Staples all
raising, Energy and Materials none. He wants a test that assumes almost nothing. A **permutation test** assumes one
thing only, and this lesson is mostly about that one thing.

## The idea

If raising a dividend made no difference, the labels "raised" and "did not" would be arbitrary tags on 54 returns.
Any other assignment of the same number of tags would have been just as likely. So:

1. compute the statistic on the real labels, say the raisers' mean return minus the others';
2. shuffle the labels many times, recomputing the statistic each time;
3. the p-value is the share of shuffles whose statistic is at least as extreme as the real one.

No normal distribution, no CLT, no variance formula: the null distribution is built from the data themselves.

```python
pooled = np.concatenate([raisers, others])
rows = rng.permuted(np.tile(pooled, (n_perm, 1)), axis=1)      # each row a random shuffle
gaps = rows[:, :len(raisers)].mean(axis=1) - rows[:, len(raisers):].mean(axis=1)
p = (1 + np.sum(np.abs(gaps) >= abs(observed) - 1e-12)) / (n_perm + 1)
```

Two details in the last line. "At least as extreme", for a two-sided test of a statistic centred on zero, means
$|T^*| \ge |T_{\text{obs}}|$, with a hair's tolerance so that ties from floating-point arithmetic count. And the
$+1$ in numerator and denominator counts the real labelling as one of the permutations, which it is: the p-value
can then never be 0, and a test at level $\alpha$ rejects a true null no more than $\alpha$ of the time. With few
observations every distinct relabelling can be listed and the p-value is exact; with 54 companies there are far too
many, and 20,000 random shuffles estimate it with a Monte Carlo standard error of $\sqrt{p(1 - p) / 20{,}000}$.

## Tobias's cohorts, again

| Cohort | Statistic | Observed gap | Welch p | Permutation p |
|---|---|---|---|---|
| FY2023 | difference in means | $+0.086$ | 0.42 | 0.48 |
| FY2023 | difference in medians | $+0.058$ | | 0.57 |
| FY2023 without Arden Motors | difference in means | $+0.017$ | 0.83 | 0.82 |
| FY2024 | difference in means | $-0.099$ | 0.26 | 0.29 |
| FY2024 | difference in medians | $-0.171$ | | 0.047 |

The statistic is yours to choose, which is the permutation test's great freedom and its great temptation. A
median ignores one 217% return; a mean does not. But choose it **before** looking. FY2024's median gap is "significant"
at 0.047, and it is one of four tests (two cohorts, two statistics): Holm's first threshold for four tests is
$0.05 / 4 = 0.0125$ (B4.5), and 0.047 does not pass it.

## Exchangeability: what may be shuffled

A permutation test is valid when, under the null hypothesis, the observations are **exchangeable**: their joint
distribution is unchanged by the shuffle. Everything rests on choosing the shuffle that the null makes harmless.

- **Two independent groups**: shuffle the group labels.
- **Paired data**, such as a fund and its benchmark in the same months: shuffling across months would break the
  pairs. Under the null of no difference, each month's active return is as likely to be positive as negative, so flip
  each month's **sign** at random instead. This is the **sign-flip test**, and it assumes the active returns are
  symmetric about zero under the null and independent across months.
- **Groups within strata**: if raisers cluster in sectors whose returns differ, shuffling across the whole universe
  mixes a sector effect into the null. Shuffle the labels **within each sector** instead, keeping every sector's
  number of raisers fixed. Compare within sectors too: subtract each sector's mean return before taking the
  difference in means, so that the statistic is centred on zero when the null holds. A raw difference keeps the
  sectors' imbalance in every shuffle, so its null distribution sits off centre and the test barely sees a shift in
  one direction. For FY2024 the stratified shuffle moves the p-value from 0.29 to about 0.11 with the raw
  difference, and to about 0.047 with the centred one.
- **Time series**: shuffling days destroys autocorrelation and volatility clustering. Days are not exchangeable, and
  a test that shuffles them is too confident; blocks (B4.9) or other designs are needed.

For Halberd's 35 monthly active returns, the sign-flip test gives $p = 0.80$, the same as the one-sample t-test:
when a t-test's assumptions are reasonable, the two agree. The permutation test earns its keep when they are not.

## Permutation or bootstrap?

| | Bootstrap (B4.9) | Permutation test |
|---|---|---|
| question | how uncertain is this estimate? | could this result arise if the null were true? |
| resamples | with replacement, from the data as they are | without replacement, after imposing the null |
| output | a standard error or an interval | a p-value |

## The caveat

"Assumes almost nothing" is not "assumes nothing". Exchangeability is an assumption about how the data were
generated, and a wrong shuffle gives a wrong p-value as confidently as a wrong formula. And a permutation p-value
answers the same narrow question as any other: it says nothing about the size of an effect, its persistence, or
the tests that were tried and not reported.
