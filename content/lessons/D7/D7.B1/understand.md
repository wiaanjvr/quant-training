# The honest network

## The professional question

Mira has asked for a sequence model that forecasts next month’s realised volatility for the equity sleeve. The technical deliverable is not “a neural network”. It is an evidence chain: aligned forecasts, leakage-safe sequence windows, and a decision that compares the network with ridge regression and a simple moving average. Those three parts must remain separate so a failure can be located. A good in-sample recurrent state cannot repair a target that was constructed with future information, and a low deep-model MSE cannot justify deployment if the simpler controls are within the uncertainty band.

The assessment therefore begins with a common realised-volatility outcome $y_t$ and three forecasts made from information ending before $t$: $\hat y_{t}^{DL}$, $\hat y_{t}^{ridge}$ and $\hat y_{t}^{naive}$. For a holdout of $n$ months, each model is evaluated with

$$
\operatorname{MSE}_m=\frac{1}{n}\sum_{t=1}^{n}(y_t-\hat y_{t,m})^2.
$$

The MSEs are only comparable when their dates and horizons are identical. A forecast released on 31 May cannot be scored with April volatility, and a moving average that uses June observations cannot compete with a model whose inputs ended in May. Part 1 validates that alignment and quantifies $\operatorname{MSE}_{ridge}-\operatorname{MSE}_{DL}$ rather than returning an isolated accuracy phrase.

## Building the sequence without leaking

A monthly sequence window creates one supervised row from an historical feature block and one future target. If the lookback is $w$ months and the horizon is $h$, the feature end must precede the target interval. In Python terms, a window ending at index $i$ may be paired with an outcome at $i+h$, never with a return that has already entered the target path.

Overlapping windows are useful for training but not independent economic observations. A 120-month history can produce many 24-month windows while representing only one sequence of regimes. Purging removes rows whose feature or target ranges touch an excluded chronological holdout; an embargo can add extra separation when the target horizon is long. The Part 2 function preserves the rows, targets, final target index and chronological flag so an examiner can reconstruct the boundary from code.

Before optimisation, standardisation must be fitted on training windows. Recurrent and attention-based architectures should receive the same shaped windows as the chosen ridge control, except where a documented model requirement differs. The deep learner may use dropout, early stopping, a fixed seed and a logged learning rate, but no diagnostic should be based on repeated selection of the holdout. A short monthly file makes one search run through many architectures especially optimistic.

## What the three-part decision tests

Part 1 asks whether the deep network improves forecast MSE by more than the stated uncertainty. Part 2 asks whether its input-target construction could actually have been run at each decision date. Part 3 asks whether the remaining improvement survives cost and both baselines. A useful implementation can return `credible_improvement` without confusing it with `eligible`. The former concerns forecast uncertainty; the latter also requires operational simplicity, cost and the governance fallback.

For the final rule, define $\Delta=\operatorname{MSE}_{DL}+C-\min(\operatorname{MSE}_{ridge},\operatorname{MSE}_{naive})$. A large negative $\Delta$ is promising only when its magnitude is stable relative to uncertainty. If the margin crosses the line only for one seed or a calm subperiod, the defensible action is to retain the simpler model. A limited research pilot is not a licence to use the network in client construction. It is permission to collect more untouched evidence under close review.

## Diagnostics and failure states

The first diagnostic is alignment: prediction and target dates must form the same rows before any model is compared. The second is optimisation: inspect training and validation curves, gradient norms, seeds and early-stopping epoch rather than retaining the best final run. The third is architecture: compare the sequence model with a flat ridge input and a moving average on the same windows. The fourth is uncertainty by chronological block, since a dozen monthly gains can come from one market regime.

A network can be coded correctly and still fail every useful decision criterion. Saturated inputs, missing regularisation, accidental batch normalisation across dates, or a target that is smoother than its feature process can produce a confident-looking model. A report should name the first failed gate and its response: stop for a shape or date error, simplify for unstable validation, and remain on the baseline when the costed margin is not credible.

## Honest investment limit

A volatility forecast is a conditional scale estimate. It does not forecast direction, guarantee risk reduction or bound a future loss. Historical realised volatility can be more predictable than returns, yet regime changes, missing tail events and an altered client mandate can overturn the past relationship. The honest network assessment therefore ends with a monitored research decision. The committee receives the sequence boundary, held-out comparison, uncertainty, cost and retirement trigger, while client authority remains with Vale & Harrow. A fresh historical result is evidence for the stated procedure and period, never proof of future profitability.
