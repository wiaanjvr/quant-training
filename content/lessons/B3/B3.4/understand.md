# Random variables and probability distributions

On 12 March 2024 the Vale & Harrow universe index fell 4.55% in a day. The risk report models a day's return
on the index as normally distributed, with the mean and standard deviation of the three years of returns the
firm holds, and on that model a day that bad should come about **once in 660 years**. In those same three years
it has happened **three times**. Either the firm has been extraordinarily unlucky, or the model is wrong in a
specific, measurable way. This lesson gives you the language to say which.

## Random variables

A **random variable** is a number whose value depends on the outcome: tomorrow's return on the index, the number
of losing days next month, the dividend a holding pays. Write the variable in capitals, $X$, and a particular
value in lower case, $x$. A random variable is **discrete** if it takes separate values you could list (a count
of days, a number of dividend cuts) and **continuous** if it can take any value in a range (a return).

## Describing a distribution: pmf, pdf, cdf and quantiles

| Function | Definition | Meaning |
|---|---|---|
| pmf (discrete) | $p_X(x) = P(X = x)$ | probability of each value; they add up to 1 |
| pdf (continuous) | $P(a \le X \le b) = \int_a^b f_X(x)\,dx$ | density: area under it is probability; $f_X(x)$ itself is not a probability |
| cdf | $F_X(x) = P(X \le x)$ | probability of $x$ or less; rises from 0 to 1 |
| quantile | $F_X^{-1}(q)$ | the value with probability $q$ below it |

For a continuous variable $P(X = x) = 0$ for every single $x$, which is why tail questions are always about
ranges: $P(X \le -0.0455)$, not $P(X = -0.0455)$. The quantile answers the reverse question. The 1% quantile of
a day's return is the loss exceeded on one day in a hundred, which is what a one-day 99% value at risk reports.

`scipy.stats` (lesson A3.11) gives every distribution the same methods:

```python
from scipy import stats

day = stats.norm(loc=mean, scale=sd)      # scale is the standard deviation, not the variance
day.cdf(-0.0455)                          # P(X <= -0.0455), the left tail
day.ppf(0.01)                             # the 1% quantile
day.sf(0.03)                              # P(X > 0.03), the right tail: 1 - cdf, computed accurately
count = stats.binom(n=782, p=0.002)
count.pmf(3), count.sf(2)                 # P(K = 3) and P(K >= 3)
```

## A small family that does most of the work

| Distribution | Models | scipy |
|---|---|---|
| Bernoulli$(p)$ | one yes-or-no event: a cut, a default, a bad day | `stats.bernoulli(p)` |
| Binomial$(n, p)$ | the number of events in $n$ independent tries with the same $p$ | `stats.binom(n, p)` |
| Poisson$(\lambda)$ | counts of rare events at an average rate $\lambda$; close to a binomial with $\lambda = np$ when $p$ is small | `stats.poisson(lam)` |
| Normal $\mathcal{N}(\mu, \sigma^2)$ | symmetric, thin-tailed: the textbook model for a day's return | `stats.norm(mu, sigma)` |
| Lognormal | a quantity whose logarithm is normal: a price relative, which can never fall below zero | `stats.lognorm(s, scale=np.exp(m))` with $\ln X \sim \mathcal{N}(m, s^2)$ |
| Student $t_\nu$ | like the normal, with heavier tails; fewer degrees of freedom $\nu$ mean fatter tails | `stats.t(df, loc, scale)` |

Each has its own parameters, and the lognormal's are those of $\ln X$, not of $X$. Getting a parameter wrong
(a variance where scipy wants a standard deviation) produces a confident wrong answer, so check one value you
can verify by hand.

## The normal model's verdict

Fit a normal to the index's 782 daily returns (mean $\hat\mu$ and sample standard deviation $\hat\sigma$, with
`ddof=1`). The 12 March loss sits 4.38 standard deviations below the mean, and

$$
P(X \le -0.0455) = \Phi\!\left(\frac{-0.0455 - \hat\mu}{\hat\sigma}\right) \approx 6.0 \times 10^{-6}
$$

where $\Phi$ is the standard normal cdf. With 252 trading days a year (the firm's convention), that is once in
$1 / (252 \times 6.0 \times 10^{-6}) \approx 660$ years. The number of such days in 782, if days were
independent, is a binomial count $K$ with $P(K \ge 3) \approx 1.7 \times 10^{-8}$. The data has not merely
disagreed with the model; it has made it untenable.

## Fat tails

Daily returns have **fat tails**: extreme days are far more common than a normal distribution with the same
mean and spread allows, and quiet days are more common too. A Student $t$ fitted to the same returns
(`stats.t.fit(returns)`) has about 3.7 degrees of freedom and gives the 12 March loss a probability of about
0.002 a day, once every two years or so; the data says three in three years.

| One day in... | Normal | Student $t$ | Data |
|---|---|---|---|
| 100 (1% quantile) | -2.41% | -2.84% | -2.65% |
| 1,000 (0.1% quantile) | -3.21% | -5.68% | -5.61% |

At 1% the models nearly agree; at 0.1% the normal misses by a factor of almost two. Fat tails hide in the tails,
which is exactly where risk lives. They also break the z-score rule of lesson A3.7: under a normal, 2 days in
782 should lie more than 3 standard deviations from the mean, and the index has 10. Lesson B3.6 measures
tail weight directly with kurtosis.

To simulate fat-tailed days, draw from the fitted $t$ with your own generator:
`stats.t.rvs(df, loc, scale, size=(years, 252), random_state=rng)`.

## The caveat: tails come in clusters

Two of the three bad days were a week apart, on 26 November and 3 December 2025, inside one high-volatility
spell. Volatility clusters: a violent day makes another more likely soon after. A binomial count assumes
independent days, and even the $t$ assumes each day is drawn afresh, so both understate how bunched the
disasters are. And three events in three years is thin evidence for any tail model. What the data does
establish is negative: the normal model's "once in 660 years" was never a fact about markets, only a property
of the normal curve.
