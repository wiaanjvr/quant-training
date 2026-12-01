Milestone 3 brief: mathematics and finance (B1 to B4, C1 to C3, capstones CAP01 and CAP02). It applies to
every Milestone 3 lesson on top of `brief_common.md`. Read that first; where the two differ, this one wins.

## 1. Read again before you start

`docs/content-authoring.md` has new sections since Milestone 2. Read them in full:
- "Maths and money in Markdown";
- "Numbers: tolerances, randomness and cross-checks";
- "Structured findings";
- "Capstones";
- the `v1/finance` row of the datasets table;
- the new widgets.

Then read `content/datasets/v1/finance/manifest.json` (conventions, identities, stories) if your module touches
statements, rates, bonds, funds or macro data.

The common brief says module A3 requires A1 and module A5 requires A3. For this milestone the chains are:
- C1 requires A1 only.
- C2 requires C1 and A3.
- C3 requires C2.
- B1, B2 and B3 require A3.
- B4 requires B3.

Require only what the chain teaches.

**C1 is plain Python.** Starters, solutions and briefs use the standard library only: no numpy, no pandas, no
need for anything A3 teaches. Checks may use anything.

The common brief says "Do not create widgets; omit widget". That still holds, except that the lessons listed
in section 7 use the widget named there.

## 2. Module settings

