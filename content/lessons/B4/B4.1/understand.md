# Descriptive statistics: summarising a return history

The Growth model portfolio has one three-year record and three fact-sheet drafts. Henrik Aasen says it returned
5.2% a year with 13.8% risk. Lerato Mabuza says 4.3% with 14.1%. Sophie Bramwell says 4.5% with 18.3%. Nobody
has made an arithmetic mistake: they have used three definitions of "average return" and two of "risk". Eleanor
wants one definition of each, written down, so that every fact sheet the firm sends means the same thing.

Throughout, $P_t$ is the portfolio's value on day $t$, $r_t = P_t / P_{t-1} - 1$ its daily simple return, and
$n$ the number of returns. A three-year daily record has 783 values and $n = 782$ returns.

## Location: where the returns sit

The **sample mean** is $\hat\mu = \frac{1}{n}\sum_t r_t$. It wears a hat because it is an estimate, computed from
one sample, of a quantity we cannot see: the return the portfolio is expected to earn on a day. The **median** is
the middle return when they are sorted. One wild day moves the mean and leaves the median where it was:

```python
r = pd.Series([0.01, 0.02, -0.01, 0.00, 0.50])
r.mean(), r.median()           # 0.104 and 0.01
```

Neither is the growth an investor actually experienced. That is the **compound** return, which follows from the
first and last values alone: the total return is $R = P_n / P_0 - 1$, and the growth per day is
$(1 + R)^{1/n} - 1$, the geometric mean of the daily growth factors less one.

## Spread: how far they wander

The sample standard deviation divides by $n - 1$ (B3.6), and we write it $\hat\sigma$:

$$
\hat\sigma = \sqrt{\frac{1}{n - 1}\sum_{t=1}^{n} (r_t - \hat\mu)^2}
$$

pandas' `.std()` uses `ddof=1` by default; numpy's `np.std` needs it asked for. A robust alternative is the
median absolute deviation (A3.7): $1.4826 \times \operatorname{median}|r_t - \operatorname{median}(r)|$ estimates
$\sigma$ when returns are normal, and is untouched by a few extreme days. When $\hat\sigma$ comes out well above
it, the extreme days are carrying the standard deviation. For the Growth portfolio the ratio is 1.32.

## Shape

Skewness and excess kurtosis (B3.6) describe what the standard deviation leaves out: asymmetry, and how much of
the variance comes from rare large days. The firm computes them with `scipy.stats.skew(r)` and
`scipy.stats.kurtosis(r)` at their defaults. Growth's daily excess kurtosis is 4.2, the fingerprint of fat tails.

## Quantiles and the empirical distribution

The **empirical distribution** puts weight $1/n$ on each observed return. Its cdf is
$\hat F(x) = \frac{1}{n} \#\{t : r_t \le x\}$, the share of days at or below $x$. A **quantile** inverts it: the
$q$-quantile is the return with a share $q$ of the record at or below it. With finitely many returns there is a
choice to make between neighbouring values, and numpy and pandas both default to **linear interpolation**: sort
the returns as $r_{(0)} \le \dots \le r_{(n-1)}$, find the position $h = (n - 1)q$, and interpolate between
$r_{(\lfloor h \rfloor)}$ and the next value.

```python
r = np.array([-0.04, -0.01, 0.00, 0.02, 0.03])
np.quantile(r, 0.25)           # h = 1.0, exactly r(1) = -0.01
np.quantile(r, 0.10)           # h = 0.4, so -0.04 + 0.4 x (-0.01 - (-0.04)) = -0.028
```

Growth's 5th percentile daily return is $-0.0142$: on one day in twenty of the record it lost 1.42% or more. That
describes the record. It is a statement about the next day only if the next day comes from the same distribution,
which three years of regimes say it may not.

## Annualising

| Figure | From daily returns | From monthly returns |
|---|---|---|
| Arithmetic mean | $\hat\mu \times 252$ | monthly mean $\times 12$ |
| Volatility | $\hat\sigma \times \sqrt{252}$ | monthly $\hat\sigma \times \sqrt{12}$ |
| Compound return | $(1 + R)^{252/n} - 1$ | $(1 + R)^{12/m} - 1$ for $m$ months |

Means scale with time and standard deviations with its square root, because variances of uncorrelated periods add
(B3.6). The firm counts 252 trading days a year. This data set has about 261 business days a year because it has no
public holidays, so its "firm years" are slightly shorter than calendar years; the firm keeps 252 so that its
figures compare with everyone else's.

The arithmetic and compound figures differ, and the gap is not noise. A return of +50% followed by -50% has an
arithmetic mean of zero, yet loses 25% in total: a compound return of about -13.4% a period. For small returns,

$$
\text{compound} \approx \text{arithmetic} - \frac{\sigma^2}{2}
$$

where all three are annual. This **volatility drag** is why Henrik's 5.2% overstates the growth the portfolio
delivered, 4.3%: $0.138^2 / 2 \approx 0.0095$. The more volatile the portfolio, the larger the gap.

## The firm's definitions

| Fact-sheet line | Definition |
|---|---|
| Annualised return | compound: $(1 + R)^{252/n} - 1$ over the whole record |
| Annualised volatility | $\hat\sigma$ of daily simple returns (`ddof=1`) $\times \sqrt{252}$ |
| Since launch | $R$, not annualised |

Two rules travel with them. A record shorter than a year is never annualised: one good quarter raised to the
fourth power is an extrapolation, not a return. And every figure states its period, because the same definition
over a different window gives a different number. Sophie's "risk" was the largest peak-to-trough fall, a
perfectly good statistic with a different meaning: it belongs on the fact sheet under its own name, maximum
drawdown, not under "risk".

## The caveat

These are descriptions of one record. Three years that contain a bear market and two high-volatility spells
produced these numbers; three other years would produce others. How far another sample could move them is the
subject of the rest of this module. A fact sheet that reports the past honestly is still a report of the past,
and must never be read as a forecast.
