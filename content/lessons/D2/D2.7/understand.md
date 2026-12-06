# Generalised linear models

## Start from the distribution and the mean

Dev wants to forecast failed trade settlements per week. Counts are non-negative integers and a normal residual distribution can predict impossible negative failures. A generalised linear model (GLM) combines a response distribution, a link function and a linear predictor. The conditional mean, rather than an unrestricted real-valued outcome, is modelled:

$$
g(\mathbb E[y\mid x])=\eta=x^\top\beta.
$$

For a Poisson count with exposure $e_i$,

$$
\log \mu_i=\beta_0+x_i^\top\beta+\log e_i,
\qquad
y_i\sim\operatorname{Poisson}(\mu_i).
$$

The coefficient of $\log e_i$ is fixed at one. This offset converts a count into a rate per volume, settlement messages or operating days. Omitting exposure can confuse a week with more business with a week whose failure mechanism worsened.

## A small Poisson example

A week with 5,000 trades and a rate of 0.5 failures per 1,000 has expected count $5,000\times0.0005=2.5$. The log expected count is $\log(0.0005)+\log(5,000)$. If no offset is used, the model compares 2 failures on 1,000 messages with 2 failures on 10,000 messages as the same outcome.

The Poisson variance equals its mean. Small counts are valid, including zero. In code, the $y\log(y/\mu)$ deviance term is defined as zero whenever $y=0$:

$$
D=2\sum_i
\left[
y_i\log\left(\frac{y_i}{\mu_i}\right)
-(y_i-\mu_i)
\right].
$$

For $y=[0,1,2]$ and fitted means $[1,1,1]$, deviance is about 2.773.

## Deviance is not accuracy

Residual deviance measures lack of fit relative to a saturated model for an exponential-family GLM. Compare it with a baseline and inspect residuals. A lower deviance is not a production decision on its own. Dispersion, influential weeks, time dependence and the exposure definition remain.

The Poisson equidispersion assumption can fail. A residual dispersion statistic much larger than one suggests overdispersion: there is more weekly variability than a Poisson mean-variance relation allows. Negative binomial regression or robust standard errors can be considered, but the fit still requires the original count and exposure.

## Link and family should match the outcome

Logistic regression is also a GLM: binomial family with logit link. Gamma or inverse-Gaussian families can model positive continuous losses, though choices must reflect the data-generating mechanism. A normal linear model with Gaussian identity link is another GLM. The framework is useful because the same linear predictor structure can connect to different response constraints.

The link is not arbitrary decoration. If $\mu$ must be positive, a log link guarantees positive predictions. A direct identity link to a Poisson mean could predict a negative expected count. Inverse links must also match the parameter's support and interpretable scale.

## Financial failure modes

Weekly failures can be clustered around a market close, settlement vendor incident or holiday. Rows are not independent simply because they contain counts. The exposure denominator can be delayed or incorrect. Repeated locations may require random effects, grouping or time-aware validation.

Zero inflation is a separate hypothesis: zero-count weeks can arise from "no opportunity" and from an operating system with no failures. Before fitting a complex zero-inflated model, inspect whether the exposure and process definition distinguish those states.

## Operations use

The expected count helps staff a review queue; it is not a quota and does not predict a particular settlement failure with certainty. Report the exposure unit, rate, expected count and uncertainty. Compare with a last-period or pooled-rate baseline on later weeks.

A high-performing count model still depends on systems and operating practices. If a new custodian changes message routing, the observed family and rate can move immediately. Monitor dispersion and invalid outcomes rather than forcing every future week back into the old GLM. The model supports operational planning while people remain accountable for exceptions and client communication.

## Diagnose a count residual

For each later week, compare the raw count with the fitted Poisson mean and divide the squared residual by the mean. A few Wednesdays with large positive Pearson residuals can reveal a settlement-cycle effect that a normal average hides. If the sum of these squared standardised residuals is much larger than the residual degrees of freedom, the equal-variance Poisson assumption is not holding. Check exposure and repeated vendor incidents before adopting a more flexible count model. That diagnostic changes the staffing uncertainty even when the average expected weekly count appears correct.

Plot the residuals with the number of messages or trades on the same axis so a high count is not mistaken for a high rate. The exposure unit belongs in the diagnosis, not only in the model formula.
