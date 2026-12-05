# C8 definitions sheet

The one place where module C8 (Quantitative Research) fixes its research universe, point-in-time rules, signal
definitions and evaluation statistics. C8.1 to C8.5 wrote the first version; C8.6 to C8.11, C8.P1, C8.B1 and CAP03 read
it before they start and reuse it verbatim. Where a lesson needs something else, it says so in its brief and says why.
Checks reproduce these to `closed_form` or `numerical` tolerance, so every choice below is deliberate.

`c4_definitions.md` still holds, above all its section 10 (monthly work on the screening database), section 11 (factor
regressions) and section 8 (`qcheck.backtest`). This sheet only adds to it. Edit this file with targeted edits; never
rewrite it wholesale.

## 1. The research universe and point in time

All C8 cross-sectional work is **monthly, on `v1/screening/screening.db`, in USD**, exactly as c4_definitions.md
section 10: month ends are the last date with prices in each calendar month; prices are converted to USD with the same
day's rate; returns are price returns, gross, with the **delisting return** for a company that stops trading during the
month.

- **Formation dates.** Month ends from **2021-05-31** (the first filings are published in April 2021) to **2026-09-30**
  (the last month whose following month is in the data): **65 formation months**. A signal formed at month end $t_k$ is
  judged on the return of the month ending $t_{k+1}$, its `next_return`.
- **Listed on a date.** A company is in the universe at $t$ when it has a close on $t$ (screening.db has prices only
  while a company is listed: `listed_on <= t` and (`delisted_on` is NULL or `t < delisted_on`)) and a market cap at $t$
  (a known quarter with `shares_m`). Companies that delist later are **in** the universe until they delist. A universe
  of today's companies (the vendor's `vendor_prices.csv`) is survivorship bias.
- **Which price.** The USD close on $t$. Never a later close, never a close from another company's month end (the vendor
  file stamps each company at its own month end; the database's month end is the last date with any price).
- **Which filing.** At $t$ the firm knows the filings with `published_on <= t`; the latest known quarter, in the version
  in force (c4_definitions.md section 10). `vendor_fundamentals.csv` is stamped at `period_end` with the final restated
  figures: look-ahead twice over.
- **Characteristics** at $t$ are c4_definitions.md section 10's: `mcap` (USD millions), `bm`, `roe` (quality), `mom`
  (12-1) and `vol`.
- **Size, value and quality controls** (sections 5 and 6): `size` = $\ln(\text{mcap})$, `value` = $\ln(\text{bm})$
  (defined where `bm` is), `quality` = `roe`; `momentum` = `mom` when a lesson adds it.

## 2. The founder data (`v1/research/founders.csv`)

Built by `content/datasets/generators/build_founders.py` (seed 20261202), described and measured in
`v1/research/manifest.json` under `founders`. Read that section before using it. In short:

| Column | Meaning |
|---|---|
| `company_id`, `ticker` | as in screening.db |
| `effective_on` | the day the row's state became true: the listing (prospectus), a founder stepping down, or 31 December for an annual report |
| `published_on` | the day the firm could know it: the listing day, the annual report (the day the fourth-quarter filing was first published), or the delisting notice |
| `source` | `prospectus`, `annual_report`, `delisting_notice` |
| `founder_ceo` | 1 if the founder is chief executive, else 0 |
| `founder_stake` | the founding family's share of the shares, a decimal; 0 if none |

- **State in force at $t$**: the row with the **latest `effective_on` among the company's rows with
  `published_on <= t`** (ties: the later `published_on`). Every row repeats both fields. Before a company's first row is
  published its founder data is **unknown** (excluded, not zero). In pandas: filter on `published_on <= t`, sort by
  `effective_on`, keep the last row per company; or `pd.merge_asof` on `published_on` (no row in this file is published
  out of `effective_on` order). **Sort the founder rows by (`published_on`, `effective_on`) before `merge_asof`**: a step
  down and the year-end stake are often published in the same annual report, on the same day, and sorting on
  `published_on` alone can let the earlier state win (reversing those ties changes 258 company-months). `pit.py` in C8.2's later stages is the reviewed
  join (`founder_state(panel, founders, dated_by="published_on")`).
