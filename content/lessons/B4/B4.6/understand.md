# Correlation

A client's favourite share is Stanmore Construction (STC), and a broker has sent her a note: over the last three
years, STC's share price and the price of Brent crude have had a correlation of 0.87. The note suggests watching
oil to anticipate the share. Both prices simply drifted down for three years, STC from GBP 14.69 to 10.82 and Brent
from USD 87 to 54. Camille wants to know whether 0.87 means anything. Answering her needs four ideas: what a
correlation measures, which series to correlate, how uncertain a correlation is, and what else can produce one.

## Pearson's correlation

For paired observations $(x_i, y_i)$, the sample correlation is the sample version of $\rho$ from B3.7:

$$
r = \frac{\sum_i (x_i - \bar x)(y_i - \bar y)}{\sqrt{\sum_i (x_i - \bar x)^2 \, \sum_i (y_i - \bar y)^2}}
$$

It lies between $-1$ and $1$ and measures how closely the points follow a straight line. It does not care about
units or about the slope's steepness, and it is blind to relationships that are not linear. Because every term is
a product of deviations, a single extreme point can dominate it: replace one of STC's daily returns with a
mistyped 990% and its return correlation with Brent falls from 0.20 to 0.03.

## Spearman's rank correlation

**Spearman's** $r_s$ is Pearson's correlation computed on the **ranks** of the data instead of the values, with tied
values given the average of the ranks they span. It measures how consistently one series rises when the other does,
in any monotonic way, and an extreme value can only ever take the top rank. With the mistyped return, Spearman's
correlation barely moves (0.19). When Pearson and Spearman disagree sharply, look for outliers or a curved
relationship before you believe either.

```python
from scipy import stats

stats.pearsonr(x, y).statistic, stats.spearmanr(x, y).statistic     # for checking your own
stats.rankdata([0.3, 0.1, 0.3, 0.7])                                 # [2.5, 1.0, 2.5, 4.0]: ties share their ranks
```

## Levels or changes?

The broker correlated **price levels**. Any two series that trend over the same period have a high level
correlation, whether or not they have anything to do with each other: two independent random walks with drift
routinely show correlations above 0.8. What an investor cares about is whether the two **move together**, which is
a statement about returns. STC's and Brent's daily returns have a correlation of 0.20. Dunmore Pharma makes the
point more sharply: its price level has a correlation of $-0.72$ with Brent, because one rose while the other fell,
and its daily returns a correlation of $+0.11$. Correlate changes, not levels.

## How uncertain is a correlation?

For independent pairs, Fisher's transformation $z = \operatorname{artanh}(r)$ is close to normal with standard error
$1 / \sqrt{n - 3}$. Build the interval on that scale and transform back:

$$
\tanh\!\left(\operatorname{artanh}(r) \pm \frac{z_{1-\alpha/2}}{\sqrt{n - 3}}\right)
$$

The interval is not symmetric around $r$, because correlations cannot pass $\pm 1$. With 782 daily returns,
STC-Brent's 0.20 has a 95% interval of $(0.13, 0.27)$, and the two-sided test of $\rho = 0$ (a t-test with $n - 2$
degrees of freedom, which `pearsonr` reports) gives $p \approx 2 \times 10^{-8}$: significant at 5% by a wide margin.
The return correlation is real. It is also
small: a correlation of 0.2 means oil's moves account for about 4% of the variance of STC's ($r^2 = 0.04$).

## Common causes

A real correlation need not be a direct link. STC and Brent both move with the market: their returns have
correlations of 0.59 and 0.34 with the firm's index. The **partial correlation** asks what is left once a third
series $z$ is held fixed:

$$
r_{xy \cdot z} = \frac{r_{xy} - r_{xz}\, r_{yz}}{\sqrt{(1 - r_{xz}^2)(1 - r_{yz}^2)}}
$$

For STC and Brent given the index, it is $-0.006$. Every bit of the 0.20 is the market moving both. Watching oil
tells the client nothing about STC that watching the market does not. A correlation is evidence of association;
causation needs a mechanism, and a common cause is the first thing to rule out.

## Correlations move

Correlation is not a constant of nature. A rolling 63-day correlation (`a.rolling(63).corr(b)`) traces how it
changes, and in the firm's data the average pairwise correlation of the sixty shares' daily returns is 0.15 in calm
markets, 0.29 in bear markets and 0.47 in high-volatility ones. Diversification is weakest exactly when it is
needed. One caution belongs with that finding: selecting the most volatile days raises measured correlation even
if the underlying relationship has not changed, so part of the jump is an artefact of the selection. For a client,
though, the diversification lost on those days is real whatever its cause.

## The caveat

Every interval here assumes independent pairs of observations. Volatile days arrive in clusters, so the effective
sample is smaller than 782 and the intervals are somewhat too narrow. And a correlation measured over three years
describes those three years: the regime table above shows how far it can move.
