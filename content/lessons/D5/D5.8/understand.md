# Regime and change-point detection

## The forecast question

A regime model is causal in time only if its probabilities and alerts are filtered with information available at each date. Smoothing hindsight across the whole sample creates a clean crisis chart but cannot reproduce the meeting-time question of when the firm would actually have known.

Ingrid asks what market state could have been known this week. A filtered posterior uses current and prior evidence; a hindsight-smoothed chart does not reproduce that decision.

## Mechanism

Regime models represent an unobserved market state with state-dependent observations. A Hidden Markov Model filters current probabilities forward using the transition matrix and likelihoods. CUSUM accumulates evidence of a persistent mean shift; penalised change-point methods trade fit improvement against added segments.

For HMM predicted state $\tilde\alpha_t=P_t^\top\alpha_{t-1}$, filtering is $$\alpha_t(j)\propto p(y_t\mid s_t=j)\tilde\alpha_t(j).$$ One-sided CUSUM is $C_t=\max(0,C_{t-1}+y_t-\mu-k)$ and an alert occurs after $C_t>h$. The reference mean and thresholds are fitted before the online run.

At week t, predict the state with the transition matrix, multiply the current return likelihood and normalise. A CUSUM reference and threshold must also be fixed before week t.

## Private-wealth example

Ingrid wants a weekly risk regime with an honest delay. A posterior probability can reduce exposure only after the new evidence crosses policy, while a hindsight chart cannot claim that decision was available earlier.

Prior 0.5/0.5 and transition [[0.9,0.1],[0.2,0.8]] predict 0.55/0.45. Likelihood 0.8/0.2 then filters to approximately 0.83/0.17.

## Diagnostics

Compare detection delay, false alarms and missed episodes on rolling origins. A smoothed state path uses future evidence, so it cannot be the operational detector. Report posterior uncertainty and transition persistence; a hard label at 0.51 is not certain.

Report first alert delay, false alarms and missed regimes. Vary threshold and transition sensitivity on historical online origins, while keeping any final crisis period outside selection.

## Python workflow

```python
import numpy as np
prior = np.array([.5, .5])
transition = np.array([[.9, .1], [.2, .8]])
p = (prior @ transition) * np.array([.8, .2])
p /= p.sum()
```

The resulting probabilities are conditional on the chosen emission likelihoods. They are not estimates of portfolio loss or the duration of the detected state.

## Failure modes

Static transition estimates fitted through a future crisis leak hindsight. A sensitive CUSUM can fire on one noisy week; a large threshold can identify only crises after the portfolio has moved. Highly imbalanced regimes make accuracy misleading.

A low CUSUM threshold can alarm on a noisy week. A high threshold can detect after the relevant move, so false-alarm count without detection delay is incomplete.

## Baseline and interpretation

Compare the online policy with a no-regime or always-normal rule on the same alert horizon. A full-sample Viterbi path is descriptive and cannot be that baseline.

Regime names are model abstractions. A detected change is not a forecast of duration or loss, and crisis periods can differ. Report false alarms, delay and no-alert outcomes; keep a no-regime baseline for the investment policy test.

A regime label is an approximation for model action. It does not name a unique economic cause, predict recovery timing or authorise an automatic trade.

## Delivery checklist

Store the transition matrix, emission model, reference, allowance, threshold, online posterior, first alert, false alarms and the date each result became available.

A worked online log shows the prior, transition prediction, current likelihood, posterior and CUSUM value at each week. The first alert is compared with the event week, while a later smoothed posterior is kept in a separate diagnostic column. That sequence proves what was available at the meeting date.

Lowering the CUSUM threshold by one step may move an alert from after to during a volatile week. Report the changed false-alarm count and detection delay together; neither single number defines a safe online rule.

The regime handover should expose the prior, filtered posterior, CUSUM state and alert decision for the first crisis week. This allows Ingrid to distinguish model uncertainty from a threshold policy. It should also retain the same week's smoothed posterior in a clearly separate hindsight column, plus the transition and emission parameters used to create that posterior. A second benign window should carry the false-alarm tally so delay and noise are evaluated together rather than by chart colour.
