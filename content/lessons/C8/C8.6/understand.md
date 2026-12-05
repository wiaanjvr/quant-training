# Backtesting

Naledi Dube has read the founder work and asks the question a portfolio manager asks: what would a portfolio that had
followed the founder signal actually have earned? An information coefficient of 0.006 is a correlation, not a return.
To turn a signal into a return you have to **simulate every decision**: on each date, what the firm knew, what it
would have held, what that cost, and what happened next. That simulation is a **backtest**, and almost every famous
backtest failure is a failure of its plumbing, not of its idea.

## Anatomy of an event-ordered backtest

The firm's engine is one loop over the dates, in order. On each row it does four things, always in the same order:

1. **Trade**, if a new target takes effect on this row: the trade is the target minus the weights currently held.
2. **Record** the weights held, which are the weights that earn this row's return.
3. **Earn** the row's return: $\text{gross}_t = \mathbf{w}^\top\mathbf{r}_t + (1 - \textstyle\sum_i w_i)\,r_{f,t}$, with any
   weight left over held as cash at the risk-free rate.
4. **Drift**: each weight grows with its own return, $w_i \leftarrow w_i(1 + r_{i,t}) / (1 + \text{net}_t)$ (C4.2).

Because the loop only moves forward, nothing on row $t$ can depend on row $t + 1$. That is the whole point of writing it
as a loop: a vectorised shortcut such as `(weights.shift(1) * returns).sum(axis=1)` gets the timing right only if the
shift is right, and it silently assumes the weights are reset to target every day for free.

## Signal date, trade date, execution lag

Three dates belong to every decision:

| Date | Meaning | In the engine |
|---|---|---|
| decision (signal) date $d$ | the close at which the target is computed, from data known by then | the index of `weights` |
| trade date | the close at which the trade is done | $d$ itself (`lag=1`), or a row later (`lag=2`) |
| first return earned | the first row after the trade | the first row of `returns` dated after $d$, plus `lag - 1` |

A target decided at Monday's close cannot earn Monday's return: Monday's return is how the close was reached. An engine
that lets it is a **look-ahead** engine, and the result is spectacular. In this lesson's playground, a rule that holds
the fifteen shares that rose most "today" has a Sharpe ratio of 27 when it is allowed to earn today's return, and 0.74
when it holds them from today's close, as it must. Trading a day later still (`lag=2`, an order placed the next morning
and filled at that close) gives 0.65.

Monthly research data has the same three dates. A score formed at the month end $t$ uses the filings and founder rows
published by $t$ (C8.2), is traded at $t$'s close, and earns the month ending at the next month end: `next_return` on
the panel. The universe on each date is the companies listed then, including those that later delist, whose last month
earns its delisting return.

## Turnover and costs

On a row with a trade, **turnover** is $\sum_i |w^{\text{target}}_i - w^{\text{drifted}}_i|$, buys plus sells. Buying a
portfolio from cash is 1.0; replacing half the names of a fully invested equal-weighted book is about 1.0; replacing
all of them is 2.0. Even a portfolio whose names never change trades, because drift has to be traded back to equal
weights. Costs are basis points on every unit traded, charged on the row where the trade takes effect:

$$
\text{net}_t = \text{gross}_t - \text{turnover}_t \times \frac{\text{cost\_bps}}{10{,}000}
$$

C8.7 replaces the flat rate with a cost model. The playground's one-day rule turns over 1.47 of the portfolio a day:
at 10 bps that is about 37% a year of costs against a gross return of 13%.

## Reading a backtest

The engine reports, on the net series:

| Metric | Definition |
|---|---|
| compound annual return | $\big(\prod_t (1 + \text{net}_t)\big)^{p/n} - 1$, $p$ periods a year |
| volatility | $\operatorname{std}(\text{net}, \text{ddof}=1)\sqrt{p}$ |
| Sharpe ratio | mean of $\text{net}_t - r_{f,t}$ over its standard deviation, times $\sqrt p$ (C4.6) |
| maximum drawdown | the most negative $V_t / \max_{s \le t} V_s - 1$ (A1.4) |
| average turnover | mean turnover per row |

A portfolio's numbers mean little alone. Set them beside a **benchmark** built the same way without the signal, and
look at the **active return**, portfolio minus benchmark each period, with its $t$-statistic.

The founder portfolio (the top fifth of the founder score each month, equally weighted, gross of costs) compounded at
9.69% a year from June 2021 to October 2026, against 9.16% for every company in the universe equally weighted. The
Sharpe ratios are 0.50 and 0.46, the worst falls 11.0% and 11.9%. The active return is 0.51% a year with a tracking error
of 2.65% and a $t$ of 0.45 over 65 months; the portfolio trailed the benchmark in 36 of them. Restrict the universe to
today's survivors and the same rule shows 12.7% against 10.7%: survivorship bias, which is why the panel keeps the
companies that died.

## Tests for an engine

An engine is code, and C8.6's most dangerous errors produce plausible numbers. A unit test (A3.8) on a case small
enough to work out by hand pins each rule down: a target decided on a row's date earns nothing on that row; after a day
on which one asset rose 10%, a 50/50 portfolio holds $0.55/1.05$ of it; the first purchase from cash is turnover 1.0.

## The caveat

A backtest is one path through one history. It says what a rule would have earned, not what it will earn; its Sharpe
ratio has a standard error of about one over the square root of the years (C4.6), here about 0.43; and every choice
made after seeing it (the fifth rather than the tenth, equal rather than value weights) is a test whose cost C8.11
will count.
