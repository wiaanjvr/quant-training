# Feature-based forecasting

## The forecast question

Feature-based forecasting lets one interface model lags, calendars, panel indicators and macro releases. The benefit is breadth; the risk is feature construction that reads the target date. A direct forecast owns each horizon, while a recursive forecast feeds previous predictions into future features.

Feature forecasting links company history, calendar fields and released macro indicators to a future target. Each feature row needs the same audit timestamp and publication rule.

## Mechanism

Feature-based forecasting converts a series and released indicators into rows of lags, rolling statistics and calendar fields. A direct model is fitted separately for each horizon; a recursive model uses previous predictions to create later lag features. Each approach has a different error accumulation profile.

For origin $t$, a leakage-safe lag feature is $$x_{t-k}=y_{t-k+h?}$$ with the latest input strictly no later than the forecast-origin cutoff. A ridge objective for horizon $h$ is $$\min_\beta\lVert y_{t+h}-X_{t}\beta\rVert^2+\lambda\lVert\beta\rVert^2.$$ The calendar and revision timestamp are part of $X_t$.

At quarter t, lag 1 is t-1's reported value. A direct four-quarter model trains a separate target, while a recursive model may feed its one-quarter forecast into later lags.

## Private-wealth example

Tobias can use quarterly sales history and macro data across companies, but each forecast must stop at the latest reported quarter. A multi-step model that sees a later filing is not useful in a portfolio meeting.

History 10, 12 and 14 produces a lag-1/lag-2 feature row [14,12]. If the target is 15, that 15 is absent from the feature row even if it appears in the final file.

## Diagnostics

Audit the first target row, the latest date used, the validation group and feature availability. Compare direct and recursive MAE with ARIMA or seasonal-naive baselines over walk-forward origins. Permutation importance is secondary to temporal validation.

Compare direct and recursive ridge models by horizon and grouped company fold. Inspect the first target row, lag cutoff, macro vintage and the same seasonal-naive or ARIMA baseline.

## Python workflow

```python
history = [10., 12., 14.]
features = [history[-1], history[-2]]  # lags 1 and 2
```

The array order must be documented. If a model expects oldest lag first, [12,14] is different from the [latest,previous] convention even though both use the same data.

## Failure modes

A rolling feature can use the target's future value. Panel rows from the same company can appear on both sides of a fold. Release-vintage macro indicators are commonly restated, and a recursive forecast can silently replace observed values with predictions one horizon too early.

A group-blind panel split trains on a later filing of the same company. Recursive error can accumulate after the horizon where predicted sales replace observed sales.

## Baseline and interpretation

Previous-quarter or prior-year company sales is a credible floor. The panel model must improve target loss without receiving later macro revisions or grouped-company examples.

More lags and company rows do not guarantee comparable regimes or stationarity. Report the panel release rule, target horizon, direct/recursive choice and a baseline. A model fitted to many companies is still a historical association, not a revenue guarantee.

A pooled coefficient describes associations across the supplied companies. A newly listed or structurally changed company may fall outside that panel's useful regime.

## Delivery checklist

Audit target horizon, each lag date, feature releases, company grouping, ridge regularisation, direct or recursive mode and recursive accumulation.

A worked direct model fits horizon one and horizon four as separate target columns from identical lag cutoffs. A recursive model instead appends the horizon-one output to the later feature list. Showing both row constructions makes the information boundary testable without reading a coefficient table.

A recursive forecast that turns an optimistic first prediction into a large fourth-quarter value may beat only through error accumulation. Compare a direct fourth-quarter model on the same row and show how the latest feature differs.

The feature report should show target horizon, lag values, release dates and company group for one row. That row demonstrates why the panel forecast is available at the meeting rather than only mathematically well formed. A recursive continuation should display each predicted lag separately, making accumulated error inspectable. The direct alternative should retain its own fitted coefficients and horizon-specific baseline for comparison.
