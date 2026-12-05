# C6 definitions sheet

The one place where module C6 (Risk Management) fixes its formulas, names and conventions. C6.1 to C6.5 wrote the
first version; C6.6 onwards, C6.P1, C6.B1 and CAP05 read it before they start and reuse it verbatim. Where a lesson
needs something else, it says so in its brief and says why. It sits on top of `c4_definitions.md` (returns, base
currency, covariance, risk-free rate, drawdown) and never contradicts it. Checks reproduce these definitions to
`closed_form` tolerance unless a section says otherwise, so every choice below is deliberate.

Edit this file with targeted edits; never rewrite it wholesale (several authors keep it).

Notation: $r_t$ is a simple daily return (close of $t-1$ to close of $t$, a decimal), in the portfolio's **base
currency** (C4 section 3); $n$ is the number of returns in a window; $c$ is a confidence level and $\alpha = 1 - c$
its tail probability; $h$ is a horizon in business days; $V_0$ is the portfolio's value in the base currency at the
close of the as-of date. Generators and every prose figure's script: `content/datasets/generators/lesson_files/c6a/`.

## 1. Signs, units and labels

- **Losses are positive.** Value at Risk and Expected Shortfall are reported as **positive numbers for losses**, as a
  fraction of value (a decimal: 0.0268 is a 2.68% loss) and in money: $\text{VaR}^{\text{money}} = V_0 \times
  \text{VaR}$, in the named base currency, rounded to the cent only for display.
- **A negative VaR is reported as computed, never floored at zero.** It means the $\alpha$-quantile is a gain (a
  bond that pays its coupon unless it defaults, a portfolio in a strong rising market). Flooring it would hide
  exactly the failure of subadditivity that C6.5 teaches.
- **Drawdowns keep C4's sign.** A drawdown and the maximum drawdown are **negative decimals** (C4 section 7, A1.4):
  $-0.224$ is a 22.4% fall. Do not flip them to match VaR.
- **Every risk figure carries its label**: the measure, the confidence, the horizon, the method, the window (first
  and last return date, or the number of returns), the base currency, and what it leaves out. For example: "1-day 99%
  historical VaR, 782 daily returns 2023-11-02 to 2026-10-30, USD: 2.68% (USD 1.96m), the Chen-Whitfield Family; today's weights; no
  liquidity or model risk." A report section that states a VaR without these is incomplete.
- **VaR is not a worst case.** It is a loss exceeded with probability $\alpha$ over the horizon, under the method's
  assumptions. Every report says so in its Limitations.

## 2. Confidence levels and horizons

- The firm reports at $c = 0.95$ and $c = 0.99$ ($\alpha = 0.05$, $0.01$). $z_c = \Phi^{-1}(c)$ is positive
  (`scipy.stats.norm.ppf(c)`: 1.6449 at 95%, 2.3263 at 99%); $z_\alpha = \Phi^{-1}(\alpha) = -z_c$.
- Horizons are in **business days**: a day ($h = 1$), a **month is 21 business days**, a year is 252 (C4). Client
  reports use 1-month 95%; Ingrid's internal limits use 1-day 99%.
- **Monthly return series** (as opposed to a 21-day horizon) follow C4 section 4: last business day of a calendar month
  to the last business day of the next. A lesson that backtests a monthly VaR on calendar months says so.
- **Square-root-of-time scaling.** $\text{VaR}_h = \sqrt{h}\,\text{VaR}_1$. It is exact for zero-mean, independent,
  identically distributed normal returns with constant positions when the $h$-day return is the sum of the daily ones
  (log returns, or simple returns with compounding ignored, as section 8 does), and only an approximation otherwise. Do **not**
  scale (or say clearly that the figure is an approximation) when:
  - returns are autocorrelated (smoothed or stale prices, C4.3): positive autocorrelation makes $\sqrt{h}$ understate;
  - the mean matters: over long horizons the mean grows with $h$ and the spread with $\sqrt{h}$ (parametric with the
    mean, section 4);
  - volatility clusters and today's volatility differs from the window's average (use a conditional estimate,
    section 5, and say so);
  - the portfolio holds non-linear positions (options, structured notes): simulate (section 8);
  - positions will change during the horizon, or the horizon is long enough for compounding to matter (a year).
- The direct alternative for historical VaR is the quantile of **overlapping compounded $h$-day returns** (section 3).
  Three years hold only about 37 non-overlapping months, so a 99% historical monthly VaR is, in effect, the worst
  month or two of the sample: say so wherever it is reported.

## 3. Historical VaR

- **The quantile rule.** $q_\alpha = $ `np.quantile(r, alpha)` with numpy's default **linear interpolation** (B4.1):
  sort the window's returns $r_{(0)} \le \dots \le r_{(n-1)}$, put $h_q = (n-1)\alpha$, and interpolate between
  $r_{(\lfloor h_q \rfloor)}$ and $r_{(\lfloor h_q \rfloor + 1)}$. pandas' `Series.quantile(alpha)` gives the same
  value. $\text{VaR}_c = -q_\alpha$. Compute $\alpha$ as `1 - confidence`.
- **Window.** The $n$ returns ending on the as-of date, inclusive. A client report's default window is every daily
  return since 2023-11-02 (782 returns to 2026-10-30); a backtest's default is a rolling window of **250** returns
  (section 9). Briefs state the window.
- **Portfolios.** Today's weights applied to past base-currency returns (C4 section 4, "risk with today's weights"):
  $r_{p,t} = \sum_i w_i r_{i,t}$, the weights $w_i$ being each holding's share of $V_0$ in the base currency, held
  **constant** (no drift) over the window, on the dates where every holding has a return. Holdings without a
  return history are excluded and the exclusion is reported. Cash, which `holdings.csv` does not carry, is outside
  the figure: say so.
