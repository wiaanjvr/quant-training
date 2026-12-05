# C4 definitions sheet

The one place where module C4 (Portfolio Theory) fixes its formulas, names and conventions. C4.1 to C4.6 wrote
the first version; C4.7 onwards, C5, C6 and C8 read it before they start and reuse it verbatim. Where a lesson
needs something else, it says so in its brief and says why. Checks reproduce these to `closed_form` tolerance,
so every choice below (sample or population, which day's rate, which time base) is deliberate.

Edit this file with targeted edits; never rewrite it wholesale (two authors keep it).

Notation: $r_{i,t}$ is asset $i$'s simple return on day $t$ (close of $t-1$ to close of $t$); $n$ is the number
of daily returns in a window; vectors are bold lower case, matrices bold upper case.

## 1. Returns (C4.1)

| Name | Definition | Code name |
|---|---|---|
| simple return | $r_t = P_t / P_{t-1} - 1$, a decimal | `returns` |
| total return | $(P_t + D_t) / P_{t-1} - 1$ with income $D_t$ paid in the period | |
| log return | $\ell_t = \ln(1 + r_t) = \ln(P_t / P_{t-1})$ | `log_return` |
| cumulative return | $R = \prod_t (1 + r_t) - 1 = \exp(\sum_t \ell_t) - 1$ | |
| annualised arithmetic mean | $\bar r \times 252$ (×12 monthly, ×52 weekly, ×1 annual) | |
| annualised compound (geometric) return | $(1 + R)^{252/n} - 1$; for $N$ annual returns $\big(\prod_y (1 + R_y)\big)^{1/N} - 1$ | |
| volatility drag | annualised arithmetic minus annualised compound; $\approx \sigma^2 / 2$ for small returns (B4.1) | |
| annualised volatility | $\operatorname{std}(r, \text{ddof}=1) \times \sqrt{252}$ | |

- Log returns add **over time**, never across assets. A portfolio's return is a weighted sum of simple returns
  (section 3), never of log returns. Log returns appear only where a lesson needs them.
- `v1/market/prices.csv` closes have no dividends in them: their returns are **price returns**. Fund NAV returns
  (`v1/finance/fund_prices.csv`) are **total returns net of the fund's ongoing charge**: never subtract the
  charge again.
- A record shorter than a year is never annualised (B4.1).

## 2. Time-weighted and money-weighted returns (C4.1)

- **Valuation and flows.** $V_t$ is the account's value at the close of day $t$ (cash plus positions at that
  day's close), including the external flow $F_t$ of that day ($F_t > 0$ money in, $< 0$ money out).
- **Flow convention: end of day.** A flow arrives at the close and earns nothing that day (cash deposited is
  invested at the close, as in `transactions.csv`):
  $$r_t = \frac{V_t - F_t}{V_{t-1}} - 1, \qquad \text{TWR} = \prod_{t=1}^{n} (1 + r_t) - 1$$
  The first valuation date's flow is the opening investment; it enters no $r_t$.
- **External flows are `DEPOSIT` and `WITHDRAWAL` only.** `DIVIDEND` is income that stays in the account (it is
  part of the total return), and `FEE` is a cost the account pays (it lowers the return). An account TWR from
  `transactions.csv` is therefore a total return **net of the firm's fee**, in the account's currency.
- **Money-weighted return (MWR).** As A3.11: the annual rate $m$ with $\sum_i CF_i / (1 + m)^{t_i} = 0$,
  $t_i = (d_i - d_0) / 365$ (ACT/365), $CF_i$ from the client's side (deposits negative, withdrawals positive),
  the opening investment at $t = 0$ and the closing value as a positive flow on the last date. Solved with
  `scipy.optimize.brentq`; report the root and say which bracket when flows change sign more than once.
- **Comparing a TWR with an MWR.** Put both on ACT/365: $(1 + \text{TWR})^{365/d} - 1$ with $d$ the calendar
  days from the first to the last valuation date. This differs from the fact-sheet convention on purpose: the
  firm's 252-day year is about 3.5% shorter than a calendar year in this data, which would show up as a fake
  "timing" gap. Fact sheets keep B4.1's $(1 + R)^{252/n} - 1$.
- **Gap decomposition (C4.1).** Advertised arithmetic average minus the client's MWR =
  (arithmetic minus geometric: **volatility drag**, an averaging effect) + (geometric minus MWR: **timing**,
  the effect of the client's own flows), with geometric and MWR on the same time base.

## 3. Portfolio weights and returns (C4.2)

- **Weights and return.** $w_{i,t-1}$ is holding $i$'s share of value at the close of day $t - 1$, in the base
  currency. $r_{p,t} = \sum_i w_{i,t-1}\, r_{i,t} = \mathbf{w}_{t-1}^\top \mathbf{r}_t$, with $r_{i,t}$ the
  holding's **base-currency simple return**. Weights decided at a close earn the next day's returns.
- **Drift.** Between rebalances, $w_{i,t} = w_{i,t-1}(1 + r_{i,t}) / (1 + r_{p,t})$. A portfolio whose weights
  are the targets every day is **rebalanced daily**; say so whenever that is the assumption.
- **Rebalancing.** On a rebalance date the weights are reset to the targets at that day's close, after that day's
  return has been earned at the drifted weights. Rebalancing costs are ignored unless a lesson charges them
  (then: basis points on one-way turnover, charged when the new weights take effect, as `qcheck.backtest`).
- **Contribution of a holding over a period** (sums exactly to the period's compound return):
  $$c_i = \sum_{t=1}^{n} w_{i,t-1}\, r_{i,t} \prod_{s=1}^{t-1} (1 + r_{p,s}) = \frac{\text{base-currency gain of holding } i}{V_0}, \qquad \sum_i c_i = \prod_{t}(1 + r_{p,t}) - 1$$
  Two shortcuts that do **not** add up: summing daily contributions $w_{i,t-1} r_{i,t}$ (that totals
  $\sum_t r_{p,t}$), and start weight times the holding's period return (exact only for buy-and-hold with no
  rebalancing). Single period: $c_i = w_i r_i$.
- **Base currency.** From `v1/market/fx_rates.csv` (USD per unit; USD itself is 1), the price of one unit of
  local currency $L$ in base currency $B$ on day $t$ is $S_t = \text{usd\_per\_unit}_{L,t} / \text{usd\_per\_unit}_{B,t}$,
  and $1 + r^{B}_{t} = (1 + r^{L}_{t})\, S_t / S_{t-1}$ (C1.6), with prices and rates of the same date. For a
  GBP investor in a USD asset, $S_t = 1 / \text{usd\_per\_unit}_{\text{GBP},t}$.
- **Net or gross.** Model-portfolio returns are built from NAV returns: net of fund charges, gross of the firm's
  advisory fee and of rebalancing costs.

### The firm's model portfolios (C4.2, C4.5; also C4.P1, C4.P2, C4.B1)

Five portfolios of four USD funds, rebalanced to target at the close of the last business day of each month,
starting at 100 on 2023-11-01 (income on 2026-02-02). Four are B4.1's; the flagship is B1.4's "flagship
balanced portfolio". Use these names and weights; do not introduce another "balanced" portfolio.

| Model | MWEI | HAEF | SGBE | KGLD |
|---|---|---|---|---|
| `cautious` | 0.30 | | 0.60 | 0.10 |
| `income` | 0.40 | | 0.55 | 0.05 |
| `balanced` | 0.55 | | 0.35 | 0.10 |
| `growth` | 0.85 | | 0.10 | 0.05 |
| `flagship` | 0.40 | 0.15 | 0.35 | 0.10 |

Benchmark for the funds and models: `v1/market/index.csv` (USD, price index of the 60 shares). B3.7's 60/40
example is not a model portfolio.

## 4. Covariance, correlation and portfolio risk (C4.3)

- $\hat{\boldsymbol\Sigma}$ = **sample covariance (`ddof=1`) of daily simple returns, annualised ×252**, in the
  base currency, on a common window (only dates on which every asset has a return). pandas `.cov()` and
  `np.cov(X, rowvar=False)` both use `ddof=1`. Correlation is unchanged by annualisation.
- Weekly or monthly estimates annualise ×52 or ×12; state the frequency and the window (first and last date).
  Weekly returns are Friday close to Friday close; monthly are last business day to last business day.
- **Portfolio volatility** $\sigma_p = \sqrt{\mathbf{w}^\top\hat{\boldsymbol\Sigma}\mathbf{w}}$, annual. Weights
  and covariance are aligned **by label**, never by position.
- **Risk contribution** (B1.4): holding $i$'s share of variance $w_i(\hat{\boldsymbol\Sigma}\mathbf{w})_i / \sigma_p^2$;
  shares sum to one.
- **Correlation uncertainty** (B4.6): Fisher's $z = \operatorname{arctanh}\hat\rho$, standard error
  $1/\sqrt{n - 3}$, interval transformed back with $\tanh$.
- **Regimes**: `v1/market/regimes.csv` labels each date; a regime estimate uses the returns dated in that regime.
  C4.3's "stress" is the `bear` and `high_volatility` days taken together, as one set.
- **Standard error of a volatility** (normal returns, from $\operatorname{Var}(\hat\sigma^2) = 2\sigma^4/(n-1)$):
  $\operatorname{SE}(\hat\sigma) \approx \hat\sigma / \sqrt{2(n - 1)}$, with $n$ the number of returns used.
- **Average pairwise correlation**: the mean of the off-diagonal entries of the correlation matrix.
- **Risk with today's weights**: a risk figure applies the current weights to past returns (constant weights).

## 5. Diversification (C4.4)

- C4.4 works in **rand** for a rand investor (`zar_monthly_closes.csv`, built from `v1/screening` by
  `lesson_files/c4a/gen_c44.py`), monthly, ×12. Its market is the firm's **rand index**: the equal-weighted average
  monthly price return of every rand-listed company with a close at both month ends (`zar_market.csv`). This differs
  from section 10's USD, value-weighted `MKT`; do not mix them.

- **Equal-weight decomposition.** For $n$ assets held equally,
  $\sigma_p^2 = \bar{\sigma}^2 / n + (1 - 1/n)\,\bar{c}$, with $\bar{\sigma}^2$ the average variance and $\bar{c}$
  the average covariance over the $n(n-1)$ ordered pairs $i \ne j$. The limit as $n$ grows is $\bar{c}$.
- **Systematic and idiosyncratic.** Single-index regression of asset returns on a market return, OLS with an
  intercept: $r_{i,t} = a_i + \beta_i r_{m,t} + e_{i,t}$. With sample variances (`ddof=1`) throughout,
  $\operatorname{Var}(r_i) = \beta_i^2 \operatorname{Var}(r_m) + \operatorname{Var}(e_i)$ exactly; the systematic share is
  $R^2 = \beta_i^2 \operatorname{Var}(r_m) / \operatorname{Var}(r_i)$. For a portfolio, regress the portfolio's
  own return series.
- **Effective number of holdings** $N_{\text{eff}} = 1 / \sum_i w_i^2$ (inverse Herfindahl).
- **Effective number of bets.** Eigen-decompose the **covariance** matrix (not the correlation matrix),
  $\hat{\boldsymbol\Sigma} = \mathbf{V}\boldsymbol\Lambda\mathbf{V}^\top$. Holding $\mathbf{w}$'s variance splits exactly
  across the uncorrelated components: $p_k = \lambda_k (\mathbf{v}_k^\top\mathbf{w})^2 / \mathbf{w}^\top\hat{\boldsymbol\Sigma}\mathbf{w}$,
  $\sum_k p_k = 1$, and $N_{\text{bets}} = 1 / \sum_k p_k^2$. (Not the entropy version.) Signs of eigenvectors do
  not matter here.

## 6. Mean-variance (C4.5)

- Inputs over one window: $\boldsymbol\mu$ = mean daily simple return ×252; $\hat{\boldsymbol\Sigma}$ as section 4;
  annual $r_f$ = the **mean of the daily 3M yields** in the base currency over the same dates (section 7).
- Fully invested ($\mathbf{1}^\top\mathbf{w} = 1$); short positions allowed unless the brief constrains them.
  Solve linear systems (`np.linalg.solve`); do not form $\hat{\boldsymbol\Sigma}^{-1}$ (B1.3).
- With $A = \mathbf{1}^\top\boldsymbol\Sigma^{-1}\mathbf{1}$, $B = \mathbf{1}^\top\boldsymbol\Sigma^{-1}\boldsymbol\mu$,
  $C = \boldsymbol\mu^\top\boldsymbol\Sigma^{-1}\boldsymbol\mu$, $D = AC - B^2$:
  - **Global minimum variance**: $\mathbf{w}_{\text{GMV}} = \boldsymbol\Sigma^{-1}\mathbf{1} / A$, return $B/A$, variance $1/A$.
  - **Frontier** for target return $m$: $\sigma^2(m) = (Am^2 - 2Bm + C)/D$, weights
    $\boldsymbol\Sigma^{-1}(\lambda\mathbf{1} + \gamma\boldsymbol\mu)$ with $\lambda = (C - Bm)/D$, $\gamma = (Am - B)/D$.
    The **efficient** frontier is the upper branch, $m \ge B/A$.
  - **Tangency**: $\mathbf{w}_T = \boldsymbol\Sigma^{-1}(\boldsymbol\mu - r_f\mathbf{1}) / \mathbf{1}^\top\boldsymbol\Sigma^{-1}(\boldsymbol\mu - r_f\mathbf{1})$.
    It is the maximum-Sharpe portfolio only when $B/A > r_f$ (equivalently the denominator is positive). Otherwise
    there is **no tangency portfolio**: the function says so (raises `ValueError` with a reason) instead of
    returning weights from the lower branch.
  - **Capital market line**: $\mathbb{E}[r] = r_f + S_T\sigma$, $S_T = \sqrt{(\boldsymbol\mu - r_f\mathbf{1})^\top\boldsymbol\Sigma^{-1}(\boldsymbol\mu - r_f\mathbf{1})}$
    (the tangency portfolio's Sharpe ratio, annual).
- **Constraints** (no shorting $w_i \ge 0$, a cap $w_i \le c$): cvxpy or `scipy.optimize`. Checks verify
  them against KKT conditions, never against cvxpy: for minimum variance, every holding strictly inside its bounds
  has the same marginal variance $(\boldsymbol\Sigma\mathbf{w})_i$, holdings at zero have a marginal variance at
  least that, holdings at the cap at most that; for a target return, interior holdings satisfy
  $(\boldsymbol\Sigma\mathbf{w})_i = \lambda + \gamma\mu_i$. C4.5's checks also enumerate active sets (each asset at
  zero, at the cap or free; the free ones solved in closed form) as an independent formulation, and require a
  player's weights to be feasible to 1e-6 and no worse in variance than that optimum (relative 1e-4). A target no
  allowed portfolio can reach gives a row of NaN.
- The fund universe for C4.5 is MWEI, HAEF, SGBE and KGLD (USD), 2023-11-02 to 2026-10-30.
- **Standard error of an annual mean** $\hat\sigma_{\text{annual}} / \sqrt{\text{years}}$ (B4.3); "nudging" an input
  means moving it by that many standard errors. C4.5's bootstrap is circular, 21-day blocks, $r_f$ held fixed.

## 7. Risk-adjusted performance (C4.6)

- **Risk-free rate.** The daily risk-free return paired with the return dated $t$ is
  $r_{f,t} = y_t / 252$, where $y_t$ is the **3M government yield dated $t$** in the portfolio's currency from
  `v1/finance/yield_curves.csv` (`tenor == "3M"`). Same date as the return, not the previous day's. Every lesson
  that uses an excess return says so. (The yield is a simple ACT/360 or ACT/365 money-market rate; dividing by
  252 is the firm's convention, not a day count.)
- **Excess return** $e_t = r_t - r_{f,t}$.
- **Sharpe ratio** $S = \dfrac{\bar e}{s_e}\sqrt{252}$, $s_e$ = sample standard deviation (`ddof=1`) of $e_t$.
- **Sortino ratio** $\dfrac{\bar e}{\text{DD}}\sqrt{252}$, with downside deviation
  $\text{DD} = \sqrt{\frac{1}{n}\sum_{t=1}^{n}\min(e_t, 0)^2}$ over **all** $n$ days, target = the risk-free rate.
  There is no `ddof` here on purpose: DD is a root mean square about a fixed target, not a standard deviation
  about an estimated mean. Annualised DD is $\text{DD}\sqrt{252}$.
- **Beta** $\beta$ = OLS slope, with an intercept, of the portfolio's daily excess returns on the market's daily
  excess returns (B4.7); market = `v1/market/index.csv`, **for USD portfolios only** (the index is in USD; the
  securities manifest explains why local-currency returns on it answer a different question). **Alpha** is the
  intercept $a$ (daily), ×252 annual. C4.7 owns CAPM, beta and alpha inference and may add to this line.
- **Treynor ratio** $\bar e \times 252 / \beta$ (annual excess return per unit of beta).
- **Active return** $a_t = r_{p,t} - r_{b,t}$ (daily, arithmetic). **Tracking error**
  $\text{TE} = \operatorname{std}(a, \text{ddof}=1)\sqrt{252}$ (C1.7). **Information ratio**
  $\text{IR} = \bar a / \operatorname{std}(a, \text{ddof}=1) \times \sqrt{252}$. Its numerator is the annualised
  arithmetic mean active return, **not** C1.7's tracking difference $R_p - R_b$ (compound over the period).
- **Standard error of a Sharpe ratio** (iid normal returns; Lo 2002): with $S_d = \bar e / s_e$ the daily
  Sharpe and $n$ daily returns, $\operatorname{SE}(S_d) = \sqrt{(1 + S_d^2/2)/n}$ and
  $\operatorname{SE}(S) = \sqrt{252}\operatorname{SE}(S_d) = \sqrt{(252 + S^2/2)/n} \approx 1/\sqrt{\text{years}}$.
  95% interval $S \pm 1.96\operatorname{SE}$. Fat tails and volatility clustering widen it; a bootstrap (B4.9,
  block length 21 days for daily data) is the cross-check.
- **Difference of two Sharpe ratios** (Memmel 2003, the Jobson-Korkie test corrected): with daily Sharpe ratios
  $S_a, S_b$ and $\rho$ the correlation of the two excess-return series on the same dates,
  $\operatorname{Var}(\hat S_a - \hat S_b) \approx \big(2 - 2\rho + \tfrac12(S_a^2 + S_b^2 - 2S_aS_b\rho^2)\big)/n$;
  two-sided normal p-value. Annual standard error $\times\sqrt{252}$. A paired block bootstrap (one set of block
  positions for both series) is the alternative. Treating correlated managers as independent overstates the
  uncertainty and destroys the test's power.
- **Compound annual return** of a NAV series: $(1 + R)^{252/n} - 1$ (section 1); **tracking difference** is the
  compound return less the benchmark's over the same period (C1.7).
- **Maximum drawdown** as A1.4: the most negative $V_t / \max_{s \le t} V_s - 1$, a negative decimal.

## 7a. CAPM, beta and alpha (C4.7)

Section 7's beta line stands. C4.7 adds the inference and the CAPM itself.

- **Regression.** $e_{p,t} = a + \beta\, e_{m,t} + \varepsilon_t$, OLS with an intercept, on the dates where both
  excess returns exist; $e$ are **excess** returns (section 7's risk-free rate, same date). Never regress raw returns
  when the question is alpha: with $\beta \ne 1$ the raw intercept differs from $a$ by $(1 - \beta)\bar r_f$.
- **Alpha** (Jensen's alpha) is the intercept $a$: ×252 for daily data, ×12 for monthly; its standard error scales
  the same way. A **t-statistic** is $a / \operatorname{SE}(a)$, its p-value two-sided on $n - k$ degrees of freedom
  ($k$ coefficients, intercept included).
- **Standard errors.** Daily regressions report the classical $\hat\sigma^2(\mathbf{X}^\top\mathbf{X})^{-1}$ with
  $\hat\sigma^2 = \text{RSS}/(n - k)$ **and** White's HC0 sandwich (B4.8); inference about alpha uses White's.
  Monthly factor regressions use **Newey-West with 3 lags**, Bartlett weights $1 - l/4$, no small-sample factor
  (as B4.B1). Section 11 repeats this.
- **Outperformance identity.** Because OLS residuals average zero, the annualised arithmetic mean of the active
  return splits exactly: $252\,\overline{(r_p - r_m)} = 252\,a + (\beta - 1)\, 252\,\bar e_m$. The second term is
  the outperformance that market exposure alone explains.
- **CAPM expected (required) return**, forward-looking: $\mathbb{E}[r_i] = r_f + \beta_i\,\text{ERP}$, with $r_f$
  the latest 3M yield (annual, not divided by 252) and the equity risk premium ERP an **assumption** stated in the
  brief (0.05 unless the brief says otherwise). The **security market line** is this line in ($\beta$,
  $\mathbb{E}[r]$). The **empirical SML** is the cross-sectional OLS of each share's annualised mean daily excess
  return on its beta.
- **Vendor beta.** `securities.csv` `beta` is each share's loading on the simulated market factor of its
  local-currency log returns. No regression on observable data recovers it; it answers a different question
  from any beta on `index.csv`. The **constant-currency index** return is
  $r^{cc}_t = \sum_i w_{i,t-1}\, r^{L}_{i,t}$, with $w_{i,t-1}$ the share's weight in `index.csv` at the
  previous close (FY2025 `shares_m` × close × `usd_per_unit`, as the market manifest builds the index) and
  $r^{L}$ its local-currency return. The same weights on USD returns reproduce `index.csv`'s return to rounding.

## 8. Engine notes

- `qcheck.backtest(weights, returns, cost_bps=0, lag=1, risk_free=None)` follows section 3. `weights` are
  targets indexed by **decision date**, given every day (rebalanced daily) or only on rebalance dates. A target
  decided on date d is traded at that close and earns the first return dated after d, whatever the spacing of
  the decision dates (`lag=2` waits one more row). Between rebalances the holdings **drift**. Whatever the weights
  leave over is cash, earning `risk_free` (per-period rates on the returns' dates, for example the same-date 3M
  yield / 252, as section 7) or nothing. Turnover is $\sum_i |w^{\text{target}}_i - w^{\text{drifted}}_i|$, so
  daily rebalancing pays to trade back the drift; costs are charged against the return of the row on which the
  new weights take effect. It returns `gross` (before trading costs), `net`, `turnover`, `held` (the weights
  earning each row's return) and, on the net series, `annual_return`, `volatility`, `sharpe` (on excess returns
  when `risk_free` is given, otherwise on raw returns), `max_drawdown` and `average_turnover`. (Changed after
  C4.1 to C4.6 were written; none of their checks used it.)

## 9. Data used by C4.1 to C4.6 (to avoid repeats)

| Lesson | Data |
|---|---|
| C4.1 | purpose-built five-year Ferrand Growth Fund and the Rothwell family's purchases; account ACC0009 (Vale Charitable Foundation, GBP) |
| C4.2 | `balanced` model for a euro client (the Marchetti Family Office), last year; `flagship` for a rand client (Nkosi Family Trust), three years |
| C4.3 | the Okafor Family Trust's 25 shares in USD (`okafor_weights.csv`); `regimes.csv`; `v1/environments/bear_*` in a hidden check |
| C4.4 | the Venter family's 45 rand shares from `v1/screening` (`venter_holdings.csv`, `zar_monthly_closes.csv`, `zar_market.csv`) |
| C4.5 | MWEI, HAEF, SGBE, KGLD and the five model portfolios |
| C4.6 | two purpose-built external managers, Wexcombe Global Equity and Linden Defensive Equity (`managers.csv`), against `index.csv`; USD 3M yields |

Generators and every prose figure's script: `content/datasets/generators/lesson_files/c4a/`.

## 10. Monthly work on the screening database (C4.8, C4.9, C4.P2)

`v1/screening/screening.db` is a different simulation from `v1/market`: its factors explain nothing about the
60 shares, the funds or the model portfolios, and the reverse. Never regress one world on the other.

- **Currency.** Every price is converted to **USD** with the same day's `fx_rates` (USD per unit of the listing
  currency; USD is 1). Book equity and earnings are in the **reporting** currency, which differs from the listing
  currency for 66 companies: convert book equity with the reporting currency's rate on the month end.
- **Month ends** are the last date with prices in each calendar month (the last business day). The extra dates
  in `prices` are listing days and last trading days.
- **Monthly return** for the month ending $t_k$: $P^{USD}_{t_k} / P^{USD}_{t_{k-1}} - 1$. For a company with a
  close on $t_{k-1}$ that stops trading before $t_k$, the **delisting return** uses its last close in the month
  (zero if its last close is $t_{k-1}$ itself); the proceeds then sit in cash at zero return. A company that lists
  during a month has no return for that month. Returns are **price returns, gross**: the database has no dividends.
  In pandas, `pct_change(fill_method=None)` on a dates × companies table: the default in older pandas
  forward-fills a delisted company's last price and invents zero returns after it (C4.4's review found 16).
- **Point in time.** At a month end $t$ the firm knows the filings with `published_on <= t`. For each company and
  quarter, the version in force is the one published last (on or before $t$). The **latest known quarter** is
  the one with the latest `period_end` among the known quarters: an old quarter's restatement published later does
  not replace it, and a quarter published out of order is not the latest. A NULL figure in that quarter is missing;
  there is no fallback to an older quarter.
- **Characteristics at month end $t$** (all in USD where money):
  | Name | Definition |
  |---|---|
  | market cap `mcap` | close on $t$ × `shares_m` of the latest known quarter (USD millions) |
  | book-to-market `bm` | `total_equity_m` of the latest known quarter × the reporting currency's rate on $t$, over `mcap`; undefined unless equity > 0 |
  | profitability `roe` (quality) | trailing-twelve-month net income (the latest known quarter and the three before it, each in its version in force, consecutive and all non-NULL) over the latest known quarter's `total_equity_m`; undefined unless equity > 0 |
  | momentum `mom` | $P^{USD}_{t_{k-1}} / P^{USD}_{t_{k-12}} - 1$: eleven months, skipping the latest month |
  | volatility `vol` | sample standard deviation (`ddof=1`) of the 12 monthly returns ending at $t$, all 12 present |
- **Monthly risk-free rate.** $r_{f}$ for the month ending $t_k$ is the USD 3M yield at $t_{k-1}$ divided by 12.
  `yield_curves.csv` begins on 2023-11-01, so the firm's monthly bill file `usd_bills_monthly.csv` (one USD 3M
  yield per screening month end, 2021-01-29 to 2026-10-30) carries the earlier months; from 2023-11-30 it equals
  `yield_curves.csv` exactly. Long-short factors need no risk-free rate.

### The factor library

Formed at every month end $t$, held for the month ending $t_{k+1}$, rebalanced monthly; a factor's return is
dated by the month in which it is earned. **Value-weighted** within each portfolio by `mcap` at $t$; the delisting
return applies.

- **Size breakpoint**: the median `mcap` of all companies with an `mcap` at $t$ (small $\le$ median, big $>$).
- **Characteristic breakpoints**: the 30th and 70th percentiles (pandas `quantile`, linear interpolation) of the
  characteristic over the companies that have both an `mcap` and that characteristic at $t$. Low $\le$ 30th,
  high $\ge$ 70th, middle in between. Six portfolios SL, SM, SH, BL, BM, BH.
- **Factors**:
  | Factor | Definition |
  |---|---|
  | `MKT` | value-weighted return of every company with an `mcap` at $t$; `MKT_RF` = `MKT` minus the monthly risk-free rate |
  | `SMB` | $\tfrac13(SL + SM + SH) - \tfrac13(BL + BM + BH)$ from the book-to-market sort |
  | `HML` | $\tfrac12(SH + BH) - \tfrac12(SL + BL)$ on `bm` |
  | `MOM` | $\tfrac12(SH + BH) - \tfrac12(SL + BL)$ on `mom` (winners minus losers) |
  | `QUAL` | $\tfrac12(SH + BH) - \tfrac12(SL + BL)$ on `roe` (robust minus weak profitability, the RMW of the five-factor model) |
  | `LOWVOL` | $\tfrac12(SL + BL) - \tfrac12(SH + BH)$ on `vol` (low minus high volatility) |
- **First months.** `SMB`, `HML` and `MKT` from 2021-05-31 (the first filings are published in April 2021),
  `MOM` and `LOWVOL` from 2022-02-28, `QUAL` from 2022-03-31.
- **Financials are included** (book-to-market and ROE mean something for a bank); say so where it matters.
- **Five-factor model.** The filings have no total assets, so the investment factor (CMA) is **not built**; a lesson
  that discusses the five-factor model says that the data supports four of its five factors (`MKT_RF`, `SMB`,
  `HML`, `QUAL` as RMW).
- **What this data does.** In this simulated universe prices revert towards fundamentals at every horizon from one
  month to two years, so 12-1 momentum has lost money almost every month (about -17% a year, t about -7). Say so
  plainly; never present it, or any premium here, as evidence about real markets or about the future.
- **The frozen file.** `factors_monthly.csv` (columns `date`, `MKT_RF`, `SMB`, `HML`, `MOM`, `QUAL`, `LOWVOL`,
  `RF`) is this library's output, built by `content/datasets/generators/lesson_files/c4b/`. Lessons that analyse
  portfolios rather than build factors ship it.

## 11. Factor regressions (C4.8 onwards)

- $r_{p,t} - r_{f,t} = a + \sum_j b_j f_{j,t} + \varepsilon_t$, with the market factor as an excess return and the
  long-short factors as they are. OLS with an intercept, all factors fitted together, on the months where the
  portfolio and every factor have a value.
- Alpha $= 12a$ (monthly). Standard errors Newey-West, 3 lags, Bartlett $1 - l/4$, no small-sample factor; p-values
  two-sided on a t distribution with $n - k$ degrees of freedom. Daily regressions: White's HC0 (section 7a).
- **Contribution of an exposure** to a mean return: $b_j \bar f_j \times 12$, with $\bar f_j$ the factor's mean over
  the same months; the contributions and the alpha add up exactly to the mean excess return ×12.
- **Rolling exposures**: the same regression on each run of 36 consecutive months among the months where the
  portfolio and every factor have a value (a month missing from any series is skipped, not a break in the window;
  classical fit; dated by the last month of the window), so that the exposure on a date uses only returns up to that
  date. C4.9's Master enforces this positional window in a hidden check (C4.P2 states it but tests no gap); a brief
  that uses it says so.
- **Many portfolios**: Holm's procedure across the alphas' p-values at 5% (B4.5).

### The direct-equity strategies and external funds (screening world)

Built by `content/datasets/generators/lesson_files/c4b/` from the screening database, monthly, USD, holdings set at
each month end point in time and earning the following month (delisting returns included):

| Name | What it holds | Returns | File |
|---|---|---|---|
| Wrenfield Smaller Companies Fund | from 2021-04-30: every company with market cap at or below the median, book-to-market at or above the 60th percentile and positive net income in its latest known quarter, equal-weighted | NAV, net of a 1.0% charge (one twelfth a month), plus seeded dealing noise | `wrenfield_returns.csv`, `wrenfield_holdings.csv` |
| Vale Quality Equity | from 2022-03-31, among the 500 largest by market cap: the 50 with the highest ROE, equal-weighted | gross, no costs | `strategies_returns.csv` |
| Vale Core Equity | the 100 largest, weighted by market cap | gross | `strategies_returns.csv` |
| Vale Defensive Equity | among the 500 largest, the 50 with the lowest 12-month volatility, equal-weighted | gross | `strategies_returns.csv` |

## 12. The daily layer (C4.P1, C4.P2, C4.B1)

- **`model_portfolios_daily.csv`**: the five model portfolios' daily USD returns (section 3: drift, month-end
  rebalance, invested at the launch-date close, first return the next business day; `income` from 2026-02-03). Built
  from NAVs, so net of fund charges and gross of the firm's fee. It matches the C4.2/C4.5 simulation exactly.
- **`asset_factors_daily.csv`**: daily **excess** returns of three asset-class factors, and `RF` (section 7):
  - `EQUITY`: `index.csv`'s return minus `RF`;
  - `BOND`: a constant-maturity 10-year US government par bond, $y_{t-1}/252 - D_{t-1}(y_t - y_{t-1})$ with
    $D = (1 - (1 + y/2)^{-20})/y$ (modified duration, semi-annual coupons), minus `RF`;
  - `GOLD`: the gold price's return (`commodities.csv`) minus `RF`.
  Every factor is an excess return, so an intercept is an alpha, not a bond's carry. Regressions on them are daily, with
  White's standard errors. Never regress the model portfolios on the screening factors, or the reverse.
- **The flagship's record** (C4.B1): compound 0.148 against the index's 0.140 over 2023-11-02 to 2026-10-30, but an
  arithmetic active return of -0.0078 a year; beta 0.50; asset-class alpha about 0.0001 (White s.e. 0.0037), R-squared
  0.994. The compound lead comes from lower volatility drag, not alpha.

## 13. Data used by C4.7 to C4.B1 (to avoid repeats)

| Item | Data |
|---|---|
| C4.7 | HAEF and MWEF against `index.csv` (Implement); the sixty shares' vendor, USD and constant-currency betas (Apply); purpose-built Corvid Dynamic Equity Fund, daily NAV from 2024-05-22, beta about 1.63 (Master) |
| C4.8 | `screening.db` (point-in-time market caps, book-to-market, delisting returns; SMB, HML); `panel.parquet` (Explore); Wrenfield (Master) |
| C4.9 | `screening.db` (momentum, volatility, profitability; MOM, QUAL, LOWVOL); the three Vale strategies (Master) |
| C4.P1 | the five model portfolios built from NAVs in USD, ZAR (the Kruger family, C013), GBP and EUR |
| C4.P2 | the factor library rebuilt from `screening.db`; Wrenfield and the Vale strategies on the six factors; the five model portfolios on the asset-class factors |
| C4.B1 | the flagship against `index.csv`; `regimes.csv`; `v1/environments/rate_shock_market.csv` in a hidden check |