- **Year-end dating** (the trap): joining on `effective_on` instead. It uses each year-end stake from 1 January,
  two to four months before the annual report, and each step down up to fourteen months before anyone was told.
- **Founder-led** at $t$: `founder_ceo == 1` in force. **Family company**: `founder_stake > 0` in force.
- **The founder signal** (Tobias's idea, from C8.2 on): the **founder stake** of family companies. Founder-led
  companies are all family companies (a founder-led stake is never below 0.01). The **founder-led spread** is the
  binary version: equal-weighted mean `next_return` of founder-led companies minus that of the other companies with
  known founder data, per formation month.

What the data does, by construction (the manifest has the rules): founder-led companies are commoner among technology
and healthcare, small, young and later-failing companies; the family **buys after the share has fallen over the calendar
year and sells into strength** (and sells when the company makes a loss), so a high stake partly means last year's
loser. In this simulated market prices revert towards fundamentals, so that is the built-in reversal and value effect,
wearing a founder's clothes. Nothing about founders enters any price.

## 3. Standardising a cross-sectional signal (C8.3)

On each formation date, separately:

1. **Universe**: the companies the signal is defined for (for the founder signal, family companies in the universe).
2. **Winsorise** the raw measure at the date's 1st and 99th percentiles (pandas `quantile`, linear interpolation, over
   that date's universe), with `clip`.
3. **Within sector, z-score**: $(x - \bar x_{s,t}) / s_{s,t}$, the mean and sample standard deviation (`ddof=1`) of the
   winsorised values in the company's sector on that date. A sector with fewer than **5** companies on a date gets NaN
   (no comparison of like with like is possible).

This is the firm's **founder score**. The **rank** alternative is the within-sector percentile rank,
`groupby([date, sector]).rank(pct=True)` (average ranks for ties); a lesson that uses it says so. Pooled (not
within-sector) versions are named as such: "raw" means steps 1 and 2 only.

## 4. Evaluating a signal (C8.3, C8.4)

- **Information coefficient (IC)** at $t$: the **Spearman** correlation between the score at $t$ and `next_return`,
  across companies with both (`a.corr(b, method="spearman")`, average ranks for ties). The IC series is **dated by the
  formation date** $t$.
- **Mean IC** and its **t-statistic**: classical $\bar{IC} / (s_{IC}/\sqrt{n})$ with $s$ `ddof=1` and $n$ months; the
  firm's headline is the **Newey-West** version (a regression of the IC on a constant, 3 lags, Bartlett weights
  $1 - l/4$, no small-sample factor, as c4_definitions.md section 11), because an annually updated signal gives
  overlapping, autocorrelated ICs. **ICIR** = $\bar{IC} / s_{IC}$ (monthly, not annualised).
- **IC by horizon** $h$: the Spearman correlation between the score at $t_k$ and the return of the single month ending
  $t_{k+h}$ (delisting returns included; a company already delisted has no return). $h = 1$ is the IC.
- **Quantile portfolios**: on each date, quintiles by `pd.qcut(score.rank(method="first"), 5, labels=False) + 1` (1 lowest,
  5 highest) among companies with a score and a `next_return`; **equal-weighted** mean `next_return` per quintile. The
  **long-short spread** is Q5 minus Q1, **dated by the month in which it is earned** (as factor returns, c4 section 10),
  annualised ×12, classical and Newey-West t. Equal weights measure the signal across companies; value weights (by
  `mcap` at $t$) measure what a large investor could hold: report value-weighted as the second view when it matters.
- **Turnover of a quintile**: the share of its companies at $t_k$ that were not in it at $t_{k-1}$, averaged over months.
  Portfolio (weight) turnover for backtests is `qcheck.backtest`'s.

## 5. Neutralising a signal (C8.4)

On each formation date, among companies with the score and every control:

- **Controls** are z-scores (winsorised 1st/99th, then $(x - \bar x)/s$, `ddof=1`, across the date's companies, not
  within sector) of `size`, `value` and `quality` (section 1); add `momentum` when the lesson says so.