- **$h$-day historical VaR, direct**: $R^{(h)}_t = \prod_{s=t-h+1}^{t} (1 + r_s) - 1$ for every $t$ with a full
  window (so $n - h + 1$ overlapping returns), then the same quantile rule. **Scaled**: $\sqrt{h}$ times the 1-day
  historical VaR. A brief that asks for an $h$-day historical VaR names which; when it does not, it means direct.
- **Floating-point boundary (for check authors).** When $(n-1)\alpha$ is a whole number the quantile sits exactly on
  an observation, and whether that observation counts in Expected Shortfall can depend on how $\alpha$ was rounded.
  Checks avoid window lengths for which $(n-1)\alpha$ is within $10^{-6}$ of a whole number at the confidences they use
  (250, 500 and 782 are safe at 95% and 99%; 101, 201 and 761 are not).

## 4. Parametric (variance-covariance) VaR

- **Normal model.** Daily returns are normal with mean $\hat\mu$ and standard deviation $\hat\sigma$ estimated from the
  window: $\hat\mu$ the mean daily return, $\hat\sigma$ the **sample** standard deviation (`ddof=1`). Over $h$ days the
  return is normal with mean $h\hat\mu$ and standard deviation $\sqrt{h}\,\hat\sigma$.
- **Without the mean (the firm's default)**: $\text{VaR}_c = z_c\,\hat\sigma\sqrt{h}$. An estimated mean is too noisy
  to rely on (B4.3), and for a portfolio expected to rise, a zero mean is the cautious choice.
- **With the mean**: $\text{VaR}_c = -(h\hat\mu + z_\alpha\hat\sigma\sqrt{h}) = z_c\hat\sigma\sqrt{h} - h\hat\mu$.
  A brief that wants it says "with the mean".
- **Portfolios.** $\hat\sigma_p = \sqrt{\mathbf{w}^\top\hat{\boldsymbol\Sigma}_d\mathbf{w}}$ with
  $\hat{\boldsymbol\Sigma}_d$ the **daily** sample covariance (`ddof=1`) of the holdings' base-currency returns, weights
  aligned by name (C4 section 4). C4's $\hat{\boldsymbol\Sigma}$ is annualised ×252: divide by 252 (or $\hat\sigma_p$ by
  $\sqrt{252}$) first. It equals the sample standard deviation of the constant-weight portfolio series of section 3
  exactly, so either route is correct.
- **Expected Shortfall under the normal model**: $\text{ES}_c = \hat\sigma\sqrt{h}\,\varphi(z_c)/\alpha - h\hat\mu$
  ($\hat\mu = 0$ by default), with $\varphi$ the standard normal density: $2.0627\,\hat\sigma$ at 95%, $2.6652\,\hat\sigma$
  at 99% for $h = 1$.
- A conditional parametric VaR uses the EWMA volatility of section 5 for $\hat\sigma$ (zero mean); the brief says so.

## 5. Volatility estimates (C6.1)

- **Rolling (window) volatility** dated $t$: the sample standard deviation (`ddof=1`) of the $w$ returns ending at
  $t$, inclusive, times $\sqrt{252}$; `NaN` until $w$ returns exist (pandas `rolling(w).std()`, its default
  `min_periods`). Standard windows: 21 (a month), 63 (a quarter), 252 (a year). **Full-history** volatility is the
  expanding version from the first return. Its standard error is $\hat\sigma/\sqrt{2(n-1)}$ (C4 section 4).
- **EWMA variance** with decay $\lambda = 0.94$ (daily):
  $$\hat\sigma^2_t = \lambda\,\hat\sigma^2_{t-1} + (1 - \lambda)\, r_t^2, \qquad \hat\sigma^2_{t_1} = r_{t_1}^2$$
  where $t_1$ is the first return date (the seed is the first squared return). In pandas:
  `returns.pow(2).ewm(alpha=1 - lam, adjust=False).mean()`. No mean is subtracted: over the spans that matter the
  daily mean is negligible against the daily volatility, and estimating it adds noise. Annualised EWMA volatility is
  $\sqrt{252\,\hat\sigma^2_t}$. The weight on a return $k$ days old is $(1-\lambda)\lambda^k$; the half-life is
  $\ln 0.5 / \ln\lambda = 11.2$ days at 0.94.
