# Exponential smoothing

## The forecast question

Smoothing states are updated one observation at a time. That makes the method understandable and responsive, but initial levels, damping, seasonal period and interval calibration are model choices. Select them by the horizon the firm uses rather than by in-sample fit alone.

Dev forecasts monthly withdrawal cash, not a generic smooth line. The level, trend and seasonal component must express a cash amount at the meeting date.

## Mechanism

Exponential smoothing writes a forecast as a recursively weighted average. Simple smoothing estimates level, Holt adds trend, and Holt-Winters adds a multiplicative or additive seasonal state. A single parameter controls how quickly an observation changes the state.

Simple smoothing uses $$\ell_t=\alpha y_t+(1-\alpha)\ell_{t-1},\qquad \hat y_{t+h|t}=\ell_t.$$ Holt adds $b_t=\beta(\ell_t-\ell_{t-1})+(1-\beta)b_{t-1}$ and forecast $\ell_t+hb_t$. A Holt-Winters seasonal term repeats over the known period.

A December forecast made in September can use the level and seasonal state through September. It must not use the eventual December client instruction to update the December seasonal factor.

## Private-wealth example

Dev's monthly withdrawal forecast must cover December and April seasonality and support a conservative liquidity decision. The point forecast is less useful than the upper interval at the cash-need horizon, but both remain conditional on client behaviour.

If the smoothed level is 10, alpha is 0.5 and the latest withdrawal is 14, the new level is 12. With a trend state of 1, Holt's next forecast is 13; a seasonal state is added for known calendar effects.

## Diagnostics

Use rolling-origin error, compare with naive and seasonal-naive baselines, and inspect residual seasonality. Prediction intervals widen over the horizon and use residual scale or a simulation that retains the state uncertainty; a narrow band is not evidence of accuracy.

Compare simple, Holt and Holt-Winters states on rolling origins. A lower in-sample MAE is not enough if the interval underestimates December, which is the horizon controlling the liquidity buffer.

## Python workflow

```python
level, observed, alpha = 10., 14., .5
level = alpha * observed + (1-alpha) * level
next_forecast = level
```

The recurrence is in cash units. Multiplying later by 100 or confusing probability and amount will change the buffer interpretation even when the smoothing arithmetic is correct.

## Failure modes

Initialisation, damped trends and a level shift can dominate a short sample. High alpha chases noise. An interval formed only from the fitted period ignores parameter and model uncertainty.

A high alpha reacts to one capital call as if it were the new level. A long trend can then carry that event beyond the month when the client need has already passed.

## Baseline and interpretation

The same-month-last-year withdrawal captures regular December seasonality. Retain it if its capacity error or interval performance is better than a sophisticated smooth without a business mechanism.

Smoothing is responsive rather than causal. It cannot anticipate a new client mandate or an exceptional capital call that has never entered the history. The liquidity buffer should remain policy-driven.

The forecast interval is an estimate from past residuals. A policy buffer must still allow for unscheduled client events that the smoothing history does not contain.

## Delivery checklist

Record alpha, trend damping, seasonal period, state initialisation, horizon and residual interval. Calculate the largest underforecast and keep the resulting liquidity action explicit.

A worked withdrawal path updates one month at a time from 10 to 14 and shows the three-month forecast from that final state. The December cash buffer uses the interval upper value, while the point forecast remains a state update. This separation prevents the smoother from hiding the action's risk tolerance.

If one exceptional withdrawal changes the optimal alpha from 0.2 to 0.8, the smoother is describing influence rather than a stable client process. Show that row's residual and keep the buffer policy independent of the chosen alpha.

The cash forecast package should retain level, trend, seasonal factor and interval half-width at the last observed month. Dev can reconcile each state and decide what operational liquidity buffer was used. A worked December line should also show the unseasonalised and seasonal-naive amounts, so the smoothing gain is traceable to a named state rather than to a hidden scaling convention. The state units are monthly cash withdrawals, with horizon attached.
