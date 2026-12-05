# Financial time-series forecasting system

Asset allocation, risk limits and cash planning each rely on forecasts that someone typed into a slide. Eleanor wants a forecasting system for the series the firm depends on, such as volatility, inflation, rates and client cash flows, that says how accurate it has been and when it should not be believed.

## The capstone decision

This project is evidence of a system, not a claim that its historical score can be repeated. The three
parts build the evidence boundary, the working evaluation and the operating decision. A candidate model
must be compared with a named naive baseline on data it did not influence. Preprocessing, feature selection
and parameter choice belong inside the training process, never in the final test.

## Deliverables

- A forecasting framework supporting classical, feature-based and combined models behind one interface
- A walk-forward evaluation harness with naive baselines and prediction intervals
- Regime and change-point monitoring that uses only information available at the time
- A forecast report showing skill against baseline for every series

## Constraints

- Series differ in frequency, length, seasonality and revision history
- Macro data is revised after publication and must be used as first published
- No model may be evaluated on data that influenced its design
- Forecasts are published with intervals, never as single figures
- A model that does not beat its baseline must be reported as such

## Assessment

- Temporal validation free of leakage
- Calibration of prediction intervals
- Out-of-sample skill against naive baselines
- Real-time behaviour of regime detection
- Honesty of the reporting where no skill exists

The written decision must state the validation period, baseline, likely drift, cost or human workload,
and the reason the model should continue, retrain or retire. No historical predictive performance is
presented as proof of future profitability.