- **Neutralised score**: the residual of the cross-sectional OLS of the score on an intercept and the controls. Its IC
  is the **neutralised IC**.
- **Fama-MacBeth**: on each date, OLS of `next_return` on an intercept, the score and the controls; the coefficient on
  the score is that month's premium per unit of score. Report the mean over months, the classical t and the
  Newey-West t (3 lags).
- **Enough companies**: a date enters a neutralisation or a Fama-MacBeth regression only when at least **50** companies
  have the score (or the dependent variable) and every control. `roe` needs four consecutive known quarters, so the
  months before February 2022 have no controls at all: neutralised results cover **56** formation months, not 65. The
  z-scores of the controls are computed among the companies that enter that date's regression.
- **Spanning test**: build the signal into a factor **the way the library builds its own** (c4_definitions.md section 10's
  2x3 sort: size breakpoint at the median `mcap` of every company that date, the signal's 30th and 70th percentiles
  among the companies that have it, four corners value-weighted by `mcap`, $\tfrac12(SH + BH) - \tfrac12(SL + BL)$, dated
  by the month earned). Regress it on the library's factors (`factors_monthly.csv`), all together, with an intercept,
  on the months where all exist (c4_definitions.md section 11). Alpha = 12 × intercept, Newey-West t (3 lags), 95%
  interval on the t distribution with $n - k$ degrees of freedom. An equal-weighted quintile spread regressed on the
  value-weighted library mixes a difference in construction with a difference in content: on the founder data it gives
  an alpha well above the 2x3 factor's, for that reason alone. A long-short factor is already an excess return: no
  risk-free rate.

## 6. Time series (C8.5)

- **Log prices** $p_t = \ln P_t$; log returns $\ell_t = p_t - p_{t-1}$ (`log_return`).
- **Random walk**: $p_t = p_{t-1} + \mu + \varepsilon_t$; two independent random walks regressed on each other give a
  **spurious regression**: an $R^2$ and a t-statistic that grow with the sample instead of vanishing.
- **Dickey-Fuller regression** (no augmentation lags in C8.5): $\Delta y_t = a + \gamma\, y_{t-1} + e_t$ by OLS; the
  statistic is the classical t of $\hat\gamma$. Reject a unit root when it is below the **Dickey-Fuller** critical value
  with a constant, **-2.86** at 5% (-3.43 at 1%, -2.57 at 10%; asymptotic). The t distribution's -1.65 is the wrong
  yardstick.
