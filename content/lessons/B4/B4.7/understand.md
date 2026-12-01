# Linear regression

Naledi Dube runs client portfolios that hold Halberd Active Equity (HAEF), and she has a plain question about it:
how much of Halberd's return is simply the market's return, and how much is left over once that is removed? If
the leftover is large and positive, the fee buys something. If it is nothing, a client could own the index for a
fraction of the cost. Answering her needs a regression, its standard errors, and a look at what it leaves behind.

## The market model

Write $r_t$ for the fund's daily simple return and $m_t$ for the index's. The **market model** is

$$
r_t = a + b\, m_t + e_t
$$

The slope $b$ is the fund's **beta**: how many points the fund moves, on average, per point of the market. The
intercept $a$ is its average return on a day the market is flat, which investors call **alpha**; the module keeps
the Greek letter $\alpha$ for the significance level, so here it is $a$. The **residual** $e_t$ is everything the
market does not explain. In the language of B3.7, $a + b\,m$ is the conditional mean of the fund's return given the
market's, $\mathbb{E}[r \mid m]$, if that conditional mean is a straight line.

## Ordinary least squares

**Ordinary least squares** (OLS) picks the $\hat a$ and $\hat b$ that make the sum of squared residuals,
$\text{RSS} = \sum_t \hat e_t^2$, as small as possible. With one regressor the answer links straight back to
correlation (B4.6):

$$
\hat b = \frac{\sum_t (m_t - \bar m)(r_t - \bar r)}{\sum_t (m_t - \bar m)^2} = \hat\rho_{rm}\,\frac{\hat\sigma_r}{\hat\sigma_m},
\qquad \hat a = \bar r - \hat b\, \bar m
$$

with $\hat\rho_{rm}$ the sample correlation of the two return series. With several regressors, stack them as the columns of a matrix
$\mathbf{X}$ (a column of ones for the intercept, then one column per regressor) and the returns as a vector
$\mathbf{y}$. The coefficients solve the **normal equations**:

$$
\hat{\mathbf{b}} = (\mathbf{X}^\top\mathbf{X})^{-1}\mathbf{X}^\top\mathbf{y}
$$

```python
import numpy as np
from scipy import stats

X = np.column_stack([np.ones(len(m)), m])            # intercept, then the market
coef, *_ = np.linalg.lstsq(X, y, rcond=None)          # [a, b]; more stable than inverting X'X
stats.linregress(m, y)                                # one regressor only: for checking your own
```

## How sure: standard errors and t-statistics

The coefficients are estimates from one sample, so they have standard errors. With $n$ observations and $k$
coefficients, the residual variance is estimated on $n - k$ degrees of freedom, because $k$ of them were spent on
the fit:

$$
\hat\sigma_e^2 = \frac{\text{RSS}}{n - k}, \qquad
\widehat{\operatorname{Var}}(\hat{\mathbf{b}}) = \hat\sigma_e^2\, (\mathbf{X}^\top\mathbf{X})^{-1}
$$

Each standard error is the square root of a diagonal entry. A coefficient's **t-statistic** is the coefficient over
its standard error, and under the usual assumptions (independent errors of constant variance) it follows a t
distribution with $n - k$ degrees of freedom when the true coefficient is zero. The two-sided p-value is
`2 * stats.t.sf(abs(t), n - k)`, exactly as in B4.4.

**$R^2$** is the share of the fund's variance that the regression accounts for:

$$
R^2 = 1 - \frac{\text{RSS}}{\sum_t (r_t - \bar r)^2}
$$

With one regressor it is the squared correlation.

## Halberd, regressed

On 782 daily returns, Halberd's beta is $1.050$ with a standard error of $0.009$, and $R^2 = 0.947$: about 95% of
the day-to-day variation in Halberd's return is the market's. Annualised ($\times 252$, the intercept and its
standard error alike), $\hat a = -0.87\%$ a year with a standard error of $2.35\%$: $t = -0.37$, $p = 0.71$. The
leftover is small, slightly negative, and indistinguishable from zero. Naledi's answer is "almost all market, and no
evidence of anything else", with an interval for $a$ from about $-5.5\%$ to $+3.7\%$ a year.

Compare the Meridian index fund (MWEF): beta $1.000$, $R^2 = 0.9999$, and $\hat a = -0.37\%$ a year with
$t = -3.4$. That is significant, and it is not a verdict on anyone's skill: it is the 0.45% ongoing charge,
measured precisely because almost nothing else is left in the residuals. A t-statistic measures how precisely a
coefficient is known, not whether it matters or what it means.

## What the residuals can still tell you

OLS makes the residuals average exactly zero and leaves them exactly uncorrelated with every regressor in the model.
So checking the residuals against the market can never reveal a problem: the fit has already removed that
relationship. Residual analysis looks at what the model left out:

| Plot or statistic | What a pattern means |
|---|---|
| residuals against time | the relationship changed during the period, or the residuals are autocorrelated |
| squared residuals against the market's squared returns | the spread is larger on big days (lesson B4.8) |
| residuals against another variable | the model omitted something that drives the fund |
| a histogram, and the largest residuals | fat tails or single days that carry the fit |

```python
import matplotlib.pyplot as plt

fig, ax = plt.subplots()
ax.plot(dates, residuals)                    # should look like noise around zero
ax.set_title("Halberd: daily residuals against the index")
```

## The caveat

A regression describes how two series moved together over one period. Its beta is a sensitivity, not a mechanism,
and its alpha is defined only relative to the benchmark you chose: regress a bond fund on an equity index and its
leftover is the bond market. And three years of a fitted line are a description of three years, not a forecast of
the next three.
