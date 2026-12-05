# Signal evaluation and factor research

Eleanor's version of the founder signal (C8.3's Master: the founder score among profitable family companies) seems to
predict returns. Its monthly information coefficient averages 0.0098 with a Newey-West $t$ of 2.25 over 65 months. It
is the best number the founder work has produced, and Eleanor's question is the right one: is it anything more than the
quality, value and size tilts the firm already knows it has? This lesson evaluates a signal properly, then asks what is
left once the known tilts are held fixed.

## The information coefficient

The **IC** on a formation date $t$ is the Spearman correlation, across companies, between the signal at $t$ and the
return over the following month (B4.6: Spearman is Pearson on ranks, so a handful of extreme returns cannot dominate it).
One number per month gives a time series, and the questions are about that series:

| Statistic | Definition | Eleanor's signal |
|---|---|---|
| mean IC | $\overline{IC}$ | 0.0098 |
| standard deviation | $s_{IC}$, `ddof=1` | 0.0393 |
| ICIR | $\overline{IC} / s_{IC}$ (monthly) | 0.25 |
| classical $t$ | $\overline{IC} / (s_{IC}/\sqrt{n})$ | 2.02 |
| Newey-West $t$ | the IC regressed on a constant, 3 lags (B4.8) | 2.25 |

An IC of 0.01 sounds like nothing; across about 670 companies a month, it is the size of many published signals. What
makes it hard to trust is its standard deviation: the IC was negative in 29 of the 65 months.

The family stake changes once a year, so neighbouring months' ICs share most of their information, and the classical
$t$ assumes they do not. Newey-West with three lags (c8_definitions.md section 4) allows for that. Here the
autocorrelation is small and the correction modest, but the firm reports the robust figure.

## Decay and turnover

A signal's **decay** is its IC at longer horizons: the correlation between the score at $t$ and the return of the
single month ending $h$ months later. Eleanor's signal decays from 0.0098 at one month to 0.0076 at three, 0.0030 at six,
and $-0.0064$ at twelve. A signal that predicts for six months can be traded slowly; one that turns negative at a year is
probably a reversal: the stake rose because the share fell, and the market's correction runs out.

**Turnover** is the other side of decay: here only 3.5% of the top quintile's companies change in a typical month,
because the stake is published once a year (about 10% in the months of the annual reports). A slow signal is cheap to
trade, which C8.7 will price.

## Fama-MacBeth regressions

A sort can hold one characteristic fixed at a time. A **Fama-MacBeth** regression holds several: on each date, regress
the cross-section of next month's returns on the signal and the controls,

$$
r_{i,t+1} = c_{0,t} + c_{1,t}\, s_{i,t} + c_{2,t}\, \text{size}_{i,t} + c_{3,t}\, \text{value}_{i,t} + c_{4,t}\, \text{quality}_{i,t} + u_{i,t+1}
$$

then treat each coefficient's monthly values as a time series: its mean is the premium per unit of characteristic, and
its $t$ is the mean over its standard error (Newey-West again). Each month's regression is ordinary least squares
(B4.7); the inference comes from the variation **across months**, which is what makes it robust to correlation between
companies in the same month. The controls are each date's z-scores of $\ln(\text{mcap})$, $\ln(\text{bm})$ and `roe`,
winsorised at 1% and 99%, and a month enters only with at least 50 companies that have all of them (the first months,
before a year of filings exists, have none).

For Eleanor's signal, over 56 months: value earns 0.45% a month per standard deviation ($t = 3.7$), quality 0.26%
($t = 2.7$), and the founder signal 0.05% per unit ($t = 0.98$).

## Neutralising a signal

The same idea, applied to the signal itself: on each date, regress the signal on the controls and keep the residual,
the part of the signal that size, value and quality do not explain.

```python
X = np.column_stack([np.ones(len(day)), z_size, z_value, z_quality])
coef, *_ = np.linalg.lstsq(X, day["signal"].to_numpy(), rcond=None)
neutral = day["signal"].to_numpy() - X @ coef
```

The IC of the neutralised signal asks whether the founder information predicts anything once the known tilts are
removed. For Eleanor's signal it falls from 0.0098 to 0.0043, with a Newey-West $t$ of 0.70.

## Is it new? Spanning tests

The time-series version of the question: build the signal into a factor **the same way the firm's factors are built**
(C4.8's 2x3 sort: value-weighted, size breakpoint at the median, signal breakpoints at the 30th and 70th percentiles), and
regress its monthly returns on the factor library:

$$
\text{FOUNDER}_t = a + b_1\,\text{MKT\_RF}_t + b_2\,\text{SMB}_t + b_3\,\text{HML}_t + b_4\,\text{QUAL}_t + b_5\,\text{MOM}_t + \varepsilon_t
$$

If the intercept $a$ is zero, a portfolio of existing factors already delivers what the new one does: the library
**spans** it. Building the new factor like the old ones matters: an equal-weighted quintile spread of small companies
regressed on value-weighted factors mixes a difference in construction with a difference in content.

## Economic and statistical significance

Two separate questions (B4.5): is the effect distinguishable from zero, and is it large enough to matter? A tiny IC can
be significant over thousands of companies and decades, and still pay less than it costs to trade. A large spread with
a $t$ of 1 may be real and is certainly not established. Report both: the estimate with its interval, and what it would
mean in a portfolio.

## The caveat

Controls remove only what they measure. A signal that survives size, value and quality may be another known effect in
disguise (here, a reversal: the family buys after a fall), and one that does not survive them may still carry
information the controls happen to share. In this simulated market prices revert towards fundamentals, so value and
reversal are strong; that is a property of this data, not of markets. And every figure here is from 65 months.
