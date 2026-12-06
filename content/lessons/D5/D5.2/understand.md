# Autocorrelation

## The forecast question

The practical workflow starts by asking what created the time dependence. Stale marks, interpolation and aggregation can produce smoothness without a market mechanism. Use ACF, PACF and white-noise diagnostics on model residuals, and compare a lagged model with a no-lag baseline on the same origins.

Ingrid is testing whether a private-credit return contains persistence or simply repeats stale prices. The target is the residual on a fixed monthly reporting calendar, with restated NAV dates attached.

## Mechanism

Autocorrelation measures the linear relationship of a series with its own lags. Partial autocorrelation removes the intermediate lags and helps distinguish autoregressive from moving-average structure. White-noise residuals should have small, unpatterned correlations within sampling uncertainty.

The sample autocorrelation at lag $k$ is $$\hat\rho_k=\frac{\sum_{t=k+1}^T(y_t-\bar y)(y_{t-k}-\bar y)}{\sum_{t=1}^T(y_t-\bar y)^2}.$$ The Ljung-Box statistic sums scaled autocorrelations and approximates a chi-square distribution under weak white noise: $$Q=T(T+2)\sum_{k=1}^h\hat\rho_k^2/(T-k).$$

Lag one means the return published by the prior month's cutoff. It cannot mean the final historical NAV that appeared later. The ACF and PACF must therefore be regenerated from the point-in-time panel at every audit origin.

## Private-wealth example

Ingrid can ask whether a private-credit fund's smooth monthly returns are genuinely linked in time or created by delayed valuations. The estimate must use one reporting frequency, preserve restatement timestamps and distinguish autocorrelation in prices from returns.

Centred alternating values 1, -1, 1 and -1 have lag-one ACF -1 and lag-two ACF +1. A true AR(1) tail decays geometrically, so the exact alternating pattern is a useful contrast.

## Diagnostics

Read the ACF cutoff or decay together with PACF tails, residual plots and the number of lags. A significant Ljung-Box result says residual dependence remains; a non-significant result is not proof of independence and may reflect low power or stale data.

Compare raw ACF, detrended residual ACF and residual partial ACF. Count how many lags were inspected before trusting a Ljung-Box result, and compare a no-lag return baseline on the same observations.

## Python workflow

```python
import numpy as np
x = np.array([1., -1., 1., -1.])
rho1 = np.dot(x[1:], x[:-1]) / np.dot(x, x)
```

The common denominator is the total centred sum of squares. The -1 result follows from every adjacent pair having opposite sign; it is not a market return probability.

## Failure modes

Spurious persistence can arise from a trend rather than a true AR mechanism. A smooth NAV based on stale marks produces autocorrelation from reporting practice. Looking at a first significant lag in a large grid creates multiple-comparison bias.

A fund's quarterly appraisal can make every monthly value inherit an earlier mark. Calling that sequence an exploitable return predictor would confuse valuation practice with economic memory.

## Baseline and interpretation

The zero-lag or constant-mean return uses exactly the same target rows. A model that captures a small ACF but loses on direct error or liquidity-adjusted implementation has not earned a place.

Correlated returns do not imply an implementable predictor: reporting lag, costs and liquidity may explain them. Report residual ACF/PACF, test lags and the sampling period, not merely a red bar in a correlogram.

Serial correlation is evidence about the observed reporting process. It does not by itself create tradability, because a client cannot realise a lagged private mark at the model's assumed price.

## Delivery checklist

Retain the publication cutoff, lag grid, sample size, ACF denominator, PACF method and Ljung-Box lags. Flag stale valuation and aggregation as alternative mechanisms.

A worked private-credit check computes each lag on the same valuation-release calendar and marks the first residual that remains significant after trend removal. It then tests whether the same lag predicts another vendor's reporting series. Agreement supports a reporting-mechanism investigation; it does not create an implementable trade.

A surprising lag-one correlation of 0.6 should be checked with the NAV restatement schedule. If replacing final marks with point-in-time values moves it toward zero, the apparent signal came from later valuation knowledge. The ACF failure is useful precisely because it identifies an information-boundary error.

The return audit should retain raw published NAV, restated NAV, lagged residual and the appraisal date. A chart without those fields cannot distinguish serial market behaviour from the vendor's monthly marking process. The PACF convention and tested lag range should accompany each bar.