- **Engle-Granger** (two series): OLS $y_t = a + b\,x_t + u_t$, then the Dickey-Fuller regression on the residuals
  without a constant, $\Delta \hat u_t = \gamma\, \hat u_{t-1} + e_t$; cointegrated at 5% when the t of $\hat\gamma$ is
  below **-3.34** (MacKinnon's asymptotic value for two variables with a constant; -3.90 at 1%, -3.04 at 10%). The
  ordinary Dickey-Fuller value is too lenient here because $\hat b$ was chosen to make the residuals look stationary.
- **Half-life** of an AR(1) with coefficient $\phi$: $\ln 0.5 / \ln \phi$ periods.
- **Rolling estimation**: a window ending at $t$ uses observations dated $\le t$ only, and is dated $t$ (pandas
  `rolling`, never `center=True`).

## 7. Measured properties of the founder signal (for C8.6 onwards)

From the manifest (`founders.measured`), 65 formation months, all on this simulated market only:

| Measure | Value |
|---|---|
| Founder-led share of the universe; in technology; small (≤ median mcap); big | 0.18; 0.41; 0.22; 0.14 |
| Family companies (stake > 0) | 0.39 of the universe |
| Raw stake and log mcap, Spearman per date (mean) | -0.29 |
| Founder-led minus others, clean (all companies, published dating) | -1.4% a year, t -1.0 |
| Raw stake IC, clean | 0.010, t 1.8 (Newey-West 1.9); quintile spread 3.3% a year, t 1.7 |
| Founder score (within sector) IC, clean | 0.006, t 1.2; quintile spread 1.6% a year, t 1.1 |
| Neutralised on size, value, quality | IC 0.005, t 0.7; Fama-MacBeth t 0.7 |
| ... and momentum | IC 0.004, t 0.6 |
| Founder score IC at 1, 3, 6, 12 months | 0.006, 0.004, 0.000, -0.007 |
| Top-quintile turnover | about 3% of names a month (the stake changes once a year) |

The traps (raw stake, Q5-Q1 a year and its t; founder-led spread):

| Data | Raw stake IC (t) | Quintile spread (t) | Founder-led spread (t) |
|---|---|---|---|
| Vendor file (survivors, listing currency, month-end rows only), dated by `effective_on` | 0.017 (2.9) | 5.5% (2.7) | 0.1% (0.05) |
| Survivors only, `effective_on` | 0.018 (3.1) | 6.1% (3.0) | 0.1% (0.1) |
| Survivors only, `published_on` | 0.013 (2.3) | 4.9% (2.5) | 0.0% (0.0) |
| All companies, `effective_on` | 0.016 (2.7) | 4.8% (2.3) | -0.3% (-0.2) |
| **All companies, `published_on` (clean)** | **0.010 (1.8)** | **3.3% (1.7)** | **-1.4% (-1.0)** |

Eleanor's signal (C8.3 Master, C8.4), 65 formation months unless stated:

| Measure | Value |
|---|---|
| IC; sd; ICIR; classical t; Newey-West t | 0.0098; 0.0393; 0.25; 2.02; 2.25 |
| IC at 1, 2, 3, 6, 12 months | 0.0098, 0.0087, 0.0076, 0.0030, -0.0064 |
| Equal-weighted quintile spread | 3.1% a year, t 2.04 |
| Top-quintile turnover | 3.5% of names a month (about 10% in March and April) |
| Neutralised on size, value, quality (56 months) | IC 0.0043, Newey-West t 0.70; quintile spread 0.7% a year, t 0.31 |
| Fama-MacBeth (56 months), Newey-West t | signal 0.98 (0.05% a month per unit); size -1.26; value 3.74; quality 2.66 |
| FOUNDER, the 2x3 factor | 2.2% a year, Newey-West t 1.05 (65 months) |
| FOUNDER on MKT_RF, SMB, HML, QUAL, MOM (56 months) | alpha 2.3% a year, t 0.74, 95% interval -4.0% to 8.7%; QUAL 0.33 (t 2.9), SMB -0.42 (t -2.8), MKT_RF 0.11; R-squared 0.21 |

Consequences for later lessons: the honest founder signal is weak, and what there is of it is the market's built-in
reversal and value effect; the strong versions exist only in the traps. Its turnover is low, so a context that assumes
"half the portfolio every month" (C8.7) needs a different signal or a monthly-rebalanced variant (for example, a
reversal or value score from section 1's characteristics). A Sharpe ratio of 1.4 "after thirty variations" (C8.11) is
reachable by searching variations of the trap versions or of the clean one; say which.

## 8. Data used by C8.1 to C8.5 (to avoid repeats)

| Lesson | Data |
|---|---|
| C8.1 | no data opened (the plan comes first); the broker's purpose-built log of 40 founder variations (`broker_trials.csv`, Master) |
| C8.2 | `research_panel.parquet` (the clean monthly panel), `founders.csv`; Dev's survivor-only, year-end-dated `dev_dataset.parquet` (Master) |
| C8.3 | `founder_panel.parquet` (the panel with the founder state in force, published dating); the raw inputs and `quarterly_income.parquet` (every filing version's net income) for Eleanor's profitable-founder signal (Master) |
| C8.4 | `signal_panel.parquet` (the founder panel with `score` and Eleanor's `signal`); `factors_monthly.csv` |
| C8.5 | simulated random walks; purpose-built price pairs (`c8a/c85/`) |

**The panels.** `research_panel.parquet` has one row per company and formation month end with a market cap: `date`,
`company_id`, `ticker`, `sector`, `mcap`, `bm`, `roe`, `mom`, `next_return` (USD, delisting return included),
`return_date` (the month end at which `next_return` is earned) and `survivor`. Market caps are rounded to USD 10,000 and
ratios and returns to six decimal places. `founder_panel.parquet` adds `founder_ceo` and `founder_stake` (published
dating); `signal_panel.parquet` adds `score` and `signal`. All are built by `lesson_files/c8a/gen_panels.py` and
`gen_c84.py` with `build_founders.py`'s functions; reuse them rather than rebuilding the characteristics (the
look-ahead auditor calls a function several times, and building characteristics from the filings takes about a
second per call).

**Eleanor's signal** (`signal`, C8.3 Master and C8.4): the founder score of section 3 computed only among family
companies whose **latest known quarter** (C4.8's rule, in its version in force) has `net_income_m` above zero; a missing
figure is not a profit. It leaves out 7.5% of family company-months. It is a variation chosen after the plain score
was seen: any later lesson that uses it says so.

Generators and every prose figure's script: `content/datasets/generators/lesson_files/c8a/`.

## 9. The backtest engine (C8.6; reused by C8.7 onwards, C8.P1, C8.B1, CAP03)

C8.6's Implement builds the firm's engine; its reviewed version ships as `engine.py` in later stages' `files/`. It is
`qcheck.backtest` (c4_definitions.md section 8) plus a `trades` table, and checks reproduce it at `numerical` tolerance:

```python
backtest(weights, returns, cost_bps=0.0, lag=1, risk_free=None, periods_per_year=252) -> dict
```

- `returns`: DataFrame of simple returns, rows = dates in order, columns = assets; gross of costs. A missing return
  counts as zero. `weights`: DataFrame of **target** weights, rows = **decision dates** (every row of `returns`, only
  the rebalance dates, or dates that are not in `returns` at all, such as a weekend), columns = assets (a subset of
  `returns`' columns; a missing weight is zero).
- **Timing.** A target decided on date $d$ takes effect on the first row of `returns` dated after $d$ (`lag=1`), or
  `lag - 1` rows later; it earns that row's return. When several decisions take effect on the same row, the last one
  wins. A decision whose row falls beyond the data is ignored.
- **Drift.** Between trades, $w_{i} \leftarrow w_{i}(1 + r_{i,t}) / (1 + \text{net}_t)$ (net, so that costs shrink the
  denominator); all zeros if $1 + \text{net}_t \le 0$.
- **Trades and turnover.** On a row where a target takes effect, `trades` = target minus the drifted weights (zero on
  other rows) and turnover = $\sum_i |\text{trade}_i|$. The first purchase from cash counts (turnover 1.0 for a fully
  invested start). Turnover is buys plus sells: replacing half the names of a fully invested, equally weighted book is
  about 1.0; replacing all of them is 2.0. The firm's costs are `cost_bps` on every unit traded ("one-way turnover" in
  c4_definitions.md means exactly this sum).
- **Cash.** Whatever the weights leave over earns `risk_free` (a Series of per-period rates dated like `returns`; zero
  when `None` or missing on a date). gross$_t = \mathbf{w}^\top\mathbf{r}_t + (1 - \sum_i w_i)\,r_{f,t}$; net$_t$ =
  gross$_t$ - turnover$_t$ × `cost_bps` / 10,000.
- **Output** (every Series indexed like `returns`): `gross`, `net`, `turnover`; DataFrames `held` (weights earning each
  row's return) and `trades`; metrics on **every row** of `net` (rows before the first trade included: a brief that wants
  them out passes `returns` from the first row a target earns): `annual_return` = $(\prod(1 + \text{net}))^{p/n} - 1$
  with $p$ = `periods_per_year`, `volatility` = std(net, ddof=1)$\sqrt p$, `sharpe` = mean(net - $r_f$)/std(net -
  $r_f$, ddof=1)$\sqrt p$ (raw returns when `risk_free` is None), `max_drawdown` (A1.4, negative decimal) and
  `average_turnover` (mean of `turnover` over every row, the first purchase included).
- **Monthly work on the screening panel.** `returns` = `panel.pivot(index="return_date", columns="company_id",
  values="next_return")` (65 rows, 2021-06-30 to 2026-10-30); weights indexed by formation `date`; `periods_per_year=12`;
  `risk_free` = `factors_monthly.csv`'s `RF` (USD 3M yield at the previous month end / 12, dated by the month earned).
  Targets for companies that are in the universe only: a delisted holding's proceeds sit as a drifted weight until the
  next rebalance sells it (and the turnover counts that sale).
- **Signals in long format.** A cross-sectional signal or target function on the panel returns a long DataFrame
  (`date`, `company_id`, numeric columns), sorted by `date` then `company_id`, so that the look-ahead auditor
  (`date_column="date"`) compares like with like; a wide pivot changes shape when the history is cut. Checks call such
  functions on the panel **without** `next_return` and `return_date` (the auditor's cut at $t$ keeps the row dated $t$,
  whose `next_return` is next month's), and pass past returns as a separate table dated by the month earned.

### The founder portfolio (C8.6 onwards)

At each formation date $t$, among companies with a founder `score` (section 3) on $t$, in (`date`, `company_id`) order:
quintiles by `pd.qcut(score.rank(method="first"), 5, labels=False) + 1`; hold quintile 5, **equal weights**, long only,
fully invested, rebalanced monthly to equal weights. **Benchmark**: every company in the universe on $t$, equally
weighted, rebalanced monthly (like for like with an equal-weighted portfolio). Gross of costs unless costs are applied.
**Active return** = portfolio net minus benchmark net, monthly; annualised ×12; its $t$ = mean / (sd / $\sqrt n$).

## 10. Trading costs (C8.7 onwards)

The screening database has no trades or quotes. The firm's dealing desk supplies **liquidity estimates** for every
company-month of the research panel, `liquidity.parquet` (`content/datasets/lessons/C8/`, built by
`lesson_files/c8b/gen_liquidity.py`), a stated function of what was known at $t$:

| Column | Definition |
|---|---|
| `daily_vol` | sample sd (`ddof=1`) of the company's USD monthly returns over the (up to) 12 months ending at $t$, divided by $\sqrt{21}$; at least 3 returns, otherwise the median `daily_vol` of that date |
| `adv_usd_m` | average daily value traded, USD millions: $0.005 \times$ `mcap` (half of one per cent of the company a day) |
| `spread_bps` | quoted bid-ask spread in basis points of the mid: $15\,(\text{mcap}/1000)^{-0.45}\,(\text{daily\_vol}/0.02)$, clipped to [2, 300] |

Values are rounded: `daily_vol` to 6 places, `adv_usd_m` to 4, `spread_bps` to 0.1.

- **Cost of a trade**, in basis points of the value traded $Q$ (USD millions), the firm's convention:
  $$c = \text{commission} + \tfrac12\,\text{spread} + 10^4\, Y\, \sigma_d \sqrt{Q / \text{ADV}}$$
  commission 3 bps, $Y = 0.5$ (the **square-root impact law**; the coefficient is a firm convention, not a law of
  nature: published estimates are of order one), $\sigma_d$ = `daily_vol`. The money cost is $Q \times c / 10^4$.
- **Which liquidity.** A trade decided at formation date $t$ is executed at $t$'s close and priced with $t$'s row.
- **Net of costs** (per name): the trades of the **gross** (zero-cost) simulation, $|\text{trade}_{i}| \times$ AUM =
  $Q_i$, each at its own $c_i$; the month's cost is $\sum_i |\text{trade}_i|\, c_i / 10^4$ of the portfolio, subtracted from
  that month's gross return. Costs do not feed back into later weights (the feedback is below 1e-4 of the cost here); a
  flat `cost_bps` in the engine does include it, so the two are different conventions and a check uses one.
- **Months.** Every C8.7 figure averages over the same months: those in which the strategy holds positions (from the
  first month its first target earns), the first purchase from cash included. Then at the break-even cost the net
  active return is exactly zero.
- **Break-even cost** (bps per unit traded) = annual gross active return / annual turnover × 10,000, annual turnover =
  mean monthly turnover × 12.
- **Capacity**: the AUM $A^*$ at which the mean net active return is zero. With fixed costs $F$ (commission and half
  spread, a year) and impact $k\sqrt A$ a year, $A^* = ((G - F)/k)^2$ when the gross active $G > F$, else 0.
