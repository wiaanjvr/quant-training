# Risk-adjusted performance

Two external managers are competing for a mandate. Wexcombe Global Equity returned 23.4% over the last three years
(7.0% a year), with 21.2% volatility and a worst fall of 27.4%. Linden Defensive Equity returned 19.9% (6.0% a year)
with 9.9% volatility and a worst fall of 10.5%. Both figures are net of the managers' fees, in dollars, from daily
NAVs. One has the higher return and the other the smoother ride, and Eleanor wants a comparison that puts them on one
scale and then asks how much of the difference is luck.

Throughout, the risk-free rate on each day is the USD 3M government yield of that date divided by 252 (C4's
definitions sheet), and an **excess return** is $e_t = r_t - y_t/252$.

## The Sharpe ratio

Excess return per unit of total risk:

$$
S = \frac{\bar e}{s_e}\sqrt{252}
$$

with $\bar e$ the mean daily excess return and $s_e$ its sample standard deviation (`ddof=1`). Both the numerator
(×252) and the denominator (×$\sqrt{252}$) are annualised, which is where the $\sqrt{252}$ comes from. Wexcombe's
Sharpe ratio is 0.21 and Linden's 0.18: per unit of volatility, they were almost the same. The numerator is the
**arithmetic** mean, not the compound return: C4.1's volatility drag is why Wexcombe's 9.0% arithmetic mean sits two
points above its 7.0% compound one.

## Downside, market risk and active risk

A client hurt by losses more than helped by gains may prefer the **Sortino ratio**, which divides by the **downside
deviation** about the risk-free rate:

$$
\text{Sortino} = \frac{\bar e}{\text{DD}}\sqrt{252}, \qquad \text{DD} = \sqrt{\frac{1}{n}\sum_{t=1}^{n}\min(e_t, 0)^2}
$$

The sum runs over **all** $n$ days, up days counting as zero, and divides by $n$: DD is a root mean square about a fixed
target, not a standard deviation about an estimated mean, so there is no `ddof`. Wexcombe: 0.30; Linden: 0.26.

The **Treynor ratio** divides by market risk instead: $\bar e \times 252 / \beta$, with $\beta$ the slope of an OLS
regression, with an intercept, of the fund's daily excess returns on the index's (B4.7). It suits a fund held as one
part of a diversified portfolio, where only its market risk adds to the client's. Wexcombe's beta is 1.20 and its
Treynor ratio 3.7%; Linden's beta is 0.55 and its Treynor ratio 3.3%.

Against a benchmark, the **active return** is $a_t = r_t - r_{b,t}$. Its annualised standard deviation is the
**tracking error** (C1.7), and

$$
\text{IR} = \frac{\bar a}{s_a}\sqrt{252}
$$

is the **information ratio**: active return per unit of active risk. Its numerator is the annualised arithmetic mean
of daily active returns, not C1.7's tracking difference (the compound return less the index's over the period).
Wexcombe's IR is 0.43, Linden's 0.09. Linden is not trying to track the index: half its beta is a design choice, and
an IR against an index the manager does not follow measures a mismatch, not skill.

| | Wexcombe | Linden |
|---|---|---|
| Return a year (compound) | 7.0% | 6.0% |
| Volatility | 21.2% | 9.9% |
| Sharpe | 0.21 | 0.18 |
| Sortino | 0.30 | 0.26 |
| Beta; Treynor | 1.20; 3.7% | 0.55; 3.3% |
| Tracking error; IR | 8.0%; 0.43 | 8.5%; 0.09 |
| Maximum drawdown | $-27.4\%$ | $-10.5\%$ |

## How much is luck?

A Sharpe ratio is a ratio of two estimates, so it has a standard error. B4.3 gave the standard error of a mean; dividing
by $s$ turns the mean's standard error into $1/\sqrt{n}$ for a daily Sharpe ratio, and estimating $s$ adds a little more.
For independent, normally distributed returns (Lo, 2002), with $S_d = \bar e / s_e$ the daily Sharpe ratio,

$$
\operatorname{SE}(S) = \sqrt{252}\,\sqrt{\frac{1 + S_d^2/2}{n}} \approx \frac{1}{\sqrt{\text{years}}}
$$

Over 3.1 years, both managers' standard errors are 0.57, so their 95% intervals run from about $-0.90$ to $1.32$
(Wexcombe) and $-0.93$ to $1.29$ (Linden). Neither record can be told apart from a Sharpe ratio of zero, let alone
from each other. A circular block bootstrap (B4.9, 21-day blocks) agrees: about $-0.92$ to $1.42$ for Wexcombe.

Comparing the two needs more care, because their returns move together: both are equity managers, and their excess
returns correlate at 0.86. The difference of two Sharpe ratios has a variance (Memmel, 2003)

$$
\operatorname{Var}(\hat S_a - \hat S_b) \approx \frac{1}{n}\Big(2 - 2\rho + \tfrac{1}{2}\big(S_a^2 + S_b^2 - 2S_aS_b\rho^2\big)\Big)
$$

in daily units, with $\rho$ the correlation of the two excess-return series. The correlation shrinks the uncertainty of
the difference: annualised, the standard error is 0.30, not the 0.80 that treating the managers as independent would
give. Even so, a difference of 0.03 is a tenth of a standard error ($p = 0.92$, two-sided). To detect a difference that
small at 5% would take over a thousand years of data.

## The caveat

Every ratio here describes three particular years. Each one rewards a different kind of behaviour, and a manager can
choose the ratio that flatters them: always ask which one, over which window, against which benchmark and risk-free
rate. And a ratio is not a forecast. Fees, style and the risk a client can bear are known in advance; a three-year
Sharpe ratio, with a standard error of 0.57, mostly is not.
