# Covariance, correlation and portfolio variance

The Okafor Family Trust holds 25 shares across three accounts, in dollars, sterling and euros, and reports in
dollars. Ingrid has measured the portfolio's risk four ways and has four answers: 15.3% a year from
three years of daily returns, 15.2% from weekly returns, 17.2% from monthly ones, and 16.9% from the last year of
daily returns alone. Measured only in the market's calm spells it is 10.2%; only in its high-volatility spells,
32.7%. Naledi has to put one figure in front of the trustees. This lesson is about why the figures differ, which
differences are noise, and which one is the thing a client most needs to know.

Throughout, returns are daily simple returns in dollars, and a risk figure applies **today's weights** to past
returns: the risk of the portfolio the client holds now.

## Portfolio variance, annualised

B1.4 built the portfolio's variance as a quadratic form, and B3.7 showed why it is smaller than the parts suggest:

$$
\sigma_p^2 = \mathbf{w}^\top\boldsymbol{\Sigma}\mathbf{w} = \sum_i w_i^2\sigma_i^2 + \sum_{i \ne j} w_i w_j \rho_{ij}\sigma_i\sigma_j
$$

The firm's estimate of $\boldsymbol\Sigma$ is the **sample covariance** (`ddof=1`) of daily simple returns, multiplied by
252, on the dates where every holding has a return (C4's definitions sheet). Correlations are unchanged by
annualising. Weights and covariances are matched **by name**: a weight lined up against the wrong row produces a
plausible number for a portfolio nobody owns.

```python
cov = returns.cov() * 252                                  # annualised, ddof=1, labelled
w = weights.reindex(cov.index).fillna(0.0)                 # align by ticker
sigma_p = float(np.sqrt(w @ cov @ w))
```

The weighted sum of the 25 holdings' volatilities is 28.4%; the quadratic form gives 15.3%. The ratio, 1.85, is the
**diversification ratio**: what the correlations below one are worth.

## Estimation window: precision against relevance

An estimated volatility has a standard error. For roughly normal returns,

$$
\operatorname{SE}(\hat\sigma) \approx \frac{\hat\sigma}{\sqrt{2(n - 1)}}
$$

(a property of normal samples that is new here: the sample variance has variance $2\sigma^4/(n - 1)$, and the
square root halves its relative error). Three
years of daily returns ($n = 782$) pin 15.3% down to about $\pm 0.4$ points; the last year alone ($n = 261$) to about
$\pm 0.7$. So the last year's 16.9% sits about two of its standard errors above the three-year figure, and the reason is
visible in the regimes: the last year contained two high-volatility spells. A long window is precise about an average of several
markets; a short window is less precise about the market most like today's. Neither is "true". State the window.

## Sampling frequency

Annualising with $\sqrt{252}$ assumes that daily returns are independent, so that variances add (B3.6). Then daily,
weekly ($\times 52$) and monthly ($\times 12$) data estimate the same number. Weekly gives 15.2%. Monthly gives 17.2%,
but from only 35 returns its standard error is about 2.1 points, so it is one standard error away: noise, not a
discovery. Two things can make frequencies disagree for real, and a professional checks for both:

- **Autocorrelation.** Smoothed or stale prices (C1.9's private equity, a thinly traded share) make daily
  returns repeat each other, so daily data understates risk that monthly data reveals.
- **Time zones.** Markets that close at different times make daily correlations look lower than they are.

There is a structural limit too: 35 monthly returns cannot estimate a 25 x 25 covariance matrix well. It has 325
distinct entries, and the matrix from 35 observations of 25 assets is barely full rank (B1.3, B1.8).

## Correlations change, and they change when it matters

| Days in the regime | $n$ | Portfolio volatility | Average pairwise correlation |
|---|---|---|---|
| calm | 296 | 10.2% | 0.19 |
| bull | 323 | 12.6% | 0.22 |
| bear | 106 | 19.0% | 0.33 |
| high volatility | 57 | 32.7% | 0.50 |

Two things rise together in a sell-off: each holding's volatility, and the correlations between them. The second is
the cruel one, because it removes diversification exactly when the client needs it. Holding every share's three-year
volatility fixed and swapping only the correlations, the portfolio runs at 12.9% with calm correlations and 17.6%
with those of the bear and high-volatility days.

## How sure can one correlation be?

B4.6 gave the interval for a single correlation: transform with Fisher's $z = \operatorname{arctanh}\hat\rho$,
whose standard error is $1/\sqrt{n - 3}$, and transform the ends back with $\tanh$. The trust's two largest holdings,
Elmstead Biosciences and Fenland Electric, correlate at 0.077 on calm days (95% interval $-0.04$ to $0.19$) and at
0.149 on the 163 stress days ($-0.01$ to $0.30$). The intervals overlap heavily: the difference, tested two-sided
on the two independent $z$ values, has $p = 0.46$. One pair is too noisy to show the shift. The average over all 300
pairs, rising from 0.19 to 0.42, is not noise. Evidence about correlation instability comes from many pairs or long
histories, rarely from one.

## The figure for the client

The honest answer to "how risky is this portfolio?" is not one number. The firm's report gives the three-year daily
figure as the central estimate, labelled with its window and frequency, and beside it the range the portfolio has
actually shown, from calm to stressed. A single calm-period number invites the client to be surprised.

## The caveat

Every figure here is drawn from three years that happened to contain two bear spells and two volatile ones. The
next crisis can be worse than the worst regime in the sample, and correlations can rise further than 0.50.
Historical volatility describes the risk the portfolio has shown, not the most it can lose: that is the subject of
the risk module.