- **Not the firm's EWMA**: `ewm(...).std()` and `ewm(...).var()` subtract an exponentially weighted mean and apply a
  bias correction; `adjust=True` (pandas' default) weights the first days differently. Both converge to the
  definition above after a few months but differ in the early dates that checks compare.
- **Warm-up.** The seed's weight after $k$ returns is $\lambda^k$ (2.4% after 60 days). Reports and charts start after
  the first 60 returns; checks still compare every date.
- **Dating: what is known when.** An estimate dated $t$ uses returns up to and including $t$ and is known at the close
  of $t$. It is the **forecast for day $t + 1$**. A VaR applied to day $t+1$ is built from data up to $t$: in code,
  `var_forecast.shift(1)` lined up against `returns`. Every volatility or VaR series a player computes is checked with
  `s.expect_no_lookahead`.
- **Volatility clustering.** The lag-$k$ autocorrelation is pandas' `Series.autocorr(k)`: the Pearson correlation of
  $x_t$ with $x_{t-k}$ over the overlapping pairs (as B3.6 and B4.9). C6 applies it to returns $r_t$, squared returns
  $r_t^2$ (not demeaned before squaring) and absolute returns $|r_t|$. The approximate 95% band for a series with no
  autocorrelation is $\pm 1.96/\sqrt{n}$. (B5.5 defines a different estimator, autocovariances divided by $n$; B5 is not
  a C6 prerequisite, and C6 does not use it.)
- **Volatility of log returns** differs from that of simple returns by far less than its standard error for daily
  data; C6 uses simple returns throughout, as C4 does.

## 6. Drawdowns (C6.2)

- **Drawdown** dated $t$: $D_t = V_t / \max_{s \le t} V_s - 1 \le 0$, with the running peak taken over the series as
  given, its **first value included**. A return series starts from a growth of 1 before its first return (as the
  `c4_9_worst_year` drill does), so a loss on the first day is already a drawdown. **Maximum drawdown** $= \min_t D_t$
  (C4 section 7), 0.0 if the series never falls below a previous peak.
- **Episodes.** An episode is a maximal run of consecutive dates with $D_t < 0$. Its **peak** is the last date before
  the run (where $D = 0$); its **trough** is the date of the run's lowest $D_t$ (the first such date if tied); its
  **recovery** is the first date after the trough with $D_t = 0$ (the value back at or above the peak), or none if the
  series ends under water. Computing $D_t$ as `values / values.cummax() - 1` makes it exactly 0.0 on every new or equal
  peak, so no tolerance is needed.
- **Durations, in rows** (business days in v1, months in a monthly series; never calendar days):
  - **decline** = trough − peak;
  - **recovery time** = recovery − trough;
  - **time under water** (duration) = recovery − peak: the number of returns from the peak to the first close back at
    or above it. An unrecovered episode has no recovery date; its duration so far is last date − peak, and it is
    reported as **ongoing** (a lower bound), never as a recovered figure.
- **The deepest drawdown and the longest time under water are different questions** and may be different episodes.
- **Converting to years** by $/252$ overstates the time by about 3.5% in this calendar (about 261 business days a year;
  C4 section 2): 453 business days are 1.74 years, not 1.80. Report business days, or months of 21 business days, and
  say which; use 252 only where a brief asks for years and say so.
- **Drawdown distribution.**
  - Monte Carlo: daily **simple** returns independent and normal with mean $\mu/252$ and standard deviation
    $\sigma/\sqrt{252}$ ($\mu$, $\sigma$ the annual arithmetic mean and volatility), a path of $H$ days starting from 1
    (the start counts as the first peak), the statistic computed per path.
  - Resampling history: B4.9's circular block bootstrap, 21-day blocks.

## 7. Expected Shortfall (C6.5)

- **Finite sample** (historical or simulated): with $q_\alpha$ the section 3 quantile,
  $\text{ES}_c = -\operatorname{mean}\{r_t : r_t \le q_\alpha\}$, the average of the returns **at or below** the quantile
  (`<=`, so an exact tie at the quantile counts). Always $\text{ES}_c \ge \text{VaR}_c$. With $n = 782$ at 99% that is
  the 8 worst returns; at 95%, the 40 worst.
- **A known distribution** (scenarios with probabilities, a payoff with atoms): VaR is the lower quantile of the loss
  $L = -r$, $\text{VaR}_c = \inf\{\ell : P(L \le \ell) \ge c\}$, computed exactly, and
  $\text{ES}_c = \frac{1}{\alpha}\big(\mathbb{E}[L\,\mathbf{1}\{L > \text{VaR}_c\}] + \text{VaR}_c\,(P(L \le \text{VaR}_c) - c)\big)$:
  the average loss over the worst $\alpha$ of probability, the outcome at the VaR taking only the probability needed to
  make up $\alpha$. For a continuous distribution this is $\mathbb{E}[L \mid L \ge \text{VaR}_c]$.
- **Coherence.** ES is subadditive, $\text{ES}(A + B) \le \text{ES}(A) + \text{ES}(B)$; VaR is not. C6.5's example:
  two independent positions that each lose with probability 0.04 have a 95% VaR that is a gain alone and a loss
  together. The sample estimator above is subadditive too when both use the same $n$ and $\alpha$ (it averages a fixed
  number of worst outcomes).
- Names: Expected Shortfall (ES), also called Conditional VaR (CVaR). The firm writes ES.

## 8. Monte Carlo VaR (C6.4)

- **Risk factors.** The holdings' base-currency simple returns. The $h$-day return vector is modelled as
  $\mathbf{R} \sim \mathcal{N}(h\hat{\boldsymbol\mu}, h\hat{\boldsymbol\Sigma}_d)$ ($\hat{\boldsymbol\mu} = \mathbf{0}$ by
  default, as section 4), drawn as $\mathbf{R} = h\hat{\boldsymbol\mu} + \sqrt{h}\,\mathbf{Z}\mathbf{L}^\top$ with
  $\mathbf{Z}$ standard normal draws from the function's `rng` and $\mathbf{L}$ the lower Cholesky factor of
  $\hat{\boldsymbol\Sigma}_d$ (B1.6). Compounding within the horizon is ignored (it is small over a month); prices at the
  horizon are $S_h = S_0(1 + R)$.
- **Fat tails and joint crashes** (risk.simulation_design): the multivariate Student $t$ with $\nu$ degrees of freedom
  and the **same covariance**:
  $\mathbf{R} = h\hat{\boldsymbol\mu} + \sqrt{h}\,\sqrt{(\nu - 2)/\nu}\;\mathbf{Z}\mathbf{L}^\top / \sqrt{W/\nu}$, with one
  $W \sim \chi^2_\nu$ per scenario shared by every asset (which is what makes extremes arrive together). $\nu = 5$
  unless the brief says otherwise.
- **Portfolio value at the horizon**: each linear holding $V_i(1 + R_i)$; each non-linear instrument at its value
  function evaluated on the simulated prices (a structured note maturing at the horizon: its payoff). P&L
  $= V_h - V_0$; VaR and ES from the simulated P&L (or return $P\&L/V_0$) by sections 3 and 7.
- **A linear portfolio under the normal model** converges to the zero-mean parametric VaR of section 4,
  $z_c\sigma_p\sqrt{h}$: the cross-check that needs no simulated truth.
- **Randomness.** Functions take `rng: np.random.Generator` and draw only from it (C4, B3); checks use
  `s.expect_reproducible` and `s.uses_global_random`. Seeds are 8-digit dates.
- **How a check tolerates simulation error.** A simulated VaR from $N$ scenarios has standard error
  $\operatorname{SE}(\widehat{\text{VaR}}) \approx \sqrt{\alpha(1-\alpha)/N}\,/\,f(q_\alpha)$, with $f$ the density of the
  simulated P&L at its $\alpha$-quantile, taken from a large reference simulation (or the normal density where the
  model is normal). A simulated ES has
  $\operatorname{SE}^2 \approx \big(\operatorname{Var}(L \mid L \ge \text{VaR}) + (1-\alpha)(\text{ES} - \text{VaR})^2\big)/(N\alpha)$.
  Checks pass the model's parameters **into** the player's function (so only sampling error separates the answer from
  the truth), compare with `expect.estimate(value, truth, se, z=4)`, compute the truth offline with a very large
  simulation in the generator (never at check time), and are swept over at least 200 seeds before shipping: max $|z|$
  under about 4, and the $z$ values spread like a standard normal. A wrong method (draws that ignore correlation, a
  linearised note) must fail by many standard errors; if it does not, the check is too loose to teach anything.
- **A player's own standard error is an estimate too.** The order-statistic estimate of C6.4 is uncertain by about 10%
  at 200,000 scenarios and a 20-batch estimate by about 16% at any size, so a figure built on it (scenarios needed for
  a target error go with its square) is judged against the player's own standard error, not the truth; and a band on
  the standard error itself must allow for the largest number of scenarios the brief permits (C6.4's master caps it
  at 2,000,000 for that reason).

## 9. Backtesting VaR (C6.5)

- **Forecast and outcome.** The VaR forecast for day $t+1$ is built from data up to and including day $t$ (section 5).
  The day is an **exceedance** when $r_{t+1} < -\text{VaR}_{t+1|t}$ (strictly). A historical VaR backtest uses the
  rolling window of the 250 returns ending at $t$, so the first forecast is for the 251st return. $n$ is the number
  of days forecast and $x$ the number of exceedances; $p = \alpha$ is the promised rate.
- **Kupiec's proportion-of-failures test** (two-sided in effect: too many or too few):
  $$\text{LR}_{\text{POF}} = -2\ln\!\big[(1-p)^{n-x}p^{x}\big] + 2\ln\!\big[(1-\hat\pi)^{n-x}\hat\pi^{x}\big], \qquad \hat\pi = x/n$$
  with $0 \ln 0 = 0$ (so $x = 0$ and $x = n$ are defined), compared with $\chi^2_1$: p-value `scipy.stats.chi2.sf(LR, 1)`.
  Reject at 5% when $\text{LR} > 3.841$.
- **The exact binomial test**, for small $n$ (a few years of months): under a correct model $x \sim
  \text{Binomial}(n, p)$; the one-sided p-value for "too many exceedances" is $P(X \ge x) =$
  `scipy.stats.binom.sf(x - 1, n, p)`. Name the side (B4.4). With 12 monthly forecasts the $\chi^2$ approximation is
  poor; use the exact test and say so.
- **Christoffersen's independence test.** With $I_t$ the exceedance indicators, count the transitions between
  consecutive days, $n_{ij}$ = days with $I_{t-1} = i$ and $I_t = j$ ($n - 1$ transitions in all). With
  $\hat\pi_{01} = n_{01}/(n_{00} + n_{01})$, $\hat\pi_{11} = n_{11}/(n_{10} + n_{11})$ and
  $\hat\pi = (n_{01} + n_{11})/(n - 1)$:
  $$\text{LR}_{\text{ind}} = -2\ln\!\big[(1-\hat\pi)^{n_{00}+n_{10}}\hat\pi^{\,n_{01}+n_{11}}\big] + 2\ln\!\big[(1-\hat\pi_{01})^{n_{00}}\hat\pi_{01}^{\,n_{01}}(1-\hat\pi_{11})^{n_{10}}\hat\pi_{11}^{\,n_{11}}\big]$$
  with $0 \ln 0 = 0$ and a term dropped when its denominator is zero (no exceedance ever followed by another day gives
  $\hat\pi_{11}$ no data: its factor is 1). Compared with $\chi^2_1$. **Conditional coverage**
  $\text{LR}_{\text{cc}} = \text{LR}_{\text{POF}} + \text{LR}_{\text{ind}}$, compared with $\chi^2_2$ (5% critical value
  5.991). Exceedances that cluster (C6.1) fail the independence test even when their number is right.
- **Reading a backtest.** Passing says the model's failure rate was not detectably wrong over this sample; it does not
  make the model right, and a short sample has little power. Failing in a stressed window says the model missed that
  window; it is evidence about the model, not a forecast of the next window.

## 10. Data used by C6.1 to C6.5 (to avoid repeats)

| Lesson | Data |
|---|---|
| C6.1 | `v1/market/index.csv` around the high-volatility spell of 13 October 2025; `regimes.csv`; environments in hidden checks |
| C6.2 | the five model portfolios' daily values (`model_values.csv`, built from `v1/finance/fund_prices.csv` by `c6a/gen_c62.py` with `qcheck.backtest`, monthly rebalancing, net of fund charges, gross of advisory fees) |
| C6.3 | the Chen-Whitfield Family (C022, USD base, USD and GBP accounts), the firm's largest client; other clients in hidden checks |
| C6.4 | the Kaltenbach Family Office (C027, EUR base): `kaltenbach_returns.csv` (daily EUR returns of its 15 shares and of FNM) and `kaltenbach_positions.csv`, built by `c6a/gen_c64.py`; its barrier reverse convertible on FNM (notional EUR 2m, price 103.50%, fixing 35.00 on 2025-11-28, barrier 75% at maturity only, coupon 9%, maturity 2026-11-30, 21 business days); true quantiles and densities in `c6a/c64_truth.json` and `c6a/c64_hidden_truth.json` (20 million scenarios) |
| C6.5 | the monthly VaR model (95%, 21-day normal, zero mean, 250 daily returns to the previous month end) replayed through `v1/environments/regime_change` (4 exceedances in the 12 months to 2026-05-29); daily backtests of the v1 index (historical 250-day and EWMA, 532 forecast days); the two-note example of section 7; `liquidity_crisis` and `rate_shock` in hidden checks |

**Model portfolios' daily values** (C6.2's `model_values.csv`) start at 100 on 2023-11-01 (income on 2026-02-02),
rebalanced at month-end closes as B4.1 and C4.2 built them, and are cross-checked against `qcheck.backtest`.

