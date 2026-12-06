# ARIMA and SARIMA

## The forecast question

ARIMA combines autoregression, moving-average errors and differencing. A SARIMA model adds seasonal copies of the same operations. The order grid is secondary to residual diagnostics and honest rolling validation; a small model with white residuals can be more useful than a complex candidate.

The inflation report needs a path, so ARIMA's order and target transformation must be tied to CPI's seasonal and differencing structure. A single fitted residual average is not the deliverable.

## Mechanism

ARIMA represents differenced values as an autoregressive and moving-average process. AR terms use observed past transformed values; MA terms use past forecast errors. SARIMA repeats AR, I and MA components at a seasonal period.

A non-seasonal ARMA($p,q$) on a differenced series has $$y_t=c+\sum_{i=1}^p\phi_i y_{t-i}+\epsilon_t+\sum_{j=1}^q\theta_j\epsilon_{t-j}.$$ SARIMA adds powers of the seasonal lag operator, for example $(1-B^{12})$ for monthly seasonality after $d=0$ or one regular difference.

An AR(1) one-step forecast at t uses the transformed CPI value released at t. In a recursive 12-month forecast, each later predicted value is explicitly fed only after the prior step.

## Private-wealth example

The allocation meeting needs a twelve-month inflation path and interval. ARIMA residual patterns can distinguish seasonal reporting from persistent shocks, but the economic path remains conditional on the period and on CPI revisions.

A transformed last value of 2 and AR coefficient 0.4 gives a first forecast 0.8. If SARIMA has a seasonal AR term, it adds a separately fitted lag at the twelve-month position rather than using another copy of the latest point.

## Diagnostics

Choose a compact order grid by ACF and PACF, then use information criteria only within training. On rolling origins inspect residual ACF, Ljung-Box, scale and interval coverage. A fitted MA parameter near the invertibility boundary is a warning rather than a free improvement.

Use ACF and PACF to narrow a compact order grid, then compare rolling residual ACF, order stability and forecast interval coverage. AIC inside training does not establish out-of-sample path accuracy.

## Python workflow

```python
history = [1., 2.]
phi = .4
first = phi * history[-1]
history.append(first)
```

The append creates a recursive second-step input. A direct h=2 forecast would instead fit a model for that horizon and would not append the h=1 output.

## Failure modes

Applying full-sample differencing shifts the target, and fitting on a level with a unit root creates spurious precision. Orders selected by repeatedly reading the holdout overfit the release cadence. A wide interval may be honest but fail the operational loss.

Fitting the moving-average error sequence with future residuals or redifferencing after reading the holdout breaks the order comparison. Near-unit AR or MA roots also make the interval sensitive to small samples.

## Baseline and interpretation

Seasonal-naive inflation is the least surprising annual reference. Compare every model path at the same twelve horizons and report whether the complex model improves MAE and interval width together.

A plausible interval is not a guarantee. Non-Gaussian shocks and parameter uncertainty widen the true forecast distribution, while structural changes can invalidate the order. Keep the smoothing or seasonal-naive baseline in the report.

A white residual sample says the chosen period supports the order. CPI revisions, policy shocks and a changed seasonal basket can invalidate it for the next allocation meeting.

## Delivery checklist

Save p, d, q, seasonal order, transformation, invertibility checks, residual diagnostics, all twelve forecasts and the inverse transform back to CPI level.

A worked order comparison selects between AR(1) and AR(2) on training residuals, then writes both twelve-month paths against the seasonal-naive path. The report names the rejected order and the target month where each path diverges. Selection remains visible rather than being replaced by a single final curve.

If two orders have nearly equal training criteria but opposite twelve-month paths, the release-time forecast is not stable. Retain the simpler order or report the range until the locked origins separate them.

The model note should retain the chosen transformed path, rejected order paths and residual test at each month. Eleanor then sees that the final CPI line resulted from an order decision, not an unexplained black box. Inverting that path to CPI level and showing the twelve-month change makes the target unit explicit for every horizon.
