# Joint and conditional distributions

Eleanor has a question that sounds like a paradox. The firm's balanced model portfolio holds 60% in the Meridian
World Equity Index ETF (MWEI) and 40% in the Stonebridge government bond ETF (SGBE). Its annualised volatility
over the last three years was 9.3%. Research proposes adding the Kestrel gold ETC (KGLD), whose volatility was
14.8%: more volatile than the portfolio it would join. On the same data, putting 10% of the portfolio into gold
would have **lowered** its volatility to 8.3%. "How can adding something riskier make the whole calmer?" The
answer is not in either holding's distribution on its own. It is in their **joint** distribution.

## Joint and marginal distributions

The joint pmf of two discrete random variables gives the probability of each pair of values:
$p_{X,Y}(x, y) = P(X = x, Y = y)$. Research's scenarios for next year's return on equities $X$ and on gold $Y$:

| | gold $-0.18$ | gold $0.02$ | gold $0.26$ | $p_X(x)$ |
|---|---|---|---|---|
| equities $-0.20$ | 0.02 | 0.05 | 0.08 | 0.15 |
| equities $0.06$ | 0.10 | 0.30 | 0.10 | 0.50 |
| equities $0.18$ | 0.13 | 0.17 | 0.05 | 0.35 |
| $p_Y(y)$ | 0.25 | 0.52 | 0.23 | 1 |

The **marginal** distributions are the row and column totals, $p_X(x) = \sum_y p_{X,Y}(x, y)$: each variable on its
own, with the other summed out. Many different joint tables share these margins, and they describe very different
portfolios. $X$ and $Y$ are **independent** (lesson B3.2) exactly when every cell is the product of its margins,
$p_{X,Y}(x, y) = p_X(x)\,p_Y(y)$. Here the top-left cell is 0.02, while $0.15 \times 0.25 = 0.0375$.

```python
joint = np.array([[0.02, 0.05, 0.08], [0.10, 0.30, 0.10], [0.13, 0.17, 0.05]])
p_x, p_y = joint.sum(axis=1), joint.sum(axis=0)     # [0.15, 0.5, 0.35] and [0.25, 0.52, 0.23]
```

## Conditional distributions and conditional expectation

Fix the value of $X$ and the row, rescaled to add up to 1, is the **conditional distribution** of $Y$:

$$
p_{Y \mid X}(y \mid x) = \frac{p_{X,Y}(x, y)}{p_X(x)}
$$

In a bad year for equities, gold returns $-0.18$, $0.02$ or $0.26$ with probabilities $0.02/0.15$, $0.05/0.15$ and
$0.08/0.15$. Its mean is the **conditional expectation** $\mathbb{E}[Y \mid X = x] = \sum_y y\,p_{Y \mid X}(y \mid x)$:
12.1% in the bad equity year, 2.8% in the normal one and $-2.0\%$ in the good one. Averaging the conditional
expectations over $X$ gives back the unconditional one, the **law of total expectation**:

$$
\mathbb{E}[Y] = \sum_x \mathbb{E}[Y \mid X = x]\, p_X(x)
$$

From data, the same idea is a mean over a subset of days. On the 5% of days when the balanced portfolio did worst
(40 days, at or below its 5% quantile), gold's average return was +0.11%; over all days it was about zero.

## Covariance and correlation

The **covariance** measures how two variables move together:

$$
\operatorname{Cov}(X, Y) = \mathbb{E}\big[(X - \mu_X)(Y - \mu_Y)\big] = \sum_x \sum_y (x - \mu_X)(y - \mu_Y)\,p_{X,Y}(x, y)
$$

It is positive when above-average values of one come with above-average values of the other. Its units are the
product of the two variables' units, so the **correlation** standardises it:
$\rho = \operatorname{Cov}(X, Y) / (\sigma_X \sigma_Y)$, which always lies between $-1$ and $1$. For the table above,
$\operatorname{Cov}(X, Y) = -0.00565$ and $\rho = -0.30$.

Independent variables have zero covariance, but zero covariance does not make them independent. If $X$ is $-1$,
$0$ or $1$ with equal probability and $Y = X^2$, then $Y$ is completely determined by $X$, and yet
$\operatorname{Cov}(X, Y) = 0$: correlation measures only the straight-line part of a relationship.

From data, use the sample covariance with `ddof=1`, as `np.cov(x, y)[0, 1]` and pandas' `.cov()` do by
default. Use the same `ddof` for every variance and covariance in a calculation, or the identities below stop
holding exactly.

## Variance of a sum: where diversification comes from

Expanding $(aX + bY - a\mu_X - b\mu_Y)^2$ and taking expectations gives

$$
\operatorname{Var}(aX + bY) = a^2 \operatorname{Var}(X) + b^2 \operatorname{Var}(Y) + 2ab\,\operatorname{Cov}(X, Y)
$$

The last term is the whole story. With $n$ holdings and weights $w_i$, the same expansion gives a double sum over
every pair, with $\operatorname{Cov}(R_i, R_i) = \operatorname{Var}(R_i)$:

$$
\operatorname{Var}\Big(\sum_i w_i R_i\Big) = \sum_i \sum_j w_i w_j \operatorname{Cov}(R_i, R_j)
$$

```python
total = 0.0
for i in names:
    for j in names:
        total += weights[i] * weights[j] * cov[i][j]
```

For an equally weighted portfolio of $n$ holdings, with average variance $\bar v$ and average covariance $\bar c$
between different holdings, this becomes $\bar v / n + (1 - 1/n)\,\bar c$. The variances fade as $n$ grows; the
covariances do not. Diversification removes risk down to the average covariance and no further.

## When does adding a holding calm a portfolio?

Mix a portfolio $P$ with a candidate $Y$, putting a small weight $\varepsilon$ in $Y$. Keeping only the terms of
first order in $\varepsilon$,

$$
\operatorname{Var}\big((1 - \varepsilon)P + \varepsilon Y\big) \approx \operatorname{Var}(P) + 2\varepsilon\big(\operatorname{Cov}(P, Y) - \operatorname{Var}(P)\big)
$$

so a small slice of $Y$ lowers the variance exactly when $\operatorname{Cov}(P, Y) < \operatorname{Var}(P)$, that is,
when $\rho\,\sigma_Y < \sigma_P$. The candidate's own volatility matters only through its correlation. Gold, with
$\rho = -0.15$, qualifies however volatile it is. The weight that minimises the variance of the mix is

$$
w^{*} = \frac{\operatorname{Var}(P) - \operatorname{Cov}(P, Y)}{\operatorname{Var}(P) + \operatorname{Var}(Y) - 2\operatorname{Cov}(P, Y)}
$$

which for gold is about 0.31, at a volatility of 7.3%.

## The caveat

Covariances estimated from three years describe three years. Correlations move, and they tend to rise towards 1
in a crisis, just when diversification is wanted. A conditional mean on 40 bad days is a small sample. And the
variance-minimising weight answers a question about variance only: it says nothing about gold's expected return,
which over these three years was slightly negative.