**Simulated checks in C6.2 and C6.4** were swept over 100 to 200 seeds before shipping: every max $|z|$ below 4 and the
$z$ values with standard deviations between 0.9 and 1.1; the wrong methods tried (independent draws, a linearised note,
no $\sqrt{h}$, a per-asset $\chi^2$ in the $t$ model, monthly steps or log-return drift in the drawdown outlook) each
fail by more than 5 standard errors on at least one checked figure.

## 11. Factor risk model and risk attribution (C6.6)

Added by the second C6 author (C6.6 to C6.B1). Generators and every prose figure's script for sections 11 to 17:
`content/datasets/generators/lesson_files/c6b/` (`ref.py` is the independent reference library).

- **Inputs.** Daily simple returns of the holdings in the base currency (dates by holdings) and daily factor returns
  (dates by factors), on the **common dates**: rows where every holding and every factor has a value.
- **Factors on v1 data** are C4 section 12's asset-class factors `EQUITY`, `BOND`, `GOLD` (`asset_factors_daily.csv`,
  daily **excess** returns). Never the screening factors (C4 sections 10 and 12).
- **Regression.** Each holding separately, OLS with an intercept, on **plain** daily returns (not excess):
  $r_{i,t} = a_i + \sum_k b_{ik} f_{k,t} + e_{i,t}$. The intercept absorbs the mean and the risk-free rate, which carry
  no risk; the loadings are what a risk model uses. (C4's alpha regressions put excess returns on the left; that is a
  different question.)
