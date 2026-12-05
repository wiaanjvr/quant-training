# The Capital Asset Pricing Model, alpha and beta

Corvid Dynamic Equity Fund's fact sheet says it has beaten the firm's index by 4.0% a year since it launched on
22 May 2024. Naledi Dube does not doubt the arithmetic. She doubts the attribution. A fund that carries more market
risk than its benchmark beats it in any rising market, and market risk is something a client can buy for a few basis
points. Separating the two needs a model of what market exposure alone should earn.

## The CAPM and the security market line

The **Capital Asset Pricing Model** says that in equilibrium the only risk investors are paid for is the risk they
cannot diversify away: exposure to the market itself. An asset's expected return is

$$
\mathbb{E}[r_i] = r_f + \beta_i\,\big(\mathbb{E}[r_m] - r_f\big), \qquad \beta_i = \frac{\operatorname{Cov}(r_i, r_m)}{\operatorname{Var}(r_m)}
$$

with $r_f$ the risk-free rate, $r_m$ the market's return and $\mathbb{E}[r_m] - r_f$ the **equity risk premium**
(ERP). Plotted with $\beta$ across and expected return up, this is the **security market line** (SML): a straight
line through $r_f$ at $\beta = 0$ and the market at $\beta = 1$. Idiosyncratic risk (C4.4) earns nothing, because a
diversified investor does not bear it.

| $\beta$ | What it means | Required return ($r_f = 3.3\%$, ERP $= 5\%$) |
|---|---|---|
| 0 | no market exposure | 3.3% |
| 0.6 | moves 0.6 points per point of market | 6.3% |
| 1.0 | moves with the market | 8.3% |
| 1.6 | amplifies the market | 11.3% |

The CAPM's assumptions (one period, investors who care only about mean and variance, unlimited borrowing at $r_f$,
agreement on the inputs) are not true. The firm uses it for something narrower and sturdier: to say what a fund's
return *should* have been given its market exposure, so that the remainder can be examined. The ERP is an
assumption, stated wherever a required return is quoted; the firm uses 5%.

## Estimating beta: a regression on excess returns

Write $r_{f,t}$ for the daily risk-free return, the USD 3-month yield dated $t$ divided by 252 (the firm's convention
from C4.6). The CAPM regression is

$$
r_{p,t} - r_{f,t} = a + \beta\,(r_{m,t} - r_{f,t}) + \varepsilon_t
$$

The slope is beta. The intercept $a$, times 252, is **Jensen's alpha**: the return the fund earned beyond what its beta
explains. The CAPM says it should be zero.

```python
import numpy as np

ex_p = fund - rf                       # daily excess returns, aligned on the same dates
ex_m = market - rf
X = np.column_stack([np.ones(len(ex_m)), ex_m])
(a, beta), *_ = np.linalg.lstsq(X, ex_p, rcond=None)
alpha = 252 * a
```

Why excess returns? Rearrange the CAPM with raw returns on both sides:
$r_p = a + (1 - \beta) r_f + \beta r_m + \varepsilon$. A regression of raw returns puts $(1 - \beta)\bar r_f$ into its
intercept. For Corvid, with $\hat\beta = 1.63$ and a risk-free rate averaging 4.4% a year, the raw intercept is
$-2.9\%$ a year and Jensen's alpha is $-0.1\%$. A fund with a beta above one is, in effect, borrowing at the risk-free
rate to hold more market; the model charges it for that financing, and a raw regression charges the cost to alpha.

## How sure: alpha's standard error

Alpha is an average of noisy residuals, and its standard error is roughly the residual volatility divided by the
square root of the years observed. Corvid's residual volatility is about 5% a year over two and a half years, so its
alpha of $-0.1\%$ has a standard error of 3.2%: a 95% interval from about $-6.3\%$ to $+6.1\%$ a year.

Daily residuals are also larger on days when the market moves a lot (B4.8), so the firm reports **White's**
heteroscedasticity-robust standard errors. For Corvid, White's standard error of beta is 1.6 times the classical one,
while alpha's barely moves: the intercept is estimated mostly from ordinary days. Check the assumption rather than
guess it: plot the squared residuals against the market's squared excess returns and look for a fan.

## Where outperformance comes from

Least-squares residuals average exactly zero, so a fund's average active return splits exactly:

$$
\overline{r_p - r_m} = a + (\beta - 1)\,\overline{(r_m - r_f)}
$$

Every term is an arithmetic mean over the same days, annualised by 252. Since Corvid launched, the index beat cash by
6.6% a year, and Corvid's extra 0.63 of beta on that is worth 4.1% a year. Its 4.0% of outperformance is
$-0.1\% + 4.1\%$: market exposure, precisely measured, and nothing else that the data can detect. The same beta in a
market that falls 10% below cash would trail by 6.3%.

## A beta is a beta against something

The vendor's betas in `securities.csv` measure each share against a market factor in the share's own currency.
The firm's index is in US dollars and so moves with exchange rates, which in this data rise and fall with share prices.
Lesson B4.7 found the firm's betas lower than the vendor's for almost every share. Two cleaner questions:

| Question | Regression | Who needs it |
|---|---|---|
| How does the share move with the dollar index a USD client is measured against? | USD excess returns on the index's excess returns | risk reports for dollar clients |
| How does the share move with its market, currencies aside? | local returns on a **constant-currency** index | comparison with the vendor |

The constant-currency index applies the index's own weights at the previous close to each share's local-currency
return, $r^{cc}_t = \sum_i w_{i,t-1}\, r^{L}_{i,t}$. The same weights applied to dollar returns reproduce the index.
Neither regression recovers the vendor's numbers exactly, and neither should be expected to: they answer different
questions.

## The empirical SML

If the CAPM held, average excess returns would line up along the SML with a slope equal to the market's average
excess return. In long histories of real markets the fitted line is flatter than that: low-beta shares have earned
more than the model says and high-beta shares less, a pattern C4.9 returns to. On the firm's sixty shares over three
years, the fitted slope is 0.02 a year per unit of beta with a standard error of 0.08. Three years of sixty shares
cannot test the model at all.

## The caveat

Alpha is defined by the model and the benchmark: a positive alpha against the CAPM may be a tilt towards small or
cheap companies that the CAPM does not see (C4.8). Beta is measured on the past and drifts. And a record that starts
just after a market low flatters every high-beta fund: Corvid launched the day after the 2024 bear market ended.
