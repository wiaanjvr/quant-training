# Time-series decomposition and stationarity

## The forecast question

The danger is not only an undifferenced level. A trend, release cycle or changing variance can make a regression look reliable and still invalidate the forecast. Treat every decomposition as a fitted transformation, preserve the data-release timestamp, and reconstruct the forecast in the original index unit after model evaluation.

Eleanor's input is an inflation index with a rising level, a release calendar and monthly season. The firm wants a rate process, not a forecast in index points. The observation timestamp, seasonal period and intended return unit must therefore be settled before the trend is drawn.

## Mechanism

Time-series decomposition separates a series into trend, seasonal pattern and residual while stationarity asks whether a modelled process has a stable conditional distribution. Differencing removes a stochastic or deterministic level change; a seasonal difference removes the repeated period.

For an additive monthly series, $$y_t=T_t+S_t+R_t.$$ A first difference is $\Delta y_t=y_t-y_{t-1}$ and a seasonal difference is $\Delta_s y_t=y_t-y_{t-s}$. The residual should have no remaining trend or repeating signal before a stationary model is fitted.

At a June origin, a decomposition can use only the CPI vintage then available. A centred moving average at June that includes July is hindsight even if the values are only used to draw a smooth trend.

## Private-wealth example

Eleanor needs inflation's current annual pace separated from the long upward index level. December or release-calendar effects can dominate a raw chart. State the index vintage, seasonal convention and observation date before a decomposition enters an allocation meeting.

Index levels 100, 101, 104 and 108 become first differences 1, 3 and 4. Annual change, month-on-month change and index-point difference answer different allocation questions. Differencing removes a level relationship, but its mean or variance may still move over time.

## Diagnostics

Plot rolling level and variance, inspect seasonal means, compare autocorrelation before and after transformation and compare a naive transformed forecast. A unit-root test is a statement about the chosen sample and specification, not a universal fact about inflation or prices.

Check the level and residual for seasonal means, rolling variance and autocorrelation. A unit-root p-value is one specification test; it does not prove that the reconstructed CPI path will stay stationary after a food or policy shock.

## Python workflow

```python
import numpy as np
index = np.array([100., 101., 104., 108.])
changes = np.diff(index)
growth = np.cumprod(1 + changes / index[:-1]) - 1
```

The code preserves raw index-point changes beside chained growth. A model can forecast one and report the other only if the inversion formula and seasonal period are stored with the transformation.

## Failure modes

Over-differencing discards persistent but useful structure. A moving average uses future values at the edge unless the alignment is made explicit. A linear trend fitted through the whole history creates an evaluation leak when earlier forecasts use later levels.

A two-sided calendar adjustment can place future seasonality into an earlier point, while deleting unusually high inflation rows changes the population after observing the answer. The residual can then look flat for the wrong reason.

## Baseline and interpretation

Use the last monthly change or the same month last year in the original inflation unit. If decomposition does not beat that point-in-time benchmark, retain the simpler path even when its residual chart is attractive.

Decomposition is a representation. A stable residual does not promise that future inflation is stationary, and a visually flat graph is not a test on its own. Keep a baseline in original units and show how any transformation is reversed.

Stationarity permits a modelling calculation. It does not mean inflation has stopped changing or that the index will stay in one regime. Reconstruct the level and annual rate for Eleanor.

## Delivery checklist

Record the CPI vintage, seasonal period, difference order, rolling level and variance, residual ACF and inversion equation. A reviewer should reproduce June's transformed value from the releases that existed in June.

A worked release check leaves January to May untouched, differences the June vintage once, and then inverts only June's forecast. The temporary residual stays beside the original index so a later analyst can see whether a stationarity improvement came from the transformation or from a changed release. That chain is the lesson's operational output.

An annual seasonal peak can become a temporary negative residual when the release base is revised. Recompute the seasonal factor from the prior vintage and the final vintage; the change is a data-revision diagnostic, not an economic turning point.

The handover should pair each transformed inflation point with its release date, trend value and seasonal component. A reviewer then sees the source of the residual rather than only a stationarity flag. The original and transformed CPI units stay visible.