- **The model.** $\mathbf{B}$ the loadings (holdings by factors); $\boldsymbol\Sigma_f$ the **sample** covariance
  (`ddof=1`) of the factor returns on the same dates, ×252; the **specific variance** $d_i$ = sample variance (`ddof=1`)
  of holding $i$'s residuals, ×252 (not RSS/$(n-k-1)$). Then
  $$\boldsymbol\Sigma_M = \mathbf{B}\boldsymbol\Sigma_f\mathbf{B}^\top + \operatorname{diag}(\mathbf{d})$$
  Because OLS residuals are uncorrelated in sample with every factor, the diagonal of $\boldsymbol\Sigma_M$ equals each
  holding's sample variance **exactly** (C4 section 5's identity, with several factors). The off-diagonal entries differ
  from the sample covariance: specific returns are **assumed** uncorrelated. $R^2_i = 1 - d_i / s_i^2$.
- **Exposures.** $\mathbf{b}_p = \mathbf{B}^\top\mathbf{w}$, the portfolio's loading on each factor.
- **Attribution by holding** (any covariance $\boldsymbol\Sigma$, sample or model; annual; weights matched by label):
  $\sigma_p = \sqrt{\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}}$; **marginal contribution**
  $\text{MCR}_i = (\boldsymbol\Sigma\mathbf{w})_i / \sigma_p = \partial\sigma_p / \partial w_i$, the change in volatility per
  unit of weight added to holding $i$ and funded from riskless cash; **component contribution**
  $\text{CR}_i = w_i\,\text{MCR}_i$, with $\sum_i \text{CR}_i = \sigma_p$ exactly (Euler); **share**
  $\text{CR}_i / \sigma_p = w_i(\boldsymbol\Sigma\mathbf{w})_i / \sigma_p^2$, which is B1.4's and C4 section 4's "risk
  contribution" verbatim. Negative weights (hedges, shorts) are allowed; a negative component reduces risk.
- **Attribution by factor** (under the model): factor $k$'s component $b_{p,k}(\boldsymbol\Sigma_f\mathbf{b}_p)_k / \sigma_M$,
  the specific component $\sum_i w_i^2 d_i / \sigma_M$; together they sum to $\sigma_M = \sqrt{\mathbf{w}^\top\boldsymbol\Sigma_M\mathbf{w}}$
  exactly, **not** to the sample $\sigma_p$. A check compares each with its own reference.
- **A trade.** For weight changes $\Delta\mathbf{w}$ (a switch sums to zero), the first-order change in volatility is
  $\sum_i \text{MCR}_i\,\Delta w_i$; the exact change is the recomputed $\sigma_p$ minus the old one. Marginal contributions
  are taught by bumping one weight ($(\sigma_p(\mathbf{w} + h\mathbf{e}_i) - \sigma_p(\mathbf{w}))/h$), not by calculus:
  B2 is not in C6's chain.

## 12. Concentration and liquidity (C6.7)

- **Weights for concentration** are each holding's share of the **whole** portfolio's value in the base currency,
  including holdings with no market (a private fund at its last NAV).
- **Herfindahl** $\text{HHI} = \sum_i w_i^2$; **effective number** $N_{\text{eff}} = 1/\text{HHI}$ (C4 section 5);
  **top-$N$ share** = the sum of the $N$ largest weights. By group (sector, currency, issuer): add the weights within each
  group first, then the same measures.
- **Look-through.** An index fund is a slice of its index: the family's exposure to a company is its direct weight plus
  the fund's weight times the company's weight in the index on the as-of date (C4 section 7a's index weights: FY2025
  `shares_m` × close × `usd_per_unit`).
- **C1.3's conventions, verbatim.** ADV = the **mean** daily volume (shares) over the **20 business days up to and
  including** the as-of date; participation capped at $\pi = 0.20$ of ADV; **days to liquidate**
  $d_i = \lceil q_i / (\pi\,\text{ADV}_i) \rceil$ (a partial day is a day); square-root impact with $Y = 1$.
- **Funds and private holdings.** An ETF or ETC is taken to sell in one day: creation and redemption make its liquidity
  that of its basket, not of its own screen (C1.7); no cost is charged on it. A private fund cannot be sold before its
  term (C1.9): no days to liquidate, excluded from the sale, its value reported as **not liquidatable**.
