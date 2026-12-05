# Anomaly detection platform

Operations checks transactions by eye, research finds bad data when a number looks odd in a meeting, and risk hears about unusual portfolios from clients. The firm wants one anomaly detection platform covering transactions, market and fundamental data, and client portfolios, producing a short list each morning that a person can actually review.

## The capstone decision

This project is evidence of a system, not a claim that its historical score can be repeated. The three
parts build the evidence boundary, the working evaluation and the operating decision. A candidate model
must be compared with a named naive baseline on data it did not influence. Preprocessing, feature selection
and parameter choice belong inside the training process, never in the final test.

## Deliverables

- Detectors for transactions, price and fundamentals data, and portfolio drift
- A scoring and ranking layer with an explanation for each alert
- A triage workflow that records reviewer decisions and feeds them back
- An evaluation of alert precision using seeded and historical anomalies

## Constraints

- Almost no labelled anomalies exist
- Genuine market events must not be flagged as data errors
- The daily alert volume must stay within what two people can review
- Detectors must not use information from after the event they score
- Every alert must be explainable to a non-technical reviewer

## Assessment

- Detection of seeded anomalies of several kinds
- False-alarm rate on clean periods and on real market stress
- Stability of scores across retraining
- Quality of alert explanations
- Use of reviewer feedback without leaking it into evaluation

The written decision must state the validation period, baseline, likely drift, cost or human workload,
and the reason the model should continue, retrain or retire. No historical predictive performance is
presented as proof of future profitability.
