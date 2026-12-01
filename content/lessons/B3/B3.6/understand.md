# Variance and standard deviation

Two equity funds are on the firm's buy list, the Penhallow Global Equity Fund and the Cobham Enhanced Income
Fund. Both fact sheets lead with the same figure: an expected return of 6% a year. Research's scenarios say the
two are nothing alike. Cobham's outcomes are spread twice as widely, and its spread is lopsided: most years are
good, and a few are very bad. The fact sheets show neither, because an expected value summarises where a
distribution sits and says nothing about its shape. This lesson measures the shape.

## Variance

Write $\mu = \mathbb{E}[X]$ for the mean of a random variable $X$. The **variance** is the expected squared
distance from the mean:

$$
\operatorname{Var}(X) = \mathbb{E}\big[(X - \mu)^2\big] = \sum_x (x - \mu)^2\, p_X(x)
$$

It is an expectation of a function of $X$, so LOTUS (lesson B3.5) computes it: weigh each squared deviation by
its probability. Expanding the square gives a second form, $\operatorname{Var}(X) = \mathbb{E}[X^2] - \mu^2$,
which is shorter to write and worse to compute: it subtracts two nearly equal numbers, and when the mean is large
against the spread (prices rather than returns) rounding error eats the answer. Use the deviations.

The **standard deviation** $\sigma = \sqrt{\operatorname{Var}(X)}$ is in the units of $X$ itself. A return's
variance is in "squared decimals", which nobody can picture; its standard deviation, 0.077, is a return.

| Penhallow return | -0.10 | 0.00 | 0.06 | 0.12 | 0.19 |
|---|---|---|---|---|---|
| Probability | 0.10 | 0.20 | 0.35 | 0.25 | 0.10 |

| Cobham return | -0.46 | -0.15 | 0.08 | 0.12 | 0.16 |
|---|---|---|---|---|---|
| Probability | 0.05 | 0.10 | 0.30 | 0.35 | 0.20 |

Both means are 0.06. The standard deviations are 0.077 and 0.146.

```python
values = np.array([-0.10, 0.00, 0.06, 0.12, 0.19])
probs = np.array([0.10, 0.20, 0.35, 0.25, 0.10])
mu = (values * probs).sum()                      # 0.06
var = ((values - mu) ** 2 * probs).sum()         # 0.00587
sd = np.sqrt(var)                                # 0.0766
```

## Properties

For constants $a$ and $b$,

$$
\operatorname{Var}(aX + b) = a^2 \operatorname{Var}(X), \qquad \sigma_{aX + b} = |a|\,\sigma_X
$$

Adding a constant moves every outcome by the same amount and leaves the spread alone. Scaling multiplies it. A
fund that borrows to hold 1.5 times its capital in the index, at a fixed cost of borrowing, has 1.5 times the
index's standard deviation; the fixed cost lowers its mean and does nothing to its risk.

For **independent** random variables the variances add: $\operatorname{Var}(X + Y) = \operatorname{Var}(X) +
\operatorname{Var}(Y)$. Lesson B3.7 shows what happens when they are not independent, which is where
diversification comes from.

## The square-root-of-time rule

A week's return is close to the sum of five daily returns. If the days are independent and each has standard
deviation $\sigma$, the variance of the sum of $h$ days is $h\sigma^2$, so its standard deviation is

$$
\sigma_h = \sigma \sqrt{h}
$$

The mean grows like $h$; the standard deviation only like $\sqrt{h}$. That is why the firm annualises a daily
standard deviation by multiplying by $\sqrt{252}$ (lesson A3.5), and why the risk system turns a one-day figure
into a ten-day one with $\sqrt{10}$. (For simple returns the sum is an approximation to the compounded return;
for daily moves of a per cent or two it is a close one.)

The rule rests on two assumptions, and they are different:

- **For the variance**, the days must be uncorrelated: a rise must not make tomorrow's rise more or less likely.
  The firm's index passes this test: the correlation between one day's return and the next is 0.02.
- **For anything beyond the variance**, such as a ten-day loss quantile, the days must be independent and
  identically distributed, and even then a quantile scales by $\sqrt{h}$ exactly only for normal days: a sum of
  independent fat-tailed days is less fat-tailed than one day, as the next section shows. The index fails the
  independence test. The correlation between one day's *size* of move,
  $|r_t|$, and the next is 0.31: violent days come in spells. In research's regimes the index's annualised
  volatility was 11% in calm markets and 37% in high-volatility ones.

Volatility clustering has two consequences. A standard deviation measured in a calm spell and scaled by
$\sqrt{252}$ describes the calm spell, not the year ahead. And multi-day returns stay fat-tailed, as the next
section measures.

## Skewness and kurtosis

Two more expectations describe the shape. The **skewness** is the standardised third moment, and the
**excess kurtosis** the standardised fourth moment less 3:

$$
\gamma = \frac{\mathbb{E}\big[(X - \mu)^3\big]}{\sigma^3}, \qquad
\kappa = \frac{\mathbb{E}\big[(X - \mu)^4\big]}{\sigma^4} - 3
$$

Cubing keeps the sign, so a long left tail makes $\gamma$ negative: Cobham's is -2.47, Penhallow's -0.40. The
fourth power is dominated by the most extreme outcomes, and a normal distribution has kurtosis exactly 3, so
$\kappa > 0$ means fatter tails than a normal with the same standard deviation. Cobham's excess kurtosis is 5.5.

From data, the firm uses the sample standard deviation with `ddof=1` (pandas' default; numpy's is `ddof=0`), and
the plain moment estimators that `scipy.stats.skew(x)` and `scipy.stats.kurtosis(x)` compute with their
defaults: replace each expectation by an average over the sample, dividing by $n$. pandas' `.skew()` and
`.kurt()` apply small-sample corrections and give slightly different numbers, so say which you used.

If days were independent and identical, the excess kurtosis of an $h$-day return would be $\kappa / h$: tails
fade as days are added. The index's daily excess kurtosis is 4.26, so five-day returns should show about 0.85.
They show 4.13. Shuffle the same days into a random order, which destroys the clustering, and the five-day
figure falls to about 0.8.

A robust check needs no fourth powers at all. For a normal distribution, $1.4826$ times the median absolute
deviation estimates $\sigma$ (lesson A3.7). On fat-tailed data the standard deviation, inflated by the extreme
days, comes out larger: for the index the ratio is about 1.3.

## The caveat

Moments estimated from three years of data are themselves uncertain, the higher ones most of all: a single day
can move a sample kurtosis by a whole unit. A scenario table's moments are as good as the scenarios. And the
standard deviation treats a surprise gain like a surprise loss, which no client does. Report the spread and the
shape next to the average, and say where they came from.
