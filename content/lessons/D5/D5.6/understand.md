# GARCH: forecasting volatility

## The forecast question

A volatility model changes the scale of an error rather than guaranteeing the direction of return. GARCH recursion links today's variance to yesterday's squared shock and variance, so calibration, stationarity and tail assumptions govern the interval and the risk limit.

Ingrid needs next-period variance for a risk limit. The target is scale of a return residual, not the sign of the return.

## Mechanism

GARCH models a conditional variance from lagged variance and squared residual. The mean return can be close to white noise while its squared magnitude clusters: a large shock raises next period variance, which gradually reverts to the long-run level if the persistence is below one.

For zero-mean residual $r_t$, GARCH(1,1) uses $$\sigma_t^2=\omega+\alpha r_{t-1}^2+\beta\sigma_{t-1}^2.$$ Long-run variance is $\omega/(1-\alpha-\beta)$ when $\alpha+\beta<1$. A GARCH likelihood combines the variance recursion with a distribution for the standardised residual.

Day t+1 variance uses the squared residual and variance available at the close of day t. The realised t+1 variance scores the forecast after the day ends.

## Private-wealth example

Ingrid's risk limit depends on next-period scale, not the predicted return sign. A calm market and a turbulent market with the same mean require very different position limits. The model should produce a variance and an interval with its reference distribution.

With omega 0.0001, alpha 0.1, beta 0.8, prior variance 0.0004 and residual 0.02, the next variance is 0.00046 and volatility is about 2.14%. Persistence is 0.9.

## Diagnostics

Check ARCH effects, parameter positivity and persistence, standardised-residual ACF, variance-forecast loss and tail distribution. Compare with an expanding historical-variance or realised-volatility baseline. A tiny normal negative log-likelihood can collapse under a fat-tailed shock.

Compare QLIKE on later realised variance with an expanding historical variance. Inspect standardised residual ACF, parameter bounds, persistence and tail coverage; an in-sample likelihood alone can favour an unstable fit.

## Python workflow

```python
omega, alpha, beta = .0001, .1, .8
previous, residual = .0004, .02
variance = omega + alpha * residual**2 + beta * previous
```

Variance is in squared return units. Taking the square root produces a one-period volatility only after both the residual and realised proxy use the same decimal-return convention.

## Failure modes

Using GARCH on percentage returns instead of decimals multiplies variance by ten thousand but the interpretation may be wrong. Looking ahead to realised volatility for estimation leaks the target. Maximising likelihood with no bounds can return an invalid negative variance.

When alpha plus beta is at least one, the simple long-run variance formula is unavailable. A normal distribution can still produce poor tail intervals during jumps even when the variance recursion is valid.

## Baseline and interpretation

The historical or expanding variance uses no new shock-response parameters. GARCH should improve its realised-variance loss enough to pay for fitting and monitoring.

A one-step volatility forecast is not a tail-loss forecast or an option price by itself. Fat tails, jumps and liquidity gaps can make normal coverage poor. Keep realised-volatility evaluation and a no-model baseline in the risk report.

Conditional volatility is not expected loss, return direction or a guarantee around a normal interval. Fat tails and liquidity gaps require separate risk assumptions.

## Delivery checklist

Record return units, mean model, omega, alpha, beta, initial variance, persistence, innovation distribution, QLIKE and realised-variance definition.

A worked volatility path carries the variance as 0.0004, updates to 0.00046, and scores that next variance against realised variance before fitting another origin. The recursion and the score remain in the same square-return unit; annualising one without the other would create a false scale improvement.

If beta rises from 0.7 to 0.95, yesterday's variance persists longer but the infinite-horizon variance changes sharply. Report both persistence and parameter uncertainty; a better recent shock fit is not a safer risk limit.

The volatility handover should carry previous variance, squared residual, next variance, standardised residual and realised variance on the same date. Ingrid can reproduce the risk input without refitting the likelihood model. The same row should state whether the innovation distribution was normal or fat tailed, and show the annualised volatility conversion used by the risk limit. The likelihood parameters and long-run variance should be retained beside the one-step path so persistence can be independently checked.
