# Survival analysis

Eleanor wants to know how long listed companies typically survive before they are delisted, and which
characteristics shorten that life. The screening database (`screening.db`, CAP01's universe) records 2,000
companies with their listing dates, some as far back as 1962, and 142 delistings between March 2022 and September
2026: takeovers, failures and withdrawals. Most companies are still listed on 30 October 2026, the database's last
day, so for them the time to delisting is unknown; all we know is that it is longer than what we have seen. Dropping
those companies, or treating them as delisted on the last day, gives a badly wrong answer. Survival analysis is
built for exactly this kind of data.

## Survival and hazard

Let $T$ be the time from an origin (listing) to the event (delisting). The **survival function** is
$S(t) = P(T > t)$, and the **hazard** $h(t)$ is the rate of events at $t$ among those still at risk:
$h(t)\,dt \approx P(t < T \le t + dt \mid T > t)$. They determine each other through
$S(t) = \exp\big(-\int_0^t h(s)\,ds\big)$. A constant hazard $\lambda$ gives the exponential of B5.1,
$S(t) = e^{-\lambda t}$, a memoryless life.

## Censoring and the Kaplan-Meier estimator

A company still listed at the end is **right-censored**: its time is at least the time observed. The
**Kaplan-Meier** estimator uses every company for as long as it was watched. At each distinct event time $t_i$, with
$n_i$ companies **at risk** (still being followed just before $t_i$) and $d_i$ events:

$$
\hat S(t) = \prod_{t_i \le t} \left(1 - \frac{d_i}{n_i}\right), \qquad
\widehat{\operatorname{Var}}\big(\hat S(t)\big) = \hat S(t)^2 \sum_{t_i \le t} \frac{d_i}{n_i (n_i - d_i)}
$$

The second formula is **Greenwood's**. A company censored at exactly $t_i$ is still at risk at $t_i$: events are
counted before censorings at the same time. With no censoring at all, $\hat S$ is simply the share still listed;
censoring is where the product earns its keep. `scipy.stats.ecdf(stats.CensoredData(uncensored=..., right=...))`
computes the same estimate, and its `sf.confidence_interval()` uses Greenwood's variance.

## The trap in this database: delayed entry

The database begins on 1 January 2021. A company listed in 1962 is in it only because it was still listed in 2021;
one that listed in 1962 and failed in 1990 is not in it at all. That is survivorship (B4.2) in survival-analysis
form, called **left truncation** or **delayed entry**: on the age scale (years since listing), the 1962 company
should join the risk set at about age 59, when the database first sees it, not at age 0.

| Years since listing | $\hat S$ ignoring the start | $\hat S$ with delayed entry |
|---|---|---|
| 10 | 0.990 | 0.889 |
| 25 | 0.969 | 0.738 |
| 50 | 0.912 | 0.548 (SE 0.033) |

Ignoring the start counts 1,752 companies "at risk" at age 10, almost all of which were in fact watched only decades
later; the correct risk set is 187. The naive curve says nine companies in ten survive fifty years; the honest one
says about half. The fix is one condition in the risk set: company $j$ is at risk at $t$ only if
$\text{entry}_j < t \le \text{exit}_j$.

Entry must be the date from which an event *could* have been recorded. The database records no delisting before
March 2022. If that is because it did not record them before then, rather than because none happened, each company
should enter on 1 March 2022, and survival to fifty falls from 0.548 to 0.466: the fourteen quiet months had been
counted as time survived.

## Comparing groups: the log-rank test

Fix a **landmark**, 30 June 2023, and follow every company listed on that day to 30 October 2026 (3.33 years).
Group them by what was known on the landmark: whether the latest quarter known by then, in its latest version
published by then (`published_on` on or before it, the C2.7 rule), showed a net loss. Of 1,877 companies, 155 were loss-makers. Using anything published
later would be look-ahead.

The **log-rank test** compares the observed events in a group with those expected if every group shared one hazard.
At each event time, the expected events in group 1 are $d_i\, n_{1i}/n_i$, with variance
$d_i \frac{n_{1i}}{n_i}\big(1 - \frac{n_{1i}}{n_i}\big)\frac{n_i - d_i}{n_i - 1}$. Summed over event times,
$(O_1 - E_1)^2 / V_1$ is approximately $\chi^2_1$; with $k$ groups the same idea gives $\chi^2_{k-1}$. The
loss-makers had 30 delistings where 8.0 were expected: $\chi^2 = 65.5$, $p \approx 6 \times 10^{-16}$. Their
three-year survival is 0.819 against 0.958. Sector, by contrast, gives $\chi^2 = 6.3$ on 9 degrees of freedom,
$p = 0.71$. `scipy.stats.logrank` handles two groups and reports $z$, whose square is the $\chi^2$.

## Proportional hazards: the Cox model

To weigh several characteristics at once, the **Cox model** writes the hazard of company $j$ as
$h_j(t) = h_0(t)\exp(\boldsymbol\beta^\top\mathbf{x}_j)$: a baseline hazard, left unspecified, scaled by a
**hazard ratio** $e^{\beta}$ per unit of each covariate. The baseline cancels from the **partial likelihood**, which
with Breslow's handling of ties is

$$
\log L(\boldsymbol\beta) = \sum_{t_i} \left[\sum_{j \in D_i} \boldsymbol\beta^\top\mathbf{x}_j - d_i \log \sum_{j \in R_i} e^{\boldsymbol\beta^\top\mathbf{x}_j}\right]
$$

where $D_i$ are the companies delisted at $t_i$ and $R_i$ those at risk. Maximise it numerically, and take standard
errors from the observed information (B5.1). With the loss flag alone, $\hat\beta = 1.57$ (SE 0.22): a hazard ratio of
4.8. Add the log of one plus the twelve-month price change to the landmark, known for 1,859 of the companies (on
which the loss flag alone gives 5.0): the loss flag's hazard ratio falls to 2.8, and a 50% price fall carries a
hazard ratio of 1.9. The two covariates overlap: failing companies both lose
money and see their shares fall.

## The caveat

A hazard ratio is an association, not a cause: share prices fall *because* a failure is coming. "Delisted" lumps
together takeovers, which shareholders welcome, failures and withdrawals, whose hazards move differently; a proper
analysis treats them as competing risks. Proportional hazards is an assumption to check, not a fact. And three and
a third years after one landmark is a short window on lives measured in decades.
