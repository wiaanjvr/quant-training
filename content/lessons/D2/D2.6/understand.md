# Logistic regression

## Predict a probability, then make a decision

Camille needs warning before a dividend is cut. The target is binary, but the most useful output is not only a label. Logistic regression models a linear log-odds score:

$$
\eta=x^\top\beta,
\qquad
p(y=1\mid x)=\sigma(\eta)=\frac{1}{1+e^{-\eta}}.
$$

The fitted coefficient changes the log-odds, not probability by a constant amount. At one point on the curve a one-unit change has a different probability effect than at another. Maximum-likelihood estimation is equivalent to minimising binary cross-entropy:

$$
L=-\frac{1}{n}\sum_i
\big[y_i\log p_i+(1-y_i)\log(1-p_i)\big].
$$

A confident error is expensive. If the label is one and the model returns 0.01, the log loss is high. Probabilities of exactly zero or one require care because $\log 0$ is undefined.

## The base rate matters

Dividend cuts may be rare. If cuts occur in one of 200 companies, predicting "no cut" for all rows achieves 99.5% accuracy and zero recall. The model has not found any event. Precision asks how many alerts were true, recall asks how many true events were found, and the precision-recall curve exposes the operating range.

At threshold $t$, predict one when $p\geq t$. A 0.5 threshold is a default, not a business optimum. If missing a dividend cut is costly for a client income portfolio but analysts can review 30 companies a week, Camille should define a target recall or alert capacity and choose a threshold on validation, not on the final test.

## Calibration and ranking

ROC AUC measures ranking across all thresholds. It can look useful when precision remains too low to operate. A calibrated model answers a different question: among cases scored around 0.30, does a cut happen roughly three times in ten? A reliability table groups predictions into bins and compares mean forecast with observed rate.

Calibration can change through time, base rate and sector. A Brier score $\frac{1}{n}\sum (p_i-y_i)^2$ can measure squared probability error. A calibration map must be fitted only on permitted training data and then applied to later predictions.

## A visible check

For labels $[1,0]$ and probabilities $[0.8,0.25]$, cross-entropy is

$$
-[\log(0.8)+\log(0.75)]/2
\approx0.2554.
$$

At threshold 0.5 the predictions are one, zero: perfect in this tiny example. That does not establish reliability. In a larger test, report confusion counts, precision, recall, false-alert count, Brier score and calibration by probability bucket.

## Failure modes

Perfect separation can drive ordinary logistic-regression coefficients to infinity without regularisation. Highly correlated accounting features can make them unstable. A target event label that was revised later creates leakage before calibration is considered.

Threshold decisions can also leak when chosen on the final test. The threshold is a policy hyperparameter. The model's score and the threshold's operating cost must be reviewed on the same information boundary as the model.

## Advice boundary

A predicted 30% cut probability supports a research review list. It is not advice that a holding should be sold and not a guarantee that three of every ten companies in a client portfolio will cut. The class threshold, base rate and review population must stay attached to the percentage.

The model can be useful when calibrated, better than the analyst or prior baseline in later periods and operationally reviewable. A raw AUC lift with poor calibration or 50 alerts per quarter for two true cuts may still be refused. Report what the probability means and the costed threshold so a colleague can challenge the decision.

## The adviser workflow in one probability bucket

Create a held-out reliability table with ten bins or with bins of operational size. In a 0.20 to 0.30 bucket, compare the mean forecast with the observed cut rate. Suppose it contains 40 holdings, mean forecast 0.27 and seven cuts: the observed rate 0.175 is lower. Investigate sector and base-rate drift before changing the threshold. The class decision can still be useful at a lower cut-off, but the number 27% cannot be repeated to an adviser unchanged. Keep that bucket, the alert count and missed cases together so ranking, calibration and queue capacity cannot be confused.

Record the candidate thresholds that were infeasible. A recall-maximising cut-off that flags every holding is mathematically well defined but operationally absent from the eligible list. That separation makes it possible to audit the final choice without reopening the final period.
