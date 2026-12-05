Milestone 4 brief: quantitative finance (B5, C4, C5, C6, C7, C8; capstones CAP03, CAP04, CAP05). It applies
on top of `brief_common.md`. Read that first; where the two differ, this one wins.

`brief_m3.md` still holds the house conventions for returns, rates, money, statistics, randomness and
notation (its section 3), and its rules for checks and keys (section 5). Read both sections and follow them.
This brief adds to them and overrides them where it says so.

## 1. Read before you start

**`docs/content-authoring.md`, in full.** Its sections are the contract, especially:
- "Independence by tier";
- "Numbers: tolerances, randomness and cross-checks";
- "Structured findings";
- "Research work: look-ahead, backtests and reports" (new);
- "Capstones" and "Boss lessons";
- "Libraries": cvxpy is new.

**Datasets.** Read the manifest of every dataset you use:
- `v1/market`, `v1/finance` (yield curves for risk-free rates, bonds, funds);
- `v1/environments` (new: alternative markets);
- `v1/screening` (2,000 companies);
- `v1/research` (new: survivorship and look-ahead traps).

**Reference lessons.** Read one finished lesson at your tier first, then look at the boss nearest to yours:
- tier 3: `content/lessons/B4/B4.4/`;
- tier 4: `content/lessons/B4/B4.7/`;
- closest bosses: `content/lessons/B4/B4.B1/`, `content/lessons/C3/C3.B1/`.

**Prerequisites.**
- C4 requires C1, B1 and B4.
- C5 requires C4 and B2.
- C6 requires C4 and B4.
- C7 requires C1, B2 and B3.
- C8 requires C4, B4 and A5.
- B5 requires B1, B2 and B4.

Read the map entries and the finished lessons of every module you build on. Require only what they teach.

## 2. Module settings

Independence follows the guide's table exactly:

| Module | Tier | Implement / Apply / Master; boss parts | `location` | Usual `npc` |
|---|---|---|---|---|
| C4 Portfolio Theory | 3 | specified / specified / **open**; boss parts open | `portfolio` | `naledi`, `tobias`, `eleanor` |
| C6 Risk Management | 3 | specified / specified / **open**; boss parts open | `risk` | `ingrid`, `naledi` |
| C7 Fixed Income and Derivatives | 3 | specified / specified / **open**; boss parts open | `markets` | `tobias`, `naledi`, `eleanor` |
| C5 Portfolio Optimisation | 4 | specified / **open** / **open**; boss parts open | `portfolio` | `naledi`, `eleanor` |
| C8 Quantitative Research | 4 | specified / **open** / **open**; boss parts open | `quant_lab` | `tobias`, `eleanor` |
| B5 Advanced Statistical Methods | 4 | specified / **open** / **open**; boss parts open | `quant_lab` | `tobias`, `ingrid` |

`defended` needs the boardroom rubric engine of Milestone 8: never use it here.

**Naledi Dube** (portfolios) and **Ingrid Solberg** (risk) are now NPCs with rooms of their own, so `npc` may be
`dev`, `tobias`, `eleanor`, `naledi` or `ingrid`. Camille Laurent stays a requester.

## 3. Conventions C4 fixes for C5, C6 and C8

Never contradict these.