- **Liquidity profile** at $D$ business days: $\sum_i V_i \min(1, D/d_i) / V$, the share of the whole value sold by then
  if each holding is sold in equal daily slices; private holdings count as zero.
- **Cost of the sale** of holding $i$ (C1.3): the half-spread on its value plus the impact of each daily slice,
  $$c_i = V_i\left(\tfrac12\,\bar s_i + \sigma_i\sqrt{\frac{q_i}{d_i\,\text{ADV}_i}}\right)$$
  with $\bar s_i$ the mean quoted spread over the same 20 days as a decimal (`spread_bps` / 10,000) and $\sigma_i$ the
  holding's daily sample standard deviation over the risk window.
- **Spreads.** v1 has volumes but no spreads: the dealing desk's quoted spreads are `spreads.csv` (`date`, `ticker`,
  `spread_bps`; once, at `content/datasets/lessons/C6/spreads.csv`, declared as `lessons/C6/spreads.csv`), built by
  `c6b/gen_spreads.py` with `build_environments.py`'s spread model (C4-era market caps, v1's regime
  scale, its own seed). The environments carry `spread_bps` themselves.
- **Liquidity-adjusted VaR** (normal, zero mean, confidence $c$): every liquid holding is sold in equal slices over its
  $d_i$ days, so during day $k = 1, 2, \dots$ it is exposed by $x_{k,i} = V_i \max\!\big(0, (d_i - k + 1)/d_i\big)$; with
  $\boldsymbol\Sigma_d$ the daily sample covariance of base-currency returns,
  $$\text{LVaR}_c = z_c\sqrt{\sum_{k=1}^{\max d}\mathbf{x}_k^\top\boldsymbol\Sigma_d\,\mathbf{x}_k} \;+\; \sum_i c_i$$
  in money. One holding: $z_c\,\sigma V\sqrt{(d+1)(2d+1)/(6d)} + c$, the closed form checks use. With every $d_i = 1$ the
  first term is the 1-day parametric VaR. Over horizons of months the normal model and independent days are rough
  (section 2): the figure says how much slower an exit makes the risk, not what the loss will be.
- **Crisis liquidity** uses the same rules on `liquidity_crisis_prices.parquet`, as of a named date: C6.7 uses
  2025-01-29, the middle of its 170-day crisis (rows 240 to 409), when volumes are lowest and spreads widest.

## 13. Currency, interest rate and credit risk (C6.8)

- **Currency exposure** $e_c$: the summed weights of the holdings denominated in currency $c \ne$ base.
- **Unhedged** base-currency return: $r^B = (1 + r^L)(1 + r^X) - 1$ (C1.6, C4 section 3), $r^X_t = S_t/S_{t-1} - 1$, $S$ the
  base-currency price of one unit of $c$ (`usd_per_unit` of $c$ over that of the base).
- **Hedged** (fully, a forward rolled daily on the holding's value, C1.6): $r^H_t = r^L_t + (y_{B,t} - y_{c,t})/252$, with
  $y$ the **3M** government yields of the base and the holding's currency dated $t$ (C4 section 7's convention). The second
  term is the forward premium: hedging a higher-yielding currency costs the interest difference. The residual exposure
  on the day's gain ($r^L r^X$) is ignored. A hedge ratio $h$ gives $h\,r^H + (1 - h)\,r^B$.
- **Splitting risk into assets and currencies.** The linear exposure model
  $r_p \approx \sum_i w_i r^L_i + \sum_c e_c r^X_c$: one covariance (daily, `ddof=1`, ×252) of the local returns and the
  currency returns together, exposures $[\mathbf{w}; \mathbf{e}]$, section 11's components. The assets' components and the
  currencies' sum exactly to the linear model's $\sigma$, which differs from the exact unhedged portfolio's by the
  cross terms (a few basis points); a check compares each with its own reference. "The currency share of risk" is the
  currencies' components over the linear $\sigma$.
