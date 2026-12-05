# Historical and parametric VaR

The firm's largest client is the Chen-Whitfield Family: USD 73.35 million in 20 shares, held in dollar and sterling
accounts and reported in US dollars. A partner has asked Ingrid for one number before the family's review: how much
could they lose in a bad month? Ingrid's answer will be two numbers and a sentence, because the two standard
methods disagree, and the disagreement is the most useful thing she can tell him.

Throughout, returns are daily simple returns of each holding **in the base currency** (C4.2: price times the day's
exchange rate), and the portfolio is **today's weights held constant** over the past: the risk of what the family
owns now, not of what it owned then. Cash is outside the figure.

## Value at Risk

The **Value at Risk** at confidence $c$ over a horizon of $h$ business days is the loss that is exceeded with
probability $\alpha = 1 - c$:

$$
P\big(L_h > \text{VaR}_c\big) = \alpha, \qquad L_h = -R_h
$$

where $R_h$ is the portfolio's return over the horizon and $L_h$ the loss. The firm reports VaR as a **positive**
fraction of value and in money, $V_0 \times \text{VaR}$ in the base currency, and always with its confidence,
horizon, method and window: "1-month 95% historical VaR, 782 daily returns to 30 October 2026: 6.91%, USD
5.07 million". A month is 21 business days. VaR says how often a loss of that size is passed, not how far past it
the loss goes: it is **not a worst case**.

## Historical VaR

Take the portfolio's actual past returns and read off their $\alpha$-quantile. The firm's rule is B4.1's: `np.quantile`
with linear interpolation, so with $n$ returns the quantile sits at position $(n - 1)\alpha$ of the sorted record.

```python
portfolio = asset_returns @ weights                  # weights by name, today's values / total
var_hist = -np.quantile(portfolio, 1 - confidence)   # a positive loss
```

For the family, 1-day 95% VaR is 1.49% (USD 1.09 million) and 1-day 99% VaR 2.68% (USD 1.96 million). No
distribution is assumed, which is the method's strength. Its weakness is that it can only repeat the window it is
given: nothing worse than the worst day in the sample can ever appear, and a window without a crisis has no tail.

## Parametric VaR

Assume the daily return is normal, with standard deviation $\hat\sigma$ from the window. Then

$$
\text{VaR}_c = z_c\,\hat\sigma\sqrt{h}, \qquad z_c = \Phi^{-1}(c)
$$

with $z_{0.95} = 1.645$ and $z_{0.99} = 2.326$ (B3.4). This is the firm's default, with the mean set to zero: an
estimated mean is too noisy to rely on (B4.3). The version with the mean subtracts $h\hat\mu$. For a portfolio,
$\hat\sigma_p = \sqrt{\mathbf{w}^\top\hat{\boldsymbol\Sigma}_d\mathbf{w}}$ (C4.3), with the **daily** covariance: C4's
annualised matrix must be divided by 252 first. It equals the standard deviation of the constant-weight portfolio
series exactly, so either route gives the same number.

```python
var_param = stats.norm.ppf(confidence) * portfolio.std() * np.sqrt(horizon)
```

The family's parametric figures are 1.76% at 95% and 2.49% at 99%.

## Why the two disagree, and in opposite directions

| 1-day VaR | Historical | Parametric (normal) |
|---|---|---|
| 95% | 1.49% (USD 1.09m) | 1.76% (USD 1.29m) |
| 99% | 2.68% (USD 1.96m) | 2.49% (USD 1.83m) |

At 95% the normal model is the more pessimistic; at 99% the less. That is the signature of **fat tails** (B3.4): the
family's daily returns have an excess kurtosis of 4.6, so compared with a normal of the same standard deviation they
have more quiet days, more extreme ones, and fewer in between. Their 782 days include 26 losses beyond $1.645\hat\sigma$,
where a normal expects 39, and 11 beyond $2.326\hat\sigma$, where it expects 7.8. The further into the tail you ask, the
more the normal understates.

The **window** matters as much. Over the last year alone, 99% historical VaR is 3.02%. On the 296 calm days of the
three years it is 1.34%; on the 57 high-volatility days, 5.81%. A VaR is a statement about the window it was
estimated on, and a calm window produces a calm VaR whichever method is used.

## From a day to a month

If daily returns are independent with zero mean, variances add, the standard deviation grows with $\sqrt{h}$, and so does a
normal VaR (B3.6). The **square-root-of-time rule** applies the same scaling to any 1-day VaR. It is an approximation,
and it fails when returns are autocorrelated (stale or smoothed prices, C4.3), when volatility clusters and today's
differs from the window's, when the mean matters over a long horizon, and for options or structured notes, whose
losses do not scale at all (the next lesson).

Historical VaR can instead be read directly from **overlapping** 21-day compounded returns, one ending on each day. The
family's 1-month 95% VaR is then 6.91% (USD 5.07 million), against 6.84% by scaling the 1-day figure and 8.08% (USD 5.92
million) parametric. But 762 overlapping months contain only about 37 independent ones (B3.9's warning about dependence),
so at 99% the direct figure is set by a handful of months from a single episode.

## The caveat

The family's worst day in the window was $-6.07\%$, on 3 December 2025, and its worst 21 days $-15.05\%$. Neither is in
any VaR above, and neither is the worst that can happen. Ingrid's sentence for the partner: "In a bad month, one in
twenty, the family should expect to lose about 7 to 8%, USD 5 to 6 million, on three years of history; the methods
differ because returns have fat tails, and beyond that point VaR does not say how bad it gets."
