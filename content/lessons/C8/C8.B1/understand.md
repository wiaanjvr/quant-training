# Committee briefing: the backtest that was too good

**From:** Eleanor Vale, Managing Partner and CIO  
**To:** Quant Lab  
**Purpose:** an evidence-led decision on Aster Ridge Research's founder strategy

## The proposal

Aster Ridge Research has offered the firm a founder strategy. Its slide says **annualised Sharpe ratio 3.06**.
It supplies a point-in-time claim, a Python programme, a monthly return table with thirty variations and a
short list of today's companies. It asks for a USD 25 million allocation.

The firm owns none of the vendor's assumptions until the audit reproduces them. The relevant question is not
whether one line can be made to look good. It is whether a rule could have produced evidence for itself on
each decision date, whether the trades could have been implemented, and whether the selection process was
tested rather than hidden.

The three parts are one chain of custody. Part 1 reconstructs the evidence. Part 2 trades the honest evidence.
Part 3 audits the vendor's search and writes the decision. Later starters include the reviewed functions from
earlier parts so that an imperfect design choice does not block the audit.

## Fixed evidence rules

`audit_panel.csv` is the monthly USD research universe. `date` is the formation date and `return_date` is the
month-end whose `next_return` is earned. Every row represents a company listed at the formation date. Delisted
companies remain until they stop trading, and `next_return` for their final month includes the proceeds
convention used throughout C8. `survivor` is a marker available only at the end of the sample. It is an audit
input, never a live signal.

`founder_facts.csv` records a state effective on one day and published on another. At formation date $t$, only
rows with `published_on <= t` exist. The state in force is the latest `effective_on` among those rows, with the
later `published_on` breaking a tie. Unknown founder data is excluded, not interpreted as zero. A fact that
was true at year end but published in the spring may not affect a January or February decision.

The family universe is all companies with a positive stake in the state in force. On each date:

1. winsorise the stake at that date's first and ninety-ninth percentiles;
2. z-score within sector with sample standard deviation;
3. make the score missing where the sector has fewer than five family companies.

The result is a long table with `date`, `company_id` and `score`, sorted in that order. No output dated $t$ may
depend on a filing, stake, price or return dated after $t$.

`vendor_universe.csv` and the vendor's `vendor_program.py` are intentionally not evidence for this rule. The
programme back-fills today's companies, uses `effective_on` and ranks with the outcome in `next_return`.
`vendor_variations.csv` is the return table left by the programme's thirty variations. They are gross of fees
and costs. `vendor_claim.json` states which of the first twenty-four months produced the advertised maximum.
The first task is to count the effects without mistaking the vendor's label for the data.

## Fixed portfolio rules

Weights decided at formation date $t$ earn the first return row strictly after $t$, the next month's
`next_return`. The reviewed `engine.py` implements C8.6's drift, target timing and turnover. A flat fee is not
used. The dealing desk's `liquidity.csv` and the reviewed `costs.py` price every non-zero trade at its formation
date:

$$
c = \text{commission} + \frac{\text{spread}}{2}
    + 10^4Y\sigma_d\sqrt{\frac{Q}{\text{ADV}}},
$$

where $Q$ is the USD millions traded, $Y=0.5$, and $c$ is basis points of traded value. Commission is 3 basis
points. The audit applies the per-name cost without feeding it back into later weights, exactly as the C8.7
firm convention. AUM is fixed at USD 25 million unless a part says otherwise.
For each of the four company exits, `liquidity.csv` also carries the final quoted liquidity estimate onto the
following formation month, when the engine records the residual liquidation sale. Those rows are explicit inputs,
not values invented by an inner merge.

Monthly risk-free returns are in `risk_free.csv`. They are the USD 3M yield at the previous month end divided
by twelve. Gross, net, strategy and benchmark returns must remain labelled. The benchmark contains the entire
point-in-time universe at each formation date, equal weighted and run through the same timing and cost model.

No check rewards a better Sharpe ratio. Checks test whether your figures are the figures produced by these
rules on the supplied data and on new cases.

## Fixed validation rules

The vendor's 3.06 is a maximum on its first twenty-four months. That window is in-sample. Preserve all thirty
candidate columns when assessing the search. The rolling procedure selects on twenty-four months, earns the
next six, advances six months and annualises the concatenated earned returns. Ties keep the original column
order.

A whole-row permutation changes time order once while preserving every candidate's contemporaneous relationships.
The supplied seed and four thousand draws are fixed. The final twelve months are a locked holdout: the rule is
chosen on the first fifty-three months, then opened once. Compute the Bailey and Lopez de Prado deflated-Sharpe
probability from the full-sample winner and all thirty searched Sharpe ratios. It corrects a selected statistic;
it does not prove economic skill.

`report.md` must contain **Hypothesis**, **Method**, **Results** and **Limitations**. It must state:

- the vendor's in-sample maximum;
- the number of delisted company-months and prematurely available facts found by the data audit;
- the honest gross and net Sharpe ratios and annual cost drag;
- the walk-forward Sharpe ratio, permutation p-value, deflated probability and locked-holdout Sharpe ratio;
- which data are costs, which are uncertainty, which are implementation assumptions, and what remains unknown.

Figures in the report are mechanically checked. Prose is checked for the required sections and length only.
The research judgement remains yours.

## Committee decision

The recommendation must follow the preregistered evidence, not the best headline. It may state that the
vendor's historical selection is interesting. It may not state that it will earn money. A positive
walk-forward number, a negative holdout and an ordinary permutation result cannot be averaged into a forecast.

The audit should conclude with what could be known, what could not be known and what test would be needed next.
The limitations should include missing market conditions, correlated variations, cost-model error, serial
dependence, and the fact that the final holdout no longer exists once somebody reuses it to tune a rule.

