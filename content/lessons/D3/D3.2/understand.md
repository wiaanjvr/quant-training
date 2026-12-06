# Naive Bayes and rare events

## A generative calculation with a strong assumption

Dev wants urgent custodian messages identified without overwhelming Operations. Naive Bayes applies Bayes' theorem to a feature vector:

$$
P(c\mid x)\propto P(c)\prod_{j=1}^{m}P(x_j\mid c).
$$

The class $c$ is urgent or routine. The product assumes conditional independence of message features given the class. In real messages, "urgent", "failed" and "settlement" are correlated, so the name "naive" states the known approximation.

Computing in log space avoids products underflowing:

$$
\log\frac{P(c_1\mid x)}{P(c_0\mid x)}
=
\log\frac{P(c_1)}{P(c_0)}
+
\sum_j\log\frac{P(x_j\mid c_1)}{P(x_j\mid c_0)}.
$$

This is a class log-odds score. A sigmoid maps it to a model probability, but the result can be badly calibrated because correlated cues were counted as if independent.

## Priors and likelihoods

Suppose the urgent prior is 0.5 for a balanced training view and one feature is eight times as likely urgent, so likelihoods 0.8 and 0.1. The likelihood ratio is eight, the posterior odds are eight, log-odds about 2.079 and posterior probability 0.889. In an operational rare-event sample the prior may instead be 1/200, which dominates the same evidence differently.

Smoothing prevents an unseen word from receiving likelihood zero. A smoothed Bernoulli or multinomial text model adds a pseudo-count. The smoothing strength is a hyperparameter selected on appropriate validation data, not a guarantee of calibration.

## Accuracy hides the urgent class

If one in 200 messages is urgent, predicting routine every time is 99.5% accurate and has urgent recall zero. The required report begins with the count of urgent messages found, false alerts, queue capacity and precision. A precision-recall curve shows these tradeoffs. ROC can look strong while precision remains inadequate in an imbalanced queue.

Threshold 0.5 is not necessarily tied to operations. A human review capacity of 20 cases a day may permit a threshold that yields at most that many alerts. A missed critical failure may justify even more review. The costs must be stated, and the threshold belongs to time-held-out selection rather than the final test.

## Generative versus discriminative

Naive Bayes models $P(x\mid c)$ and the prior $P(c)$ to infer $P(c\mid x)$. A discriminative model such as logistic regression models the class boundary or conditional distribution directly. The generative view can be data-efficient and gives a simple interpretation, but it pays for an incorrect independence and likelihood model. A discriminative model may need more examples but can capture useful combined cues.

Comparing the two on the same folds and rare-event metric is more informative than a claim that one is intrinsically "Bayesian" or "simple." The best model should produce auditable alerts, calibrated probabilities and manageable computation.

## Failure modes

Repeated phrases violate independence and can multiply evidence many times. A new custodian vocabulary creates unseen words and shifted likelihoods. A prior from one department may not match the deployment base rate. Missing class labels or errors in historic triage contaminate the training truth.

The model should fail closed when a message format or required field is invalid. It should return a routine-like label only when the operational policy says that is the appropriate branch; silently accepting malformed evidence is not a safe default.

## Operational interpretation

A Naive Bayes alert is support for a reviewer. The posterior is conditional on a simple generative model, training labels and prior. It is not proof that a message is fraudulent or urgent. A human reconciles content and action, particularly in client-facing operations.

Report the class prior, smoothing rule, precision, recall and calibration for a later sample. Show how a different plausible base rate changes the alert rate. This makes the rare-event problem visible and prevents a 99.5% accuracy number from disguising an unused detector.

## A base-rate replay

Recompute the urgent posterior with the observed one-in-two-hundred prior and with a plausible prior twice as high. Keep every likelihood fixed. The posterior can change sharply even though the message text has not changed. Operations then sees why the model's alert count and the probability calibration are inseparable from the deployment population. If correlated phrases double-count a rare cue, the posterior may still be confidently wrong. Compare the Naive Bayes result with a smoothed majority baseline and a discriminative model on the same chronologically held-out messages before promoting either probability.
