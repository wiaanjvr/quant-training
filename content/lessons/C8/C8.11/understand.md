# Walk-forward validation, data snooping and overfitting

After thirty variations of the founder idea, the best looked strong: an annualised Sharpe ratio near 1.4 on a short
development history. The wrong question is whether 1.4 is large. The right question is where the 1.4 came from. Was
the rule fixed before the data were opened, or was it the loudest result among thirty different definitions, sample
windows and weighting choices?

## The winner is a statistic too

A sample Sharpe ratio is noisy. For a record with no true edge, the realised mean return can be positive, negative
or both over different short windows. If the research desk computes one Sharpe ratio, it has the uncertainty of one
sample. If it computes thirty and presents the maximum, the uncertainty belongs to the maximum. This is
**data snooping**.

Suppose $N$ independent strategies each have $T$ monthly returns with no edge, and every strategy's return is standard
normal. The strategy-level sample Sharpe ratio is a studentised statistic. Its best value can be far from zero after
annualising with $\sqrt{12}$ even though none of the strategies works. On 65 observations, the best of 30 has an
expected annualised Sharpe ratio of about 0.90. A shorter 24-month sample gives still more room for an extreme
winner. Thirty variations do not create thirty independent economic ideas, either. They are often correlated because
they differ only in one implementation choice. Correlation changes the exact luck distribution; it does not remove
selection.

A direct simulation can show the search:

```python
x = rng.standard_normal((n_periods, n_strategies))
trial_sharpes = x.mean(axis=0) / x.std(axis=0, ddof=1)
best = trial_sharpes.max()
```

Repeat with fresh matrices drawn only from the supplied `rng`, keep the best from each matrix, and report the mean.
The simulation is not a market forecast. It is a yardstick: a result the same size as the maximum of no-edge returns
does not distinguish a strategy from the search process.

## Walk forward instead of averaging the past

**Walk-forward validation** makes selection part of the test. Take 24 months of development data, choose the candidate
with the largest training Sharpe ratio, and earn returns over the next six months with that choice. The test window is
not touched by the selection. Move the windows forward, repeat, and concatenate the held-out returns. The resulting
Sharpe ratio measures a procedure: train on the past, choose, then observe the future.

It is important that the rule's dates are precise. A target chosen at the end of month $t$ earns the return of month
$t+1$. Walk-forward selection is not allowed to use the same month's outcome to rank itself. A fixed training window
of 24 months changes which history is remembered; an expanding window retains all previous training rows. Either may
be defensible, but the choice has to be specified before results are examined.

For the thirty founder variations, selecting on each rolling 24-month window and holding for six months produces 36
out-of-sample months and an annualised Sharpe ratio of about 0.50. That is below the 1.47 from the winning variation on
the first 24 months. It is also still one path. A walk-forward test has less selection bias than the full-sample
maximum, but it does not create a long independent history.

## A locked holdout is not another tuning window

A **holdout** is data reserved before work begins. Parameters, definitions, tie rules, reports and any model
selection are locked; then the code is run on the holdout once. Once a researcher changes a rule because of a holdout
result, the old holdout is development data. The idea of a "fresh second holdout" on the same finite record is a
warning that the first was already consumed.

Here, let the first 53 monthly rows be development and the final 12 be the holdout. Pick the winner only from the first
53. That selected variation has a development Sharpe ratio near 1.15 and a final-12-month Sharpe ratio near -0.63. The
correct report does not average the contradiction away. It says the selected rule failed to carry its in-sample
performance into the locked period.

## Deflate the Sharpe ratio for the search

The **deflated Sharpe ratio** (DSR) adjusts a selected Sharpe ratio for the number of trials and for the return shape.
Let $\widehat{SR}$ be the selected strategy's per-period Sharpe ratio, computed from $T$ returns, and let $N$
sample strategy Sharpe ratios form the search. With Euler's constant $\gamma$, the multiple-testing threshold used
by the firm is

$$
\widehat{SR}_0 =
s_{\widehat{SR}}
\left[
(1-\gamma)\Phi^{-1}\!\left(1-\frac{1}{N}\right)
 + \gamma\Phi^{-1}\!\left(1-\frac{1}{Ne}\right)
\right],
$$

where $s_{\widehat{SR}}$ is the sample standard deviation of the $N$ trial Sharpe ratios and $\Phi^{-1}$ is the
inverse standard normal CDF. Write $\hat\gamma_3$ for sample skewness and $\hat\gamma_4$ for Pearson kurtosis, not
excess kurtosis. The DSR probability is

$$
\operatorname{DSR} =
\Phi\!\left(
\frac{(\widehat{SR}-\widehat{SR}_0)\sqrt{T-1}}
{\sqrt{1-\hat\gamma_3\widehat{SR}
+\frac{\hat\gamma_4-1}{4}\widehat{SR}^2}}
\right).
$$

The result is per period before annualisation; annualising both the selected Sharpe and the threshold by the same
factor would not change the story, but it would complicate its standard error. For the complete 65-month table the
best annualised Sharpe ratio is about 1.03 and the DSR probability is about 0.87. That is a shrinkage of the claim,
not proof of profitability. The formula assumes enough observations and an honest list of every trial. Missing the
failed trials is impossible to repair by arithmetic.

## Permute the time ordering

A permutation test can answer a different null. Apply the same random row permutation to all variation columns,
retain their contemporaneous relationships, perform the whole walk-forward selection again, and repeat from the same
seed. A shared permutation makes the apparent time ordering exchangeable while preserving the fact that variants move
together. The fraction of permuted paths with an out-of-sample Sharpe at least as large as the observed result,
with the one added to numerator and denominator, is an estimated p-value.

On the 24-by-6 walk-forward run it is about 0.36. That is not evidence that the sequence is predictive. The
permutation is a diagnostic, not a new source of investment alpha: autocorrelation, costs and changing market
conditions all require the assumptions to be stated.

## What the committee should hear

The report names the preregistered hypothesis, every variation, the number of trials, dates and costs. Its figures
reproduce from the supplied function, and its Limitations section says which evidence is absent. An in-sample winner
is a discovery about this data path. A deflated statistic, a walk-forward record and a locked holdout are attempts to
prevent the winner's selection from being mistaken for evidence. None of them turns a simulated or historical
Sharpe ratio into a forecast of future profit.