**Returns.**
- Simple returns are decimals. Portfolio returns are weighted sums of simple returns, never of log returns.
- Log returns appear only where a lesson needs them (B5, and C8's time-series work), named `log_return`.
- Annualise: a mean ×252 (×12 monthly, ×52 weekly), a volatility ×√252.
- Covariance is the sample covariance (`ddof=1`) of simple daily returns, annualised ×252.

**Risk-free rate.**
- For daily work, the 3M government money-market yield in the portfolio's currency from `v1/finance/yield_curves.csv`, converted to a daily rate as yield/252 on each day.
- Say so explicitly in every lesson that uses an excess return.

**Sharpe ratio.**
- $\frac{\bar{r} - \bar{r}_f}{s}\sqrt{252}$ on daily excess returns, with $s$ the sample standard deviation of the excess returns.
- Sortino, information ratio and others are defined once, in C4.6, and reused verbatim.

**Net or gross.**
- Every return series is labelled net or gross of fees and costs.
- NAV returns are net: never subtract a charge from them again.
- Backtest returns are gross unless costs are applied; say which.

**Rebalancing and costs.** Weights decided at a close earn the next period's returns. Costs are basis points
on one-way turnover, charged when the new weights take effect: `qcheck.backtest` is the reference.

**Multi-currency portfolios.** The base currency is named in every brief. Convert prices with
`v1/market/fx_rates.csv` (USD per unit) on the same date.

**Limited liability.** No value per share, NAV or portfolio value below zero is ever published: floor it, or
decline with a reason, as CAP02 does.

**C4's definitions sheet.** The two C4 authors keep one shared definitions sheet,
`docs/briefs/c4_definitions.md`, recording every formula and name the module fixes: risk-free rate, Sharpe,
Sortino, information ratio, tracking error, beta, alpha (as the regression intercept $a$, following B4),
factor definitions and portfolio variance. The first author to need a definition writes it there; the other
reads it. C5, C6 and C8 authors read it before they start.

## 4. Research, strategies and risk

**Never assess performance.**
- No check awards marks for a higher return, Sharpe ratio or fit.
- Checks compare the player's figures with the reference computed on the same data, including on windows and environments the player never saw (`v1/environments`).
- Use `s.expect_no_lookahead` on every signal, factor or feature the player computes from a time series.

**Every strategy, factor or risk report:**
- is written by the player's code to `report.md`, with a Limitations section;
- has its figures checked with `s.expect_figures_reported`.

**The look-ahead auditor.**
- `s.expect_no_lookahead` cuts every dated input at each probe date: further DataFrame or Series arguments indexed by dates, or carrying `date_column`.
- Name any other dated input with `cut=`, for example `cut={0: "published_on"}` for fundamentals known from their publication date.
- Probe dates come from the dates the output reports, so a monthly signal built from daily prices is compared.
- A function whose output is not indexed by date fails with a message saying so. State the output's shape in the brief.

**Processor time.** A run and its checks share 10 seconds of processor time by default; a challenge may raise it with `limits:` (C4's screening-database challenges allow 120 to 200 seconds, `wall_s` 150 or more). A per-company `groupby().apply` over the screening database takes about 36 seconds, so warn in the brief, and keep the reference and the hidden re-runs vectorised.

**The screening universe for factor research.** `v1/screening` prices are fair value from fundamentals times a sentiment term that decays back towards it (AR(1) in logs, monthly persistence 0.90 for the company), as its manifest now records. Cheapness tends to correct and past returns reverse at every horizon: past-12-month winners (skipping a month) trailed losers by about 15% a year decile against decile, t about −3.9.
- Use it: a player who tests momentum here should find it fails, and a player who tests value should find it works.
- Every lesson that reports a factor result on this data says it is a property of this simulated market, not evidence about real markets. Published evidence on real ones differs by period and market.
- Multiple testing and a hypothesis stated before the data is examined matter more, not less, when one factor looks this strong.
- The 60-share daily `v1/market` and the `v1/environments` have no such construction. Use them to show a result that does not travel.

**Optimisers.**
- Check against closed forms: minimum variance ∝ Σ⁻¹1, tangency ∝ Σ⁻¹(μ − r_f).
- Otherwise check independent formulations and optimality conditions (KKT, binding constraints), within `numerical` tolerances. Never compare against cvxpy itself.
- cvxpy is available, and so is `scipy.optimize`. In scipy 1.15, SLSQP returns no multipliers.

**Investment honesty.** A backtest is not a forecast; an optimiser's weights are only as good as its inputs; VaR is
not a worst case. Every report says what it does not show.

**The milestone's exit criterion.** A player can take a factor idea from hypothesis to a costed, out-of-sample
evaluation and report what it does not show. **C8.P1 (The investment committee's factor model) must demand
all of it end to end:**
- a stated hypothesis;
- point-in-time data, with the look-ahead auditor applied;
- costs;
- an out-of-sample or walk-forward evaluation;
- a report with a Limitations section.

C8.B1 and CAP03 build on it.

## 5. Self-checks before you report

These are the defects reviewers found in every Milestone 3 module. Do all of them for every challenge, boss
part and drill:
1. **Rules in the brief.** List every rule each check enforces and confirm that the brief states it: banned functions, return types (NumPy array, DataFrame, list), index and column names, "do not change the inputs", rounding and units.
2. **Alternative solutions.** Write at least one correct alternative per Apply, Master and boss part, different in method, and put it through `assessment.judge`. Correct work rejected in Milestone 3 included:
   - a heatmap drawn with `imshow`;
   - an unnamed Series;
   - a NumPy integer;
   - vectorised inputs;
   - a function that takes `rng`;
   - `lstsq` against `solve`;
   - a rank test instead of a difference in means.
3. **Floating-point boundaries.** No exact comparison where a correct method differs by rounding, including summation order.
4. **Figures in prose.** Compute every figure and data claim in the prose (understand.md, dialogue, debriefs, explanations) from a script, and keep the script in `content/datasets/generators/lesson_files/<your folder>/`.
5. **Sampled checks.** Sweep every sampled check over many seeds: max|z| under about 4.
6. **Memory and time.** Stay under the 768 MB memory limit. Re-running a solution on several environments multiplies its runtime, so budget for it.
7. **Maths and validation.** Run `tools/check_maths.py` on your ids and `tools/validate_content.py`.

## 6. Capabilities and office objects

Use exactly these where they apply. Every other lesson declares a unique id with no object.

| Lesson | id | name |
|---|---|---|
| C4.P1 | `portfolio_analytics` | Portfolio analytics |
| C4.P2 | `factor_analysis` | Factor analysis |
| C4.B1 | `return_analysis` | Return analysis |
| C6.P1 | `risk_dashboard` | Risk dashboard |
| C6.B1 | `risk_review` | Risk review |
| C5.P1 | `rebalancing_engine` | Rebalancing engine |
| C5.P2 | `attribution_system` | Portfolio attribution system |
| C5.B1 | `mandate_portfolio` | Mandate portfolio |
| C7.P1 | `rates_options_module` | Rates and options module |
| C7.B1 | `founder_hedge` | Founder hedge |
| C8.P1 | `factor_model` | Investment committee factor model |
| C8.B1 | `backtest_audit` | Backtest audit |
| B5.B1 | `tail_model` | Tail model |
| CAP03 | `factor_research_platform` | Factor investing research platform |
| CAP04 | `portfolio_optimiser` | Portfolio optimiser |
| CAP05 | `risk_engine` | Risk engine |

`C5.B1`'s capability has no office object; all the others do.

## 7. Verification you must run

1. `cd backend && uv run pytest tests/test_content.py -q -k "<your ids> or <your drill prefixes>"`
2. `uv run python ../tools/check_maths.py <your ids> <R.your drill prefixes>`: zero problems.
3. `uv run python ../tools/validate_content.py`: nothing about your files.
4. The self-checks in section 5.