| Module | Tier | Implement / Apply / Master | `location` | Usual `npc` |
|---|---|---|---|---|
| C1 Financial Markets | 1 | guided / scaffolded / specified (as the guide's tier table) | `markets` | `dev`, `tobias`, `eleanor` |
| C2 Financial Statements | 2 | scaffolded / specified / specified | `research` | `tobias` (Eleanor for some) |
| C3 Valuation | 2 | scaffolded / specified / specified | `research` | `tobias`, `eleanor` |
| B1 Linear Algebra, B2 Calculus and Optimisation, B3 Probability | 2 | scaffolded / specified / specified | `quant_lab` | `dev`, `tobias` |
| B4 Statistics | 3 | specified / specified / open (the player chooses the design; checks assess behaviour, not structure), with research-style findings | `quant_lab` | `tobias`, `eleanor` |

Colleagues who are not NPCs at this stage appear in dialogue and as requesters:
- Camille Laurent: client advisory;
- Naledi Dube: portfolios;
- Ingrid Solberg: risk.

Promise no office object unless section 7 names one for your capability.

## 3. Conventions

Never contradict these. A lesson that needs a different convention says so explicitly and says why.

**Returns.**
- Simple returns are decimals: $r_t = P_t / P_{t-1} - 1$.
- Log returns appear only where a lesson introduces them, written $\ell_t = \ln(1 + r_t)$ and named `log_return` in code.
- Annualise volatility with $\sqrt{252}$ and a mean daily return with $\times 252$, or compound with $(1 + R)^{252/n} - 1$; say which.
- The v1 calendar has about 261 business days a year (no holidays). The firm still uses 252, and A3.5 taught this.

**Rates.**
- Rates, yields, coupons, growth rates and charges are decimals. A basis point is 0.0001.
- Day counts: ACT/360 for USD and EUR, ACT/365 for GBP and ZAR. Money-market yields are simple interest.
- Bond yields compound at the coupon frequency: semi-annual for USD, GBP and ZAR, annual for EUR.
- Discounting in valuation is annual, with cash flows at year ends, unless the lesson teaches otherwise.

**Money.**
- Always carry a currency code. Statements are in millions of the listing currency (the `_m` suffix).
- Never write a dollar sign in Markdown (see the guide).

**Statements.**
- Fiscal years end on 31 December; FY2025 is the latest.
- Point in time: FY t accounts are published, and become known to the firm, on 1 March of year t+1. Before that date, only FY t-1 is known. C2.7 teaches this, and later lessons must respect it.

**Statistics.**
- Sample standard deviation uses `ddof=1` (pandas' default; say so where numpy is used, whose default is 0).
- State one-sided or two-sided for every test, and alpha = 0.05 unless the business problem sets another.

**Randomness.**
- Functions take `rng: np.random.Generator`.
- Scripts make one generator with `rng = np.random.default_rng(<seed>)`.
- Seeds are 8-digit dates in the style A3 used (20261130).

**Libraries.**
- numpy, pandas, scipy, matplotlib, seaborn and plotly only. There is no statsmodels or scikit-learn.
- Regression is `numpy.linalg.lstsq` or `scipy.stats`. Optimisation is `scipy.optimize`.

**Notation** (understand.md and briefs):
- scalars are italic ($r$, $\sigma$);
- vectors are bold lower case ($\mathbf{w}$, $\boldsymbol{\mu}$);
- matrices are bold upper case ($\boldsymbol{\Sigma}$, $\mathbf{X}$), with transpose $^\top$;
- expectation $\mathbb{E}[X]$, variance $\operatorname{Var}(X)$, covariance $\operatorname{Cov}(X, Y)$, correlation $\rho$;
- estimates wear hats ($\hat\beta$, $\hat\sigma$);
- WACC is $r_{\text{WACC}}$; cost of equity $r_E$; cost of debt $r_D$; tax rate $t$; growth $g$; terminal growth $g_\infty$; free cash flow to the firm $\text{FCFF}$;
- one symbol means one thing within a module.

## 4. The data you will most likely use

`v1/finance`:
- statements tied exactly to `v1/market/fundamentals.csv`;
- yield curves, policy rates, macro, commodities, funds (MWEI, MWEF, HAEF, SGBE, KGLD, CPIT) and bonds (VHB001 to VHB064).

Planted stories (the manifest has the details):
- **BWS, Brightwater Software (GBP, Technology).** Receivables outgrow revenue (DSO 58 to 83 days). Payables stretch. Development spending is capitalised at a rising rate. FY2025 EBITDA includes a 6.60m one-off gain on the sale of the Ledgerline payroll product line.
- **TMH (Consumer Discretionary).** An inventory build, DIO 64 to 103 days.
- **SBT and HXR.** FY2025 impairments: losses that are mostly not cash.
- **HLD and ELB.** Loss-makers funded by issuing shares; HLD has an accumulated deficit.

Companies by sector:

| Sector | Tickers |
|---|---|
| Consumer Discretionary | ARDM BMH CRA HRL LDR TMH |
| Consumer Staples | JNF NGB OKG RVD SLH YRP |
| Energy | AVP BRE CDG HXR MDO SLP |
| Financials | GRB Garrowby Bank, THB Thornbury Bank, IRA Ironbridge Assurance, MMU Marlow Mutual, KSC Kestrel Capital, PNF Pennant Financial |
| Healthcare | DNP ELB FNM LKD SBT WRH |
| Industrials | ASE BKL CFA DVR FLM STC |
| Materials | AMM BSA CPM GWC KMP TRS |
| Real Estate | ABE CGP HBR LWO QWL SRR |
| Technology | ALD BWS CSM HLD QLN VRC |
| Utilities | EMW FEL HVU KGN MSG WRW |

Financials use a simplified industrial template (see the manifest): say so wherever a lesson computes EBITDA,
gross margin or working capital across all sectors.

Where the curriculum map's context names a business type the data does not have (a "retailer", a "logistics
company"), use the closest universe company and name it, or construct a clean purpose-built company under
`files/` when the concept needs a controlled example. Fictional names only, and never one that clashes with a
universe name.

## 5. Checks and keys

- Use the tolerance policy (`kind=`), and cross-check every formula against an independent computation. For
  sampled results use `expect.estimate` with a standard error you derived; for randomness use
  `s.expect_reproducible` and `s.uses_global_random`.
- A question's `code` is shown to the player. Use it only when the question is about reading that code
  (what does this print?). Never attach code that simply computes the answer to a numeric question: that
  hands the player the answer. When a numeric question does show code that prints a number, the content test
  runs it against the key.
- For every MCQ and numeric key, verify the claim by computation or derivation in your scratch folder. The
  maths and finance keys in this milestone are the most error-prone content in the game, and a wrong key
  teaches a falsehood with authority. Check the things that are easy to get wrong:
  - population versus sample variance;
  - one-sided versus two-sided p-values;
  - annual versus semi-annual compounding;
  - nominal versus real;
  - enterprise versus equity value;
  - which year's shares;
  - the sign conventions in the cash flow statement.
- Master understanding questions ask what a number means for a client or a decision. At least one guards
  against over-reading: a backtest is not a forecast; a clean number is not a correct number; a precise
  valuation is not an accurate one; a significant result is not an important one.
- Investment honesty: never present historical or simulated performance as evidence of future returns.

## 6. Verification you must run

1. `cd /Users/wiaanjvr/Documents/quant-training/backend && uv run pytest tests/test_content.py -q -k "<your lesson ids> or <your drill prefixes>"`
2. `uv run python ../tools/check_maths.py <your lesson ids> <R.your drill prefixes>`: zero problems.
3. `uv run python ../tools/validate_content.py`: nothing about your files.
4. At least three plausible wrong submissions per challenge through the judge (see the common brief).

## 7. Widgets and capability objects

**Widgets.**
- C3.1 and C3.8: `widget: discount_sensitivity`, with params `cash_flow`, `currency`, `growth`, `terminal_growth`, `rate`, `years`.
- B1.2 and B1.5: `matrix_transform`, with params `matrix`, `presets`, `covariance`.
- B2.7: `gradient_descent`, with params `surface` (`round`, `elongated` or `line_fit`), `learning_rate`, `start`, `momentum`. The full parameter table, with defaults, is in the guide under "Widgets".
- B3.4: `distribution_explorer`, with params `distributions`, `initial`, `threshold`.
- B3.9: `clt_sampler`, with params `parents`, `n`, `samples`, `seed`.

Other lessons omit `widget`.

**Capabilities that have office objects:**

| Lesson | Capability id | Name |
|---|---|---|
| C1.B1 | `client_briefing_book` | Client briefing book |
| C2.P1 | `company_analysis_tool` | Company financial analysis tool |
| C3.B1 | `valuation_model` | Valuation model |
| B1.B1 | `factor_lens` | Factor lens |
| B2.B1 | `funding_planner` | Funding planner |
| B3.B1 | `retirement_simulator` | Retirement simulator |
| B4.B1 | `manager_review` | Manager review |
| CAP01 | `equity_screening_engine` | Equity screening engine |
| CAP02 | `company_analysis_system` | Fundamental company analysis system |

C2.P1's capability is the Stage 1 build "Company financial analysis tool"; its name must be exactly that.
Every other lesson declares a unique capability id with no object.
