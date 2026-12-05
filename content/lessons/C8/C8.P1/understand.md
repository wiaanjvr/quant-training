# Briefing: the investment committee's factor model

**From:** Eleanor Vale, with Tobias Harrow and Naledi Dube
**For:** the Quant Lab
**Purpose:** take one factor idea from a written hypothesis to an honest, costed, out-of-sample research report

## The committee's question

A factor model becomes useful to Vale & Harrow only when it can be reproduced and challenged. It must start with an
economic question, use the companies and disclosures that were knowable on each decision date, and turn a
cross-sectional score into a portfolio that actually trades. The investment committee has asked for one complete
paper on the founder-stake idea used throughout C8.

This project is a **methodological demonstration**, not fresh evidence. The firm's simulated research data has
already been explored in earlier lessons. The report must say that. A new result on an old search is not a pristine
preregistration. Inside this project, the test count is one because the exact definition, cost assumption and
evaluation windows are locked. Any later variation becomes another trial and belongs in a multiple-testing ledger.

## The preregistration comes first

The test is: among family companies at each formation month end, a higher founder stake, standardised within sector,
predicts a higher next-month relative return after the familiar sources of confusion are acknowledged. The mechanism
is a hypothesis, not a fact: a family buying after weakness may know more about the business, while the same buying
may simply capture a mechanical reversal or value exposure. The paper must state the mechanism that could fail.

The preregistration fixes the universe, signal, weights, benchmark, costs and decision hurdle. It does not wait to
see a high Sharpe ratio and then select a favourable quintile. One point-in-time definition is tested:

| Item | Locked definition |
|---|---|
| Formation date | the last screening date in a month, May 2021 to September 2026 |
| Universe | every company listed then with a market capitalisation; delisting returns remain |
| Founder state | the latest effective row among rows with `published_on` no later than that date |
| Signal universe | family companies, meaning founder stake greater than zero |
| Score | clip the date's stake to its 1st and 99th percentiles, then z-score within sector with `ddof=1`; sectors need at least five companies |
| Portfolio | top score quintile, equal weight, formed at that close and earning the next month |
| Benchmark | every company in the point-in-time universe, equal weight, on the same dates |
| Cost | 25 basis points of one-way turnover for both books |
| Evidence | the 24-by-6 expanding walk-forward record and a separately labelled final 12-month holdout |

A target decided at the close of formation date $t$ earns the first return dated after $t$. Its score may use only
rows published by that close. The look-ahead auditor will cut the panel and the founder file independently.
Year-end founder state joined by `effective_on` is therefore wrong even when the row looks useful.

## One factor, one implementation

The score's within-sector z-score is

$$
z_{i,t,s}=\frac{x^{*}_{i,t}-\bar x_{t,s}}{s_{t,s}},
$$

where $x^{*}$ is the winsorised stake and $s_{t,s}$ is the sample standard deviation in sector $s$. The
cross-sectional factor uses the familiar 2 by 3 construction: median market capitalisation for size, the 30th and
70th percentiles for the score, value weights within the corners, and high minus low. Its return is dated by the
month in which it is earned.

The factor itself is not a trade recommendation. The spanning regression asks whether its monthly return is left
unexplained by the firm's `MKT_RF`, `SMB`, `HML`, `QUAL` and `MOM` factors:

$$
f_t=a+\sum_j b_jF_{j,t}+\varepsilon_t.
$$

Standard errors are Newey-West with 3 lags. A wide interval around $12a$ says that the evidence cannot separate a
new premium from zero.

## A portfolio has implementation costs

The long-only portfolio holds the top score quintile. The reviewed backtest starts from cash, changes at a
formation date, lets holdings drift between months, and charges

$$
\text{net}_t=\text{gross}_t-\text{turnover}_t\frac{25}{10{,}000}.
$$

Turnover is buys plus sells against the drifted weights. Both the factor model and the benchmark pay the same
25-basis-point rule. The benchmark is not a free alternative; both records must be constructed like for like.

The costed full-period figures are only descriptive. They do not decide the investment question by themselves. The
primary temporal record concatenates the six-month test windows that follow each expanding 24-month development
window. It is a fixed-rule walk-forward evaluation, so no candidate is chosen on those test rows. The last 12 months
are also reported as a locked holdout. A stronger result in either set would still be one path from this simulated
market.

## Multiple testing remains visible

One test has one p-value. A search over thirty columns has a selected-maximum p-value, not the p-value of a single
column read in isolation. The project therefore reports a `trial_count` and Bonferroni-adjusts the primary
two-sided p-value by $\min(1,Np)$. With $N=1$ the number is unchanged. With thirty trials it is not. A code change,
different quintile, alternative weighting or different cost made after seeing the test result increases $N$. The
report must not describe a post-result variation as a robustness check outside the ledger.

The committee's decision rule is deliberately narrow: do not call the factor supported unless the adjusted
walk-forward p-value is no more than 0.05 and the locked holdout's active return is positive. A negative holdout or
an ordinary p-value is a failure to provide evidence, not proof that the economic story can never work.

## The paper, including its limitations

The final `report.md` has **Hypothesis**, **Method**, **Results**, **Multiple testing** and **Limitations**. Every
figure is written from `FINDINGS`, not typed from the briefing. The prose must distinguish four things:

1. A full-sample backtest describes the history used to build the work.
2. Walk-forward test windows preserve date order but do not create a new market.
3. A locked holdout measures one fixed rule on one final segment; it is not permission to tune again.
4. Simulated screening data can demonstrate method, but it cannot establish a future premium or recommend a trade.

That is the deliverable the committee asked for: a reproducible model and a conclusion bounded by its evidence.