- **Bond yield** from the clean price and C1.5's ACT/ACT accrued (coupons on the maturity date's day of the month,
  $w$ = days to the next coupon over days in the period), dirty $= \sum_k C_k (1 + y/f)^{-(w + k)}$, solved with a
  root-finder. $t_k = (w + k)/f$ years (C7a's convention).
- **Modified duration and convexity** at the bond's own yield, on the dirty price (restated in C6.8 from C1.5's
  repricing; B2.3 derived them but B2 is outside C6's chain): $D = \sum_k t_k\,\text{PV}_k / P / (1 + y/f)$,
  $C = \sum_k t_k (t_k + 1/f)\,\text{PV}_k / P / (1 + y/f)^2$. **DV01** = $D \times$ dirty value $\times 0.0001$ in money,
  positive for a long position (C7a). A parallel shock $\Delta y$: exact = repriced at $y + \Delta y$; approximate
  $\Delta P/P \approx -D\Delta y + \tfrac12 C\Delta y^2$. A bumped DV01 agrees with the analytic one to `numerical`
  tolerance, not `closed_form`.
- **Spread** $s = y - g(T)$: the bond's yield minus the government **par** yield of the same currency on the same date,
  interpolated linearly in maturity between the 1Y, 2Y, 5Y, 10Y and 30Y quotes, at $T = t_{n-1}$, the time to the last
  payment. (C1.5's definition; C7.4's Z-spread is a different, curve-based measure.)
- **Spread risk.** For a fixed coupon, a spread move is a yield move: spread duration $= D$ and **CS01** (money lost per
  1 bp of spread widening) $=$ DV01. Same number, different driver: rates and spreads often move in opposite directions
  in a flight to quality, and together in a rand sell-off.
- **Expected loss** over one year: $\text{EL} = \text{PD} \times \text{LGD}$, with LGD in money = dirty value $-\,R \times$
  face, $R = 0.40$ of face (C7a), in the base currency at today's rate. PD is the firm's **real-world** one-year
  assumption by rating (`rating_pd.csv`: A 0.0006, BBB 0.0018, BB 0.0080, B 0.0350; AAA 0.0001), not C7.4's
  risk-neutral hazard. The **spread-implied** annual default probability $s / (1 - R)$ (C1.5's arithmetic: a spread that
  paid only for expected loss) is several times the real-world one: the spread also pays for uncertainty and
  illiquidity.
- **Bond return histories.** `bond_returns.csv` (C6.8): each bond's daily local total return by C4 section 12's `BOND`
  rule, $y_{t-1}/252 - D_{t-1}(y_t - y_{t-1})$, with $y_t$ the government par yield interpolated at the bond's remaining
  maturity on $t$ plus its spread on the as-of date, held constant, and $D$ its modified duration at $y$; empty before
  the bond's issue date. Built by `c6b/gen_c68.py`, stored once at `content/datasets/lessons/C6/bond_returns.csv` and
  declared as `lessons/C6/bond_returns.csv`.

## 14. Stress testing (C6.9)

- **A historical scenario** is a window of a recorded or simulated history replayed on **today's** holdings: each share
  moves by its own local-currency return over the window, $P_{\text{end}}/P_{\text{start}} - 1$; each currency by v1's
  rates over the same dates (the environments are priced with v1's exchange rates); each bond by the scenario's yield
  change, repriced at its own yield plus that change (section 13). Only `rate_shock` carries yields; in the others yields
  and spreads are held, and the result says so. P&L $= \sum_i V_i\big((1 + r^L_i)(1 + r^X_i) - 1\big)$ in the base currency.
- **The firm's crisis library**: the window of each environment's deepest index fall, peak close to trough close.
  | Scenario | Environment | Peak | Trough | Index |
  |---|---|---|---|---|
  | long bear | `bear` | 2023-11-08 | 2026-02-10 | -67.7% |
  | volatile slide | `high_volatility` | 2024-03-25 | 2024-09-25 | -39.8% |
  | the turn ("another 2008") | `regime_change` | 2025-05-15 | 2026-07-16 | -51.7% |
  | rate shock | `rate_shock` | 2024-08-21 | 2025-01-08 | -36.1% |
  | liquidity crisis | `liquidity_crisis` | 2024-10-30 | 2024-12-23 | -21.0% |
  A bond in a `rate_shock` window moves by C7a's rule: the 2Y change if $T \le 2$, the 10Y change if $T \ge 10$, linear
  in $T$ between, $T$ its remaining maturity in years. These are synthetic histories: the firm has no data for 2008.
- **A hypothetical scenario** is a stated vector of factor moves: the equity market (each share moves by its **beta**
  times the market move, in its local currency), parallel moves of each currency's government yields, spread changes by
  rating, currency moves against the base, the gold price. A share's beta is the OLS slope, with an intercept, of its
  daily local-currency return on `index.csv`'s daily return over the risk window (plain returns).
- **Sensitivities** are the P&L for a unit move of one factor with the others held: per 1% of the equity market
  ($\sum_i V_i\beta_i \times 0.01$), per 1 bp of rates ($-$DV01) and of spreads ($-$CS01), per 1% of a currency
  ($e_c V \times 0.01$), per 1% of gold. A scenario's linear P&L is the sensitivities times the moves; bonds repriced in
  full add convexity.
- **Reverse stress** (linear P&L $\mathbf{s}^\top\mathbf{x}$, factor moves $\mathbf{x} \sim \mathcal N(\mathbf{0}, h\boldsymbol\Sigma_x)$,
  $\boldsymbol\Sigma_x$ the daily sample covariance of the factor moves, $h$ the horizon in business days): the **most
  likely** move that loses $L$ (positive, money) is
  $$\mathbf{x}^* = -\frac{L\,h\boldsymbol\Sigma_x\mathbf{s}}{\mathbf{s}^\top h\boldsymbol\Sigma_x\mathbf{s}}, \qquad k = \frac{L}{\sqrt{\mathbf{s}^\top h\boldsymbol\Sigma_x\mathbf{s}}}$$
  $k$ standard deviations from no change (the Mahalanobis distance), one-sided normal probability $\Phi(-k)$. Convexity
  makes the repriced loss at $\mathbf{x}^*$ differ from $L$; say so. Under a **stressed** covariance (C4.3's stress days,
  or a hand-set correlation repaired by B1.6's eigenvalue clipping, floor $10^{-6}$, rescaled to a unit diagonal) $k$ is
  smaller: correlations that rise in a crisis bring the loss closer.

## 15. The risk pack (C6.P1): the interface CAP05 builds on

One code base, one entry point per question, every figure labelled (section 1). Inputs everywhere: `positions` with
`ticker`, `quantity`, `currency` (a ticker may appear on several rows: add them); `prices` a **long** table with at least
`date`, `ticker`, `close` (extra columns such as `volume` and `spread_bps` are ignored, so an environment's parquet works
unchanged); `fx_rates` as `fx_rates.csv`; `base` a currency code. Today's weights held constant over every date in
`prices` (section 3), base-currency returns (C4 section 3).

| Function | Returns |
|---|---|
| `portfolio_returns(positions, prices, fx_rates, base)` | `(returns, weights, value)`: the constant-weight daily portfolio return (a dated Series), weights by ticker, total value on the last date |
| `ewma_volatility(returns, lam=0.94)` | dated Series, annualised, section 5 (seeded with the first squared return, `adjust=False`) |
| `historical_var(returns, confidence)`, `expected_shortfall(returns, confidence)` | positive fractions, sections 3 and 7 |
| `max_drawdown(returns)` | negative fraction of the growth of 1 that starts at 1 (section 6) |
| `risk_pack(positions, prices, fx_rates, base)` | dict: `value`, `returns_used`, `volatility` (annual), `ewma_volatility` (last date), `var_99`, `es_99` (1-day historical, every return), `var_95_month` (21-day historical from overlapping compounded returns), `max_drawdown`, `hhi`, `top5_share`, `currency_exposure` (dict currency to weight), `contributions` (Series: each ticker's share of variance, sample covariance) |
| `var_backtest(returns, confidence=0.99, window=250)` | dict: `forecasts` (dated Series, the forecast for each day from the `window` returns before it), `exceedances`, `kupiec_p`, `independence_p` (section 9) |
| `scenario_pack(positions, prices, fx_rates, base, histories)` | dict scenario name to P&L fraction: section 14's library windows replayed on today's holdings, v1 rates for the currencies |
| `sensitivities(positions, prices, fx_rates, base, market)` | dict: `market` (P&L fraction per +1% of `market`'s daily return, through each share's beta of its local return on it) and `currencies` (dict: P&L fraction per +1% of each foreign currency against the base) |
| `hypothetical(positions, prices, fx_rates, base, market, market_move, currency_moves)` | P&L fraction, repriced: $\sum_i w_i\big((1 + \beta_i m)(1 + x_i) - 1\big)$ |
| `check_pack(pack)` | `None`, or `AssertionError` naming the first failure: a missing key, a NaN, `es_99 < var_99`, a drawdown outside $[-1, 0]$, contributions not summing to 1 within $10^{-9}$, a volatility that is not positive |
| `pack_all(holdings, accounts, clients, prices, fx_rates, histories)` | DataFrame indexed by `client_id`: `value`, `volatility`, `var_99`, `es_99`, `max_drawdown`, `hhi`, `worst_scenario`, `worst_scenario_pnl`, `exceedances`, each client in its own base currency |

Every VaR in the pack is a 1-day or 21-day historical figure on every return since 2023-11-02, today's weights, the base
currency; the pack's note says so, and says what it leaves out (cash, bonds and funds, which `holdings.csv` does not
carry; liquidity; anything worse than the window).

## 16. The Solberg review (C6.B1)

- **The family**: the Bekker Family Trust (C021, base rand): its 18 shares (rand and dollar) from `holdings.csv`, the
  Republic of South Africa 7.25% 2031 (VHB050, face ZAR 60 million, `bond_returns.csv`) and the gold ETC (KGLD, about
  USD 1.5 million). Daily returns in rand on every v1 date (782).
- **Three conditions, each from returns generated together.** *Calm*: the v1 calm days; *stressed*: the bear and
  high-volatility days (C4.3's set). Both give historical and parametric figures. *Crisis*: a covariance, not a sample: the
  stressed days' volatilities with their correlation matrix moved halfway to one, $\mathbf{C}_{\text{crisis}} =
  \tfrac12\mathbf{C}_{\text{stress}} + \tfrac12\mathbf{1}\mathbf{1}^\top$ (a convex blend of correlation matrices is one, so
  no repair is needed); its figures are parametric and Monte Carlo (section 8's multivariate $t$, $\nu = 5$, one
  $\chi^2$ per scenario). Environment share paths are never joined to v1 bond or gold returns.
- **Monte Carlo truth in closed form.** Under the multivariate $t$ with shared $W$, a linear portfolio's return is a
  scaled univariate $t_\nu$: $\text{VaR}_c = \sigma_p\sqrt{(\nu-2)/\nu}\;t_{\nu}^{-1}(c)$, and
  $\text{ES}_c = \sigma_p\sqrt{(\nu-2)/\nu}\;\frac{f_\nu(t_c)}{1-c}\,\frac{\nu + t_c^2}{\nu - 1}$, $t_c = t_\nu^{-1}(c)$.
  Checks compare simulated figures with these through `expect.estimate` and section 8's standard errors, the ES
  standard error multiplied by 1.15: a 200-seed sweep of 200,000 scenarios gave $z$ a standard deviation of 1.13 without
  it and 0.98 with it (max $|z|$ 3.1); per-asset $\chi^2$ draws fail by 26 standard errors (`c6b/b1_figures.py`).
- **The record**: section 9's backtest of the 1-day 99% historical VaR (250-day window) on the family's v1 history;
  volatility clustering as the lag-1 autocorrelation of squared portfolio returns (section 5); the probability of a
  drawdown of 10% or worse within 252 days from B4.9's circular block bootstrap (21-day blocks) of the family's daily
  returns: 0.252 from 400,000 paths in `c6b/b1_figures.py` (independent days give 0.33), checked with the binomial
  standard error at 5,000 paths; a 200-seed sweep gave max $|z|$ 2.8.

## 17. Data used by C6.6 to C6.B1 (to avoid repeats)

| Item | Data |
|---|---|
| C6.6 | the Reyes-Montoya family (C024, USD): its 16 shares plus MWEI, SGBE and KGLD on the fund platform (`reyes_montoya_positions.csv`, `c6b/gen_c66.py`); C4's `asset_factors_daily.csv`; the four funds at the flagship's weights (Implement); a hedged book and `rate_shock` with other factors (hidden) |
| C6.7 | the Beaumont family (a prospect, USD): 6,500,000 Beaumont Hotels shares, ETFs, four shares, a private fund (`beaumont_positions.csv`, `c6b/gen_c67.py`); `spreads.csv`; the Pillay Family Trust's rand shares (Implement); `liquidity_crisis` as of 2025-01-29 and the Mahlangu Family Trust's rand shares (hidden) |
| C6.8 | the Farrington family (C032, GBP): its 12 shares and Strand Residential's 2031 and 2036 rand bonds (ZAR 14m and 10m face; `farrington_positions.csv`, `c6b/gen_c68.py`); `bond_returns.csv`, `rating_pd.csv`; the Delacroix family half hedged in euros (hidden) |
| C6.9 | the Iyer Family Trust (C025, USD): 21 shares, VHB035, VHB046, VHB042 and KGLD (`iyer_positions.csv`, `c6b/gen_c69.py`); the crisis library; the Haddad family (Implement demo) |
| C6.P1 | every client's share holdings in its own base currency; the Abiodun Family (C030) visible; others and environments hidden |
| C6.B1 | the Bekker Family Trust (section 16) |
