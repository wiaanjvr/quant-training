# Time-series analysis

An adviser has put a slide in front of the investment committee. Wyvern Haulage's log price, regressed on Glenarm
Foods' over three years of daily closes, gives an $R^2$ of 0.95 and a slope with a t-statistic of 122. The proposal:
buy Wyvern whenever it sits below the fitted line, because "the relationship" will pull it back. Tobias has asked you
to explain to the room why that number means nothing. B4.6 showed that two trending series correlate in levels. This
lesson shows why the regression's *inference* collapses as well, how to test for the problem, and the one case in
which a regression of levels does mean something.

## Stationary and not

A series is **stationary** (in the weak sense used here) when its mean, its variance and its autocovariances do not
depend on the date. Daily log returns are roughly stationary. Log prices are not. A **random walk** with drift,

$$
p_t = p_{t-1} + \mu + \varepsilon_t, \qquad \varepsilon_t \text{ independent, variance } \sigma^2,
$$

has $\operatorname{Var}(p_t - p_0) = t\sigma^2$: the longer it runs, the further it can be from where it started, and
there is no level it returns to. Its first difference, the log return $\ell_t = p_t - p_{t-1}$ (C4.1's `log_return`), is
stationary. Differencing is the cure that turns a price into something statistics can describe.

## Autocorrelation

The sample autocorrelation at lag $k$ of a series $x_1, \dots, x_n$ with mean $\bar x$ is

$$
\hat\rho_k = \frac{\sum_{t=k+1}^{n} (x_t - \bar x)(x_{t-k} - \bar x)}{\sum_{t=1}^{n} (x_t - \bar x)^2}.
$$

The firm's index over 783 days has a lag-1 autocorrelation of 0.992 in log levels, and 0.850 even at lag 20. That
says only that today's level is close to yesterday's. Its daily log returns have a lag-1 autocorrelation of 0.024:
almost none, and returns are where predictability would have to live. Signals are often autocorrelated too: a score
updated once a year is the same number for twelve months, which is B4.8's overlapping-observations problem in another
form.

```python
d = x - x.mean()
rho_k = (d[k:] * d[:-k]).sum() / (d * d).sum()
```

pandas' `Series.autocorr(k)` is a different estimator: the Pearson correlation of the two overlapping pieces, each
about its own mean. The two agree to order $1/n$, not exactly.

## Spurious regression

Regress one independent random walk on another. The residuals inherit the walks' wandering: they are not stationary,
and their lag-1 autocorrelation is close to 1. The classical standard error assumes stationary errors, so it is far
too small, and the t-statistic grows with the sample instead of settling down. Granger and Newbold showed this in 1974.
Simulated with independent Gaussian walks, the share of slopes "significant" at $|t| > 1.96$ is 0.35 with 10
observations, 0.67 with 50, 0.77 with 100 and 0.88 with 400. More data makes the false alarm *more* likely.

Newey-West (B4.8) does not rescue it: those standard errors fix autocorrelated but stationary errors. On the adviser's
pair, with 20 lags, the slope's t is still 59. The remedy is to ask the question in returns: Wyvern's daily log
returns regressed on Glenarm's give an $R^2$ of 0.002.

## Testing for a unit root

The **Dickey-Fuller** regression asks whether a series pulls back towards a level:

$$
\Delta y_t = a + \gamma\, y_{t-1} + e_t, \qquad \gamma = \phi - 1,
$$

where $\phi$ is the series' first-order autoregressive coefficient. A random walk has $\phi = 1$, a **unit root**,
so $\gamma = 0$. A stationary series has $\gamma < 0$. The test statistic is the ordinary t of $\hat\gamma$, but under the
null hypothesis it does not follow a t distribution: it is skewed to the left, and the 5% critical value with a constant
is **-2.86**, not -1.65. Reject a unit root only below it.

```python
dy, lag = np.diff(y), y[:-1]
X = np.column_stack([np.ones(len(lag)), lag])
coef, *_ = np.linalg.lstsq(X, dy, rcond=None)
```

The index's log level gives $t = -1.45$: no evidence against a unit root. Its log returns give $t = -27.2$. Failing to
reject is not proof of a unit root: a series with $\phi = 0.99$ is stationary, and in three years of daily data
the test misses it about four times in five.

## Cointegration: when levels may be regressed

Two non-stationary prices can share one stochastic trend. Selworth Holdings' main asset is a large stake in Brackley
Engineering, so whatever wanders in Brackley wanders in Selworth, and the gap between them (the holding company's
discount) wanders but comes back. Then a combination $\ln y_t - b \ln x_t$ is stationary, and the two are
**cointegrated**. The **Engle-Granger** idea tests exactly that:

1. regress $\ln y_t$ on $\ln x_t$ with an intercept, keeping the residuals $\hat u_t$;
2. fit $\Delta \hat u_t = \gamma\, \hat u_{t-1} + e_t$, without a constant (the residuals already average zero);
3. call the pair cointegrated at 5% when the t of $\hat\gamma$ is below **-3.34**.

The hurdle is stricter than -2.86 because least squares chose $\hat b$ to make the residuals as small, and so as
stationary-looking, as possible. Lesson C8.9 builds trading rules on cointegrated spreads; here the point is to know
when a regression of levels has earned the right to be read at all.

## Rolling estimates without peeking

A rolling estimate dated $t$ may use observations dated $t$ and before, never after: pandas' `rolling(window)` labels
each window by its last observation, and `center=True` puts the future inside it. On the adviser's pair, the $R^2$ of
log levels over 250-day windows has ranged from 0.28 to 0.89: the 0.95 on the slide is a property of one window,
not of two companies.

## The caveat

Every test here is a test on one sample. A pair that passes Engle-Granger can stop being cointegrated when the
economic link breaks (a holding company sells its stake), and anyone who tests a hundred unrelated pairs will find
about five that pass at 5%. A high $R^2$ between levels is not a relationship, and a passed test is not a guarantee.
