# QUANTUM: Curriculum Map and Skill Tree

> Generated from `content/curriculum/` by `tools/gen_curriculum_docs.py`. Do not edit by hand.
> For the reasoning behind the sequence, read [Curriculum architecture](02-curriculum-architecture.md).

**6 tracks · 38 modules · 406 lessons (39 bosses, 23 firm-build projects) · 1,062 concepts · 12 capstones.** Authored and playable today: 353 lessons, 1586 graded challenges and drills.

## 1. Skill tree: module dependency graph

An arrow means "must be mastered before". Modules open on mastery of their prerequisites, never on XP.

```mermaid
flowchart TD
  subgraph A["Track A: Python and Software Engineering"]
    A1["A1 Python Foundations"]
    A2["A2 Intermediate and Advanced Python"]
    A3["A3 Python for Data Science"]
    A4["A4 Software Engineering"]
    A5["A5 SQL and Data Engineering"]
  end
  subgraph B["Track B: Mathematics and Statistics"]
    B1["B1 Linear Algebra"]
    B2["B2 Calculus and Optimisation"]
    B3["B3 Probability"]
    B4["B4 Statistics"]
    B5["B5 Advanced Statistical Methods"]
  end
  subgraph C["Track C: Financial Markets and Quantitative Finance"]
    C1["C1 Financial Markets"]
    C2["C2 Financial Statements and Fundamental Analysis"]
    C3["C3 Valuation"]
    C4["C4 Portfolio Theory"]
    C5["C5 Portfolio Optimisation"]
    C6["C6 Risk Management"]
    C7["C7 Fixed Income and Derivatives"]
    C8["C8 Quantitative Research"]
  end
  subgraph D["Track D: Machine Learning"]
    D1["D1 ML Fundamentals"]
    D2["D2 Regression"]
    D3["D3 Classification"]
    D4["D4 Unsupervised Learning"]
    D5["D5 Time-Series Machine Learning"]
    D6["D6 Ensemble Learning"]
    D7["D7 Deep Learning"]
    D8["D8 Reinforcement Learning"]
    D9["D9 ML in Investment Management"]
  end
  subgraph E["Track E: AI Engineering"]
    E1["E1 AI Fundamentals"]
    E2["E2 LLM Engineering"]
    E3["E3 Retrieval-Augmented Generation"]
    E4["E4 Agentic Systems"]
    E5["E5 Production AI"]
    E6["E6 AI Applications in Private Wealth"]
  end
  subgraph F["Track F: AWS and Cloud Engineering"]
    F1["F1 Cloud Fundamentals"]
    F2["F2 AWS Services"]
    F3["F3 AWS Data and ML"]
    F4["F4 Infrastructure and Deployment"]
    F5["F5 Security and Governance"]
  end
  A1 --> A2
  A1 --> A3
  A2 --> A4
  A3 --> A5
  A3 --> B1
  A3 --> B2
  A3 --> B3
  B3 --> B4
  B1 --> B5
  B2 --> B5
  B4 --> B5
  A1 --> C1
  C1 --> C2
  A3 --> C2
  C2 --> C3
  C1 --> C4
  B1 --> C4
  B4 --> C4
  C4 --> C5
  B2 --> C5
  C4 --> C6
  B4 --> C6
  C1 --> C7
  B2 --> C7
  B3 --> C7
  C4 --> C8
  B4 --> C8
  A5 --> C8
  A3 --> D1
  B1 --> D1
  B4 --> D1
  D1 --> D2
  B2 --> D2
  D2 --> D3
  D1 --> D4
  B1 --> D4
  D2 --> D5
  B4 --> D5
  D3 --> D6
  D2 --> D7
  B1 --> D7
  B2 --> D7
  D7 --> D8
  B5 --> D8
  D3 --> D9
  D4 --> D9
  D5 --> D9
  D6 --> D9
  C8 --> D9
  D1 --> E1
  E1 --> E2
  A2 --> E2
  E2 --> E3
  B1 --> E3
  E3 --> E4
  A4 --> E4
  E4 --> E5
  F1 --> E5
  E3 --> E6
  E4 --> E6
  C3 --> E6
  A4 --> F1
  F1 --> F2
  F2 --> F3
  A5 --> F3
  D1 --> F3
  F2 --> F4
  A4 --> F4
  F2 --> F5
  style A fill:#11151C,stroke:#6C9BD2,color:#E9E3D5
  style B fill:#11151C,stroke:#B58BD6,color:#E9E3D5
  style C fill:#11151C,stroke:#C9A45C,color:#E9E3D5
  style D fill:#11151C,stroke:#4FA89A,color:#E9E3D5
  style E fill:#11151C,stroke:#D97B66,color:#E9E3D5
  style F fill:#11151C,stroke:#8FA3B8,color:#E9E3D5
```

## 2. Modules by firm stage

| Stage | Name | Modules | The firm builds |
|---|---|---|---|
| 1 | Establishing the foundation | A1, A3, A5, C1, C2, C3 | Basic stock screener; Financial data ingestion script; Company financial analysis tool |
| 2 | Quantitative research | A2, A4, B1, B2, B3, B4, C4, C6, C8 | Return analysis; Factor analysis; Portfolio analytics; Risk dashboard |
| 3 | Machine learning | D1, D2, D3, D4, D5, D6, D9 | Stock classification models; Financial anomaly detection; Volatility models; Market regime detection |
| 4 | Portfolio intelligence | B5, C5, C7 | Portfolio optimiser; Risk engine; Rebalancing engine; Portfolio attribution system |
| 5 | AI research | D7, D8, E1, E2, E3, E4, E6 | Financial document extraction; Research RAG system; AI company analyst; Earnings call intelligence system |
| 6 | Production infrastructure | E5, F1, F2, F3, F4, F5 | AWS data pipelines; SageMaker ML pipelines; Production APIs; Monitoring systems; Automated research workflows |
| 7 | Investment technology platform | capstone only | Integrated quantitative investment intelligence platform |

## 3. Rank gates

| Tier | Rank | Brief independence | Modules to master | Capstones |
|---|---|---|---|---|
| 1 | Apprentice | guided | none (starting rank) | none |
| 2 | Junior Analyst | scaffolded | A1, A3, A5, C1, C2, C3 | CAP01, CAP02 |
| 3 | Quantitative Analyst | specified | A2, B1, B2, B3, B4, C4, C6, C8 | CAP03 |
| 4 | Senior Quantitative Engineer | open | A4, B5, C5, C7, D1, D2, D3, D4, D5, D6, D9, E1, E2, E3, E4 | CAP04, CAP05, CAP06, CAP07, CAP08, CAP09 |
| 5 | Principal Quantitative Architect | defended | D7, D8, E5, E6, F1, F2, F3, F4, F5 | CAP10, CAP11, CAP12 |

## 4. Module index

| Id | Module | Tier | Stage | Milestone | Requires | Lessons | Concepts |
|---|---|---|---|---|---|---|---|
| [A1](#a1-python-foundations) | Python Foundations | 1 Apprentice | 1 | 2 | none | 10 | 33 |
| [A2](#a2-intermediate-and-advanced-python) | Intermediate and Advanced Python | 2 Junior Analyst | 2 | 2 | A1 | 13 | 35 |
| [A3](#a3-python-for-data-science) | Python for Data Science | 1 Apprentice | 1 | 2 | A1 | 15 | 43 |
| [A4](#a4-software-engineering) | Software Engineering | 3 Quantitative Analyst | 2 | 7 | A2 | 16 | 45 |
| [A5](#a5-sql-and-data-engineering) | SQL and Data Engineering | 2 Junior Analyst | 1 | 2 | A3 | 14 | 37 |
| [B1](#b1-linear-algebra) | Linear Algebra | 2 Junior Analyst | 2 | 3 | A3 | 10 | 28 |
| [B2](#b2-calculus-and-optimisation) | Calculus and Optimisation | 2 Junior Analyst | 2 | 3 | A3 | 10 | 28 |
| [B3](#b3-probability) | Probability | 2 Junior Analyst | 2 | 3 | A3 | 10 | 28 |
| [B4](#b4-statistics) | Statistics | 3 Quantitative Analyst | 2 | 3 | B3 | 12 | 35 |
| [B5](#b5-advanced-statistical-methods) | Advanced Statistical Methods | 4 Senior Quantitative Engineer | 4 | 4 | B1, B2, B4 | 11 | 31 |
| [C1](#c1-financial-markets) | Financial Markets | 1 Apprentice | 1 | 3 | A1 | 10 | 30 |
| [C2](#c2-financial-statements-and-fundamental-analysis) | Financial Statements and Fundamental Analysis | 2 Junior Analyst | 1 | 3 | C1, A3 | 11 | 30 |
| [C3](#c3-valuation) | Valuation | 2 Junior Analyst | 1 | 3 | C2 | 10 | 27 |
| [C4](#c4-portfolio-theory) | Portfolio Theory | 3 Quantitative Analyst | 2 | 4 | C1, B1, B4 | 12 | 32 |
| [C5](#c5-portfolio-optimisation) | Portfolio Optimisation | 4 Senior Quantitative Engineer | 4 | 4 | C4, B2 | 13 | 33 |
| [C6](#c6-risk-management) | Risk Management | 3 Quantitative Analyst | 2 | 4 | C4, B4 | 11 | 27 |
| [C7](#c7-fixed-income-and-derivatives) | Fixed Income and Derivatives | 3 Quantitative Analyst | 4 | 4 | C1, B2, B3 | 12 | 31 |
| [C8](#c8-quantitative-research) | Quantitative Research | 4 Senior Quantitative Engineer | 2 | 4 | C4, B4, A5 | 13 | 35 |
| [D1](#d1-ml-fundamentals) | ML Fundamentals | 3 Quantitative Analyst | 3 | 5 | A3, B1, B4 | 10 | 29 |
| [D2](#d2-regression) | Regression | 3 Quantitative Analyst | 3 | 5 | D1, B2 | 8 | 21 |
| [D3](#d3-classification) | Classification | 3 Quantitative Analyst | 3 | 5 | D2 | 9 | 19 |
| [D4](#d4-unsupervised-learning) | Unsupervised Learning | 3 Quantitative Analyst | 3 | 5 | D1, B1 | 9 | 20 |
| [D5](#d5-time-series-machine-learning) | Time-Series Machine Learning | 4 Senior Quantitative Engineer | 3 | 5 | D2, B4 | 11 | 23 |
| [D6](#d6-ensemble-learning) | Ensemble Learning | 4 Senior Quantitative Engineer | 3 | 5 | D3 | 7 | 15 |
| [D7](#d7-deep-learning) | Deep Learning | 4 Senior Quantitative Engineer | 5 | 5 | D2, B1, B2 | 10 | 29 |
| [D8](#d8-reinforcement-learning) | Reinforcement Learning | 5 Principal Quantitative Architect | 5 | 5 | D7, B5 | 8 | 22 |
| [D9](#d9-ml-in-investment-management) | ML in Investment Management | 4 Senior Quantitative Engineer | 3 | 5 | D3, D4, D5, D6, C8 | 11 | 27 |
| [E1](#e1-ai-fundamentals) | AI Fundamentals | 3 Quantitative Analyst | 5 | 6 | D1 | 9 | 23 |
| [E2](#e2-llm-engineering) | LLM Engineering | 3 Quantitative Analyst | 5 | 6 | E1, A2 | 9 | 23 |
| [E3](#e3-retrieval-augmented-generation) | Retrieval-Augmented Generation | 4 Senior Quantitative Engineer | 5 | 6 | E2, B1 | 11 | 27 |
| [E4](#e4-agentic-systems) | Agentic Systems | 4 Senior Quantitative Engineer | 5 | 6 | E3, A4 | 11 | 26 |
| [E5](#e5-production-ai) | Production AI | 5 Principal Quantitative Architect | 6 | 6 | E4, F1 | 11 | 29 |
| [E6](#e6-ai-applications-in-private-wealth) | AI Applications in Private Wealth | 5 Principal Quantitative Architect | 5 | 6 | E3, E4, C3 | 12 | 27 |
| [F1](#f1-cloud-fundamentals) | Cloud Fundamentals | 3 Quantitative Analyst | 6 | 7 | A4 | 7 | 18 |
| [F2](#f2-aws-services) | AWS Services | 3 Quantitative Analyst | 6 | 7 | F1 | 11 | 26 |
| [F3](#f3-aws-data-and-ml) | AWS Data and ML | 4 Senior Quantitative Engineer | 6 | 7 | F2, A5, D1 | 10 | 24 |
| [F4](#f4-infrastructure-and-deployment) | Infrastructure and Deployment | 4 Senior Quantitative Engineer | 6 | 7 | F2, A4 | 11 | 24 |
| [F5](#f5-security-and-governance) | Security and Governance | 4 Senior Quantitative Engineer | 6 | 7 | F2 | 8 | 22 |

## 5. Lessons

Status: **playable** means authored with all five stages and passing the content tests; a number is the
development milestone in which the lesson is planned. ↺ lists earlier concepts a lesson deliberately re-tests.

### Track A: Python and Software Engineering

#### A1 Python Foundations

Core Python, learned through the firm's first real calculations, client figures and screening rules.

*Tier 1 (Apprentice) · Stage 1 (Establishing the foundation) · Quantitative Research Laboratory · briefs: guided · requires nothing*

**Outcome.** After this module you can write and explain small Python programs that compute returns, format client figures, model a holdings book, screen a list of companies and load the custodian's files safely, without copying from a reference.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **A1.1** Numbers, variables and returns | lesson | Dev's month-end spreadsheet disagrees with the custodian by a few cents and nobody can say why; he asks you to recompute the client returns in code. | Variables and assignment, Integers, floats and arithmetic, Floating-point precision and rounding, Reading and completing a simple function, Simple and holding-period return, Compounding and annualised growth (CAGR) |  | **playable** |
| **A1.2** Strings and report formatting | lesson | Camille's client letters show returns as 0.0734999 and the same company under three spellings of its ticker; the figures must be clean before they leave the building. | Strings, indexing and slicing, String methods for cleaning text, f-strings and number formatting | 3 | **playable** |
| **A1.3** Collections: the holdings book | lesson | Tobias asks what share of the Okafor family portfolio sits in each holding and which sectors it has no exposure to; the answer lives in a holdings book you must model. | Lists and list operations, Tuples and unpacking, Dictionaries and lookups, Sets and membership, Position values and portfolio weights | 3 | **playable** |
| **A1.4** Decisions and loops: screening rules | lesson | Tobias screens companies by hand with a ruler and a printout; he wants his size and leverage rules applied to every company the same way, and the worst peak-to-trough fall of each. | Conditional logic and boolean expressions, for and while loops, Accumulator patterns: running totals, maxima and counts, Drawdown from a running peak | 3 | **playable** |
| **A1.5** Functions: reusable analytics | lesson | Three colleagues now run slightly different copies of your return code and get three answers; the analytics must become functions everyone calls. | Defining functions: parameters, return values and docstrings, Default and keyword arguments, Scope and side effects, Lambda functions, List and dictionary comprehensions, Sorting with key functions | 4 | **playable** |
| **A1.B1** Screener v0 | boss | Eleanor will let research rely on a screening tool only if it reproduces Tobias's hand-built shortlist from the raw vendor lines, including the rows with missing and negative earnings. | integrates earlier concepts | 15 | **playable** |
| **A1.6** Exceptions and validation | lesson | A price of zero in the vendor feed crashed the screener halfway through the universe and silently dropped forty companies from Tobias's list. | Raising and handling exceptions, Validating inputs and failing loudly | 5 | **playable** |
| **A1.7** Files: the custodian's exports | lesson | Every morning Dev retypes the custodian's position export into a spreadsheet; the files should be read by code that notices when a column moves. | Reading and writing text files, CSV and JSON with the standard library, Paths with pathlib | 5 | **playable** |
| **A1.8** Modules, packages and environments | lesson | Your analytics run on your machine and nowhere else; Tobias's laptop has a different Python and the script dies on the first import. | Modules and imports, Packages and project layout, Virtual environments, Installing and pinning packages | 3 | **playable** |
| **A1.B2** The ingestion script | boss | Dev is on leave next week and the morning position load must run without him: read the custodian and vendor files, reject bad rows with a reason, and write a clean holdings file the screener can trust. | integrates earlier concepts | 11 | **playable** |

#### A2 Intermediate and Advanced Python

The language features that turn scripts into dependable, typed, fast and concurrent tools.

*Tier 2 (Junior Analyst) · Stage 2 (Quantitative research) · Quantitative Research Laboratory · briefs: scaffolded · requires A1*

**Outcome.** After this module you can design typed, validated domain objects, extend behaviour with decorators and generators, measure and remove performance bottlenecks, and choose correctly between threads, processes and asyncio for a given workload.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **A2.1** Classes: modelling a security and a position | lesson | The holdings book is a dictionary of dictionaries that breaks whenever Dev adds a column; Tobias wants a Position that cannot be built with a negative price. | Classes and instances, Methods and instance state, Special methods: __repr__, __eq__ and ordering | 4 | **playable** |
| **A2.2** Inheritance and polymorphism: one interface, many instruments | lesson | Naledi's portfolios hold shares, bonds, funds and cash, and the valuation code has an if-statement for each; adding a fifth instrument type should not mean editing every function. | Inheritance and abstract base classes, Polymorphism and duck typing, Encapsulation and properties, Composition over inheritance | 4 | **playable** |
| **A2.3** Type hints and dataclasses: self-documenting records | lesson | A function that expected a weight of 0.05 was handed the string '5%' and produced a portfolio 100 times too large on paper; the interfaces need to say what they accept. | Type hints and static checking, Dataclasses, Frozen records and immutability | 5 | **playable** |
| **A2.4** Pydantic: validating data at the boundary | lesson | The custodian's new feed arrives with negative quantities, currencies in lower case and dates in two formats; nothing should enter the firm's systems unvalidated. | Pydantic models and parsing, Field constraints and custom validators | 5 | **playable** |
| **A2.5** Closures and functional tools | lesson | Tobias wants to compose screening rules like building blocks, 'quality and cheap but not indebted', without a new function for every combination. | Closures and captured state, Higher-order functions: map, filter, reduce and partial, Pure functions and referential transparency | 4 | **playable** |
| **A2.6** Decorators: adding behaviour without touching the function | lesson | Ingrid asks which analytics ran, with what inputs and how long they took; timing, audit and caching must be added to forty functions without rewriting them. | Decorators, Preserving metadata with functools.wraps, Memoisation with lru_cache | 3 | **playable** |
| **A2.7** Iterators and generators: streaming a decade of prices | lesson | The vendor's ten-year tick file is larger than the memory of the machine under your desk, and loading it whole takes the office network down. | The iterator protocol, Generator functions and yield, Lazy pipelines with generator expressions and itertools | 4 | **playable** |
| **A2.8** Context managers: resources that always close | lesson | A crashed overnight job left the holdings file half-written and locked; the morning load failed and Dev spent two hours finding out why. | The with statement and context managers, Writing context managers with contextlib | 6 | **playable** |
| **A2.9** Memory and the cost of objects | lesson | Changing one client's model portfolio silently changed three others because they shared the same list; Naledi wants to know how that is even possible. | References, mutability and copying, Reference counting and garbage collection, Memory footprint and __slots__ | 5 | **playable** |
| **A2.10** Profiling and optimisation: measure first | lesson | The nightly valuation of 300 client portfolios takes four hours and finishes after the advisers arrive; everyone has a theory about why and nobody has measured it. | Profiling with cProfile and timeit, Algorithmic complexity in practice, Optimising hot paths without losing clarity | 6 | **playable** |
| **A2.11** Concurrency: threads, processes and the GIL | lesson | Ingrid's scenario run uses one of the eight cores on the new workstation while the other seven sit idle. | Threads and the global interpreter lock, Thread pools for I/O-bound work, Process pools for CPU-bound work | 5 | **playable** |
| **A2.12** Asyncio: fetching many sources at once | lesson | The morning data pull calls five vendor services one after another and waits on each; when one is slow, the whole research desk starts late. | Coroutines and the event loop, Concurrent tasks, timeouts and cancellation, Rate limits, retries and back-pressure | 6 | **playable** |
| **A2.B1** The instrument library | boss | Research, portfolio management and risk each value the same holdings with their own code and disagree at month end; Eleanor wants one typed, validated, fast instrument and portfolio library that all three import. | integrates earlier concepts | 17 | **playable** |

#### A3 Python for Data Science

NumPy, pandas and the scientific stack, applied to prices, holdings and fundamentals, with the habit of checking every number.

*Tier 1 (Apprentice) · Stage 1 (Establishing the foundation) · Quantitative Research Laboratory · briefs: guided · requires A1*

**Outcome.** After this module you can take raw price, holdings and fundamentals tables, clean them, reshape them, compute vectorised analytics, chart the result honestly and prove with tests that the numbers are right.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **A3.1** NumPy arrays: prices as vectors | lesson | The screener now needs three years of daily prices for all sixty companies in the research universe, and the list-of-lists that held one row per company has become unusable. | NumPy arrays, dtypes and shapes, Indexing, slicing and boolean masks, Aggregations and the axis argument | 4 | **playable** |
| **A3.2** Vectorisation and broadcasting | lesson | Your loop-based return calculation takes forty seconds on the full universe and Tobias re-runs it every time he changes a threshold. | Vectorised computation instead of loops, Broadcasting rules, Reproducible random numbers with a seeded Generator | 4 | **playable** |
| **A3.3** pandas: Series, DataFrames and the index | lesson | Two price files with different holiday calendars were added column to column and every return after the first public holiday is wrong. | Series and vectorised column operations, DataFrames and selection with loc and iloc, Index alignment and the DatetimeIndex, Reading and writing tables with correct dtypes | 4 | **playable** |
| **A3.4** Data manipulation: filter, group and join | lesson | Eleanor wants exposure by sector and by currency for every client family, which means joining the holdings book to the security master and aggregating correctly. | Boolean filtering and query, Split-apply-combine with groupby, Merging and joining tables, Sorting and ranking | 5 | **playable** |
| **A3.5** Data transformations: reshaping and time | lesson | The vendor delivers prices one row per company per day; the monthly performance report needs one column per company and month-end returns. | Pivot, melt and stack, Resampling and date arithmetic, Rolling and expanding windows, Returns from price tables with shift and pct_change | 5 | **playable** |
| **A3.6** Missing data and cleaning: what an empty cell means | lesson | A suspended share has no prices for three weeks; one analyst filled the gap forwards, another dropped the rows, and their volatility figures for the same portfolio differ by a third. | NaN semantics and patterns of missingness, Fill, drop or flag: imputation choices and their consequences, Type coercion, duplicates and inconsistent labels, Assertions and sanity checks on data | 4 | **playable** |
| **A3.7** Outliers: error or event? | lesson | One price of 10,450 where 104.50 was meant produced a one-day return of 9,900 per cent in a client report; a genuine profit warning the same week produced minus 38 per cent, and the code must tell them apart. | Z-score, IQR and MAD outlier rules, Winsorising and clipping, Median and MAD as robust summaries | 4 | **playable** |
| **A3.8** Testing and debugging data code | lesson | Tobias found a return in last quarter's pack that was computed on unadjusted prices; he now refuses any number that does not come with a test showing it is right. | Unit tests for numerical code, Systematic debugging: tracebacks, minimal cases and breakpoints, Comparing arrays and tables with numpy.testing and pandas.testing | 5 | **playable** |
| **A3.9** Matplotlib: charts an investment committee can read | lesson | Eleanor rejected a performance chart because its truncated axis made a 2 per cent lag look like a collapse; she wants growth of 100 and drawdown on one page, drawn fairly. | Figures, axes and line charts, Honest chart design: scales, baselines and labels, Multi-panel figures | 4 | **playable** |
| **A3.10** Seaborn and Plotly: distributions and interactive views | lesson | Tobias wants to see how valuation multiples are distributed across sectors and to hover over the outliers to read which companies they are. | Distribution and relationship plots with Seaborn, Heatmaps for matrices, Interactive charts with Plotly | 4 | **playable** |
| **A3.11** SciPy: the scientific toolbox | lesson | A family added and withdrew money eleven times this year and asks what return they actually earned; no formula in the spreadsheet can solve for it. | Distributions and summary tests in scipy.stats, Root finding and minimisation with scipy.optimize, Interpolation, Money-weighted return (IRR) for irregular cash flows | 4 | **playable** |
| **A3.12** Polars and efficient computation at scale | lesson | The transaction history for all client accounts no longer fits comfortably in pandas on the office machine and the quarterly fee calculation runs out of memory. | Polars expressions and lazy queries, Memory-efficient dtypes and categoricals, Benchmarking data code fairly | 4 | **playable** |
| **A3.13** Jupyter and reproducible analysis | lesson | Tobias cannot reproduce a chart from last quarter's notebook; the cells were run out of order and the input file has since been overwritten. | Notebooks: execution order and hidden state, Reproducible analysis: seeds, pinned inputs and restart-and-run-all | 5 | **playable** |
| **A3.P1** Screener v1: the pandas rebuild | project | Screener v0 handles sixty companies one loop at a time; research wants the firm's basic stock screener to rank the full universe on any combination of fundamentals, sector-relative, in under a second. | integrates earlier concepts | 11 | **playable** |
| **A3.B1** The data desk audit | boss | Before Eleanor signs the year-end client reports she wants the custodian, vendor and internal figures reconciled: find every discrepancy, explain each one, and deliver corrected returns with tests and a chart pack. | integrates earlier concepts | 16 | **playable** |

#### A4 Software Engineering

The practices that make research code reviewable, testable, deployable and safe to depend on.

*Tier 3 (Quantitative Analyst) · Stage 2 (Quantitative research) · Quantitative Research Laboratory · briefs: specified · requires A2*

**Outcome.** After this module you can take experimental analysis code and turn it into a versioned, tested, logged, documented and reviewed service with a clear architecture, a REST API and an automated delivery pipeline.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **A4.1** Clean code: writing for the next reader | lesson | Tobias's first review of the screener runs to two pages, and most of it is that he cannot tell what the code intends to do. | Naming, small functions and readable control flow, Refactoring safely in small steps, Formatters and linters | 4 | **playable** |
| **A4.2** Git: a history you can trust | lesson | The folder holds screener_final_v3_TOBIAS_fixed.py and four siblings; nobody knows which one produced the list the investment committee approved. | Commits, staging and history, Inspecting and undoing changes, What never belongs in a repository: secrets and client data | 3 | **playable** |
| **A4.3** Unit testing with pytest | lesson | A one-line change to the dividend adjustment altered every total return in the firm and was discovered by a client; changes must be proven safe before they are merged. | pytest test functions and discovery, Test design: arrange, act, assert and edge cases, Fixtures and parametrised tests | 4 | **playable** |
| **A4.4** Debugging: from symptom to cause | lesson | The valuation of one family's portfolio is wrong by exactly one position on some mornings and right on others, and guessing has not found it in a week. | Stepping through code with a debugger, Bisecting a failure to the change that caused it, Turning every bug into a regression test | 5 | M3 |
| **A4.5** Logging: knowing what ran overnight | lesson | The overnight load failed silently on Tuesday and the only evidence is a print statement that scrolled off a terminal nobody was watching. | Structured logging with levels and handlers, What to log: context, correlation ids and never client secrets | 4 | M3 |
| **A4.6** Modular programming and dependency management | lesson | A routine library upgrade on Dev's machine changed a default and the month-end figures moved in the fourth decimal; nobody can say which versions produced last month's report. | Structuring a package: modules, public interfaces and imports, Dependency pinning and lock files, Configuration separate from code | 4 | M3 |
| **A4.7** Branching, pull requests and code review | lesson | You and a new contractor edited the returns module on the same afternoon and the later save erased the earlier fix; Tobias wants every change reviewed before it reaches the shared code. | Branches, merges and conflict resolution, Pull requests as small, reviewable units of change, Giving and receiving code review | 4 | M7 |
| **A4.8** Documentation: docstrings, READMEs and decision records | lesson | Ingrid asks why returns are computed from adjusted closes rather than total-return indices, and the only person who knew the reason has left the firm. | Docstrings and generated reference documentation, Architecture decision records, READMEs and operational runbooks | 3 | M7 |
| **A4.9** SOLID principles and design patterns | lesson | Every new data vendor means editing the screener in six places, and the last change for one vendor broke the feed from another. | The SOLID principles, Strategy and factory patterns, Dependency injection and interfaces, Repository and adapter patterns | 4 | M7 |
| **A4.10** Software architecture: layers and boundaries | lesson | The firm's tools have grown into one tangle where a change to the report layout can break the return calculation; Eleanor wants to know what it would take to make them a platform. | Layers, boundaries and the dependency rule, Domain model versus infrastructure, Architectural trade-offs and when not to abstract | 6 | M7 |
| **A4.11** Integration and end-to-end testing | lesson | Every unit test passed, and the morning report still went out empty because the loader and the report writer disagreed about a column name. | Integration tests with real components, Fakes, stubs and mocks, End-to-end tests and the test pyramid | 5 | M7 |
| **A4.12** Database integration | lesson | The analytics still read CSV files from a shared drive; when two jobs write at once, one of them loses, and the loser is usually the client report. | SQLAlchemy sessions, models and queries, Schema migrations, Unit of work and transaction boundaries | 5 | M7 |
| **A4.13** REST API development | lesson | Naledi's team wants portfolio analytics inside their own spreadsheet and reporting tools without copying your code; the analytics need a stable interface. | REST resources, verbs and status codes, FastAPI endpoints with Pydantic schemas, Validation, error contracts and versioning | 4 | M7 |
| **A4.14** Authentication and asynchronous APIs | lesson | The analytics API will return client holdings, so it must know who is asking and what they may see, and a twenty-second risk run must not block everyone else's request. | Authentication versus authorisation: API keys, OAuth2 and JWT, Async endpoints and background jobs, Rate limiting and idempotency | 5 | M7 |
| **A4.15** CI/CD: every change proven before it ships | lesson | Releases happen when someone remembers to copy files to the shared drive, and twice this quarter the copy was of untested code. | Continuous integration: lint, test and build on every push, Continuous delivery and release gating, Quality gates and coverage that means something | 5 | M7 |
| **A4.B1** From notebook to service | boss | The screener that research depends on is still a notebook on your machine; Eleanor wants it turned into a reviewed, tested, logged and documented service that survives your holiday. | integrates earlier concepts | 18 | M7 |

#### A5 SQL and Data Engineering

Relational thinking, analytical SQL and the pipelines that give the firm one trustworthy source of data.

*Tier 2 (Junior Analyst) · Stage 1 (Establishing the foundation) · Data Engineering Department · briefs: scaffolded · requires A3*

**Outcome.** After this module you can design a normalised, point-in-time research database, answer analytical questions in SQL with joins and window functions, and build an idempotent, quality-checked batch pipeline that loads it.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **A5.1** Relational databases and SQL fundamentals | lesson | The firm's holdings live in fourteen spreadsheets that disagree with each other; Dev wants one place where a question has one answer. | Tables, keys and relationships, SELECT, WHERE and ORDER BY, NULL and three-valued logic | 3 | **playable** |
| **A5.2** Joins | lesson | A join between holdings and prices doubled the reported value of one family's portfolio because a share is listed on two exchanges. | Inner and outer joins, Join cardinality and fan-out, Anti-joins for reconciliation | 5 | **playable** |
| **A5.3** Aggregations | lesson | Eleanor asks for assets under management by adviser, by currency and by asset class before the partners' meeting, and the spreadsheets give three different totals. | GROUP BY and aggregate functions, Filtering groups with HAVING, Conditional aggregation with CASE | 4 | **playable** |
| **A5.4** Subqueries and CTEs | lesson | A family's wealth sits in trusts that own companies that own accounts; Camille needs the total for the whole household, however deep the structure goes. | Scalar, correlated and EXISTS subqueries, Common table expressions for readable queries, Recursive CTEs for hierarchies | 4 | **playable** |
| **A5.5** Window functions | lesson | Tobias wants each company's rank within its sector on every month end and its return since the previous month, straight from the database. | Ranking with ROW_NUMBER, RANK and NTILE, Running totals and moving windows with frames, LAG and LEAD for period-over-period change | 5 | **playable** |
| **A5.6** Database design, normalisation and data modelling | lesson | A ticker change made three years of one company's history vanish from every report, and a restated balance sheet overwrote the figures the analysts actually saw at the time. | Normal forms and update anomalies, Primary keys, foreign keys and constraints, Modelling a security master: identifiers that outlive tickers, Point-in-time records and effective dating | 4 | **playable** |
| **A5.7** Transactions | lesson | The trade loader crashed between debiting cash and crediting the position, and for one morning a client appeared to have lost two million. | ACID transactions and isolation, Idempotent upserts | 3 | **playable** |
| **A5.8** Indexing and query optimisation | lesson | The month-end exposure query now takes eleven minutes and locks the table the advisers use to look up holdings. | B-tree indexes and composite keys, Reading query plans, Writing index-friendly predicates | 4 | **playable** |
| **A5.9** ETL, ELT and batch pipelines | lesson | Re-running the morning load after a failure doubles every position; Dev has learned to delete rows by hand before he tries again. | ETL versus ELT, Pipeline stages: extract, validate, load and publish, Idempotent, restartable batch jobs, Incremental loads and backfills | 6 | **playable** |
| **A5.10** Data quality | lesson | A stale price sat in the database for nine days before a client noticed their statement had not moved; nothing in the pipeline was checking. | Data quality dimensions and automated checks, Reconciling positions against the custodian, Lineage and audit trails | 6 | **playable** |
| **A5.11** Warehouses, lakes and columnar formats | lesson | Ten years of daily prices, filings text and broker PDFs will not all live in one transactional database; Eleanor asks where each should go and what it will cost to query. | Dimensional modelling: facts and dimensions, Lakes, warehouses and lakehouses: choosing a home for data, Columnar storage with Parquet, Apache Arrow and zero-copy interchange | 5 | **playable** |
| **A5.12** dbt concepts: transformations as tested code | lesson | The exposure report is built by nine SQL scripts that must be run in an order only Dev remembers, and none of them is tested. | Models, sources and the dependency graph, Schema tests and documentation as code | 5 | **playable** |
| **A5.P1** The financial data ingestion pipeline | project | The ingestion script from your first weeks now feeds everything; the firm's financial data ingestion must become a restartable, point-in-time, quality-checked pipeline into the research database. | integrates earlier concepts | 14 | **playable** |
| **A5.B1** The firm's first research database | boss | Tobias hands you twelve questions the investment committee asks every quarter; design the schema, load five years of history and answer each one in SQL, correctly as of the date it would have been asked. | integrates earlier concepts | 17 | **playable** |

### Track B: Mathematics and Statistics

#### B1 Linear Algebra

Vectors and matrices as the language of portfolios, covariance and the hidden drivers of returns.

*Tier 2 (Junior Analyst) · Stage 2 (Quantitative research) · Quantitative Research Laboratory · briefs: scaffolded · requires A3*

**Outcome.** After this module you can express portfolio return and risk in matrix form, diagnose and repair an ill-behaved covariance matrix, and decompose a set of return series into principal components you can interpret and defend.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **B1.1** Scalars, vectors and matrices: a portfolio is a vector | lesson | Naledi wants the day's return of all 300 client portfolios from one line of code instead of 300 spreadsheet tabs. | Vectors, norms and the dot product, Matrices as tables of data and as linear maps, Linear combinations and span | 4 | **playable** |
| **B1.2** Matrix operations and multiplication | lesson | Fund holdings must be looked through to the underlying shares: clients hold funds, funds hold companies, and Eleanor wants each family's true company exposure. | Matrix multiplication as composition, Transpose and symmetric matrices, Shape reasoning for matrix products | 4 | **playable** |
| **B1.3** Linear systems, inverses and determinants | lesson | Naledi needs the mix of three funds that hits a target exposure to equities, bonds and cash exactly; one of the candidate mixes produces weights in the thousands of per cent. | Solving linear systems, The inverse and when it does not exist, Determinants as volume scaling, Condition numbers and why not to invert | 4 | **playable** |
| **B1.4** Covariance and correlation matrices | lesson | Ingrid asks how risky the flagship balanced portfolio is as a whole; adding up the volatility of each holding gives an answer everyone agrees is too high. | The covariance matrix of returns, Correlation matrices and standardisation, Quadratic forms: portfolio variance as w'Σw | 5 | **playable** |
| **B1.5** Eigenvalues and eigenvectors | lesson | Forty holdings in the equity sleeve seem to rise and fall together; Ingrid wants to know which single combination of them carries the most risk. | Eigenvalues and eigenvectors, Spectral decomposition of symmetric matrices, Power iteration | 4 | **playable** |
| **B1.6** Positive-definite matrices | lesson | Ingrid's stress correlation matrix, stitched together from pairs with different histories, reports a negative variance for one client's portfolio. | Positive definite and semi-definite matrices, Cholesky factorisation, Repairing a broken correlation matrix | 5 | **playable** |
| **B1.7** Matrix decompositions | lesson | Solving the same exposure system for 300 portfolios one inverse at a time takes minutes and gives slightly different answers on each machine. | LU and QR factorisations, Least squares via QR, Orthogonal projections | 4 | **playable** |
| **B1.8** Singular Value Decomposition | lesson | Two share classes of the same fund sit in the return matrix as nearly identical columns and every regression Tobias runs on it becomes unstable. | The singular value decomposition, Low-rank approximation, Pseudo-inverse and rank deficiency | 5 | **playable** |
| **B1.9** Principal Component Analysis | lesson | Eleanor believes the model portfolios are diversified across forty names; she asks how many genuinely independent bets they really contain. | PCA from the covariance matrix, Explained variance and choosing components, Interpreting components and their instability through time | 5 | **playable** |
| **B1.B1** What really drives the model portfolios | boss | Before the annual allocation review, Naledi and Ingrid want one analysis: repair the firm's covariance estimates, compute each model portfolio's risk, and show how few statistical drivers explain most of it. | integrates earlier concepts | 13 | **playable** |

#### B2 Calculus and Optimisation

Rates of change, accumulation and optimisation, built up to the constrained problems that portfolio construction depends on.

*Tier 2 (Junior Analyst) · Stage 2 (Quantitative research) · Quantitative Research Laboratory · briefs: scaffolded · requires A3*

**Outcome.** After this module you can compute and check sensitivities numerically and analytically, minimise a multivariable function by gradient descent, recognise when a problem is convex, and solve a constrained optimisation problem and interpret its multipliers.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **B2.1** Functions and limits: value as a function of rates | lesson | A client asks whether interest compounded monthly, daily or every second makes any real difference to a ten-year deposit, and Camille wants a picture rather than an opinion. | Functions, domains and graphs, Limits and continuity, Exponentials, logarithms and continuous compounding | 4 | **playable** |
| **B2.2** Derivatives: sensitivity | lesson | Tobias's valuation of a company moves by millions when the discount rate moves by a tenth of a per cent; he wants the sensitivity as a number, not a feeling. | The derivative as a rate of change, Finite differences and step-size error, Differentiation rules | 4 | **playable** |
| **B2.3** The chain rule and Taylor approximation | lesson | Ingrid needs to estimate, in seconds and for every holding, how values change under a rate shock without repricing each one from scratch. | The chain rule, Second derivatives and curvature, Taylor approximation to first and second order | 4 | **playable** |
| **B2.4** Integrals: accumulation | lesson | A trust pays income to its beneficiaries continuously through the year at a rate that changes with markets; Camille needs its present value. | The integral as accumulation, The fundamental theorem of calculus, Numerical integration | 4 | **playable** |
| **B2.5** Partial derivatives and gradients | lesson | Naledi asks which single holding, if increased by a little, would raise the volatility of the balanced portfolio the most. | Partial derivatives, The gradient vector, The Hessian and second-order behaviour, The multivariable chain rule | 5 | **playable** |
| **B2.6** Optimisation: finding the best | lesson | Camille wants the savings rate that gives a client the best chance of funding school fees and retirement together; first someone has to say precisely what 'best' means. | Stationary points and second-order conditions, Local versus global optima, Formulating an objective function from a business goal | 4 | **playable** |
| **B2.7** Gradient descent | lesson | The curve-fitting routine behind Tobias's growth forecasts sometimes returns nonsense and sometimes never finishes; he wants to understand what the optimiser is doing. | Gradient descent, Step size, convergence and divergence, Momentum and stochastic gradients | 5 | **playable** |
| **B2.8** Convexity | lesson | Two runs of the same allocation search from different starting weights returned two different 'optimal' portfolios, and Naledi wants to know which, if either, to believe. | Convex sets and functions, Testing convexity with the second-order condition, Jensen's inequality and volatility drag | 4 | **playable** |
| **B2.9** Constrained optimisation | lesson | A family's mandate says fully invested, no short positions and no more than a tenth in any one holding; Naledi asks what that last rule is costing them. | Lagrange multipliers as shadow prices, Inequality constraints and the KKT conditions, Constrained solvers: SLSQP and bounds | 5 | **playable** |
| **B2.B1** The funding plan | boss | A family wants the cheapest contribution schedule that funds three future commitments under limits on annual contributions; Camille needs the plan, its sensitivity to the assumed return and the price of each constraint. | integrates earlier concepts | 13 | **playable** |

#### B3 Probability

Uncertainty reasoned about precisely, from single events to the limit theorems that justify every estimate the firm reports.

*Tier 2 (Junior Analyst) · Stage 2 (Quantitative research) · Quantitative Research Laboratory · briefs: scaffolded · requires A3*

**Outcome.** After this module you can model an uncertain investment outcome with random variables, compute and simulate expectations, variances and conditional probabilities, update beliefs with Bayes' theorem, and state how much a simulated or sampled estimate can be trusted.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **B3.1** Probability fundamentals: counting outcomes honestly | lesson | A client asks how likely it is that at least one of their five largest holdings cuts its dividend this year, and the advisers' guesses range from 5 to 50 per cent. | Sample spaces, events and the axioms, Complements, unions and inclusion-exclusion, Estimating probabilities by simulation | 4 | **playable** |
| **B3.2** Conditional probability and independence | lesson | Ingrid points out that holdings rarely fall alone: she wants the chance that bonds fall given that equities already have, measured from the firm's own history. | Conditional probability, Independence and how it fails in markets, The law of total probability | 4 | **playable** |
| **B3.3** Bayes' theorem: updating a view | lesson | Tobias's accounting red-flag screen has flagged a company the firm owns; Eleanor asks how likely it is that the accounts are actually misstated, given how rarely that happens. | Bayes' theorem, Base rates and the base-rate fallacy, Odds form and sequential updating | 3 | **playable** |
| **B3.4** Random variables and probability distributions | lesson | The risk report says a loss as large as last March's should occur once in ten thousand years; it has happened three times since the firm was founded. | Discrete and continuous random variables, PMF, PDF, CDF and quantiles, Bernoulli, binomial, Poisson, normal, lognormal and Student t, Fat tails: why returns are not normal | 4 | **playable** |
| **B3.5** Expected values | lesson | A structured product offered to a client pays generously in most scenarios and loses heavily in a few; Camille needs to know what it is worth on average and why that is not the whole answer. | Expected value and linearity, Expectation of a function of a random variable | 4 | **playable** |
| **B3.6** Variance and standard deviation | lesson | Two funds on the buy list have the same average return; one of them has twice the spread of outcomes and a long left tail, and the fact sheet shows neither. | Variance and its properties, Standard deviation and the square-root-of-time rule, Skewness and kurtosis | 5 | **playable** |
| **B3.7** Joint and conditional distributions | lesson | Eleanor asks why adding a volatile holding to a portfolio can make the whole portfolio calmer; the answer has to be shown from the joint behaviour of the two. | Joint and marginal distributions, Conditional distributions and conditional expectation, Covariance and correlation of random variables, Variance of a sum: where diversification comes from | 5 | **playable** |
| **B3.8** The law of large numbers | lesson | Two runs of the same retirement simulation give Camille success rates of 81 and 86 per cent; she asks how many paths are needed before the answer stops moving. | The law of large numbers, Monte Carlo error and its convergence rate, When averages mislead: heavy tails and bets you cannot repeat | 5 | **playable** |
| **B3.9** The Central Limit Theorem | lesson | A fund manager presents three years of monthly outperformance as proof of skill; Tobias wants to know how wide the uncertainty around that average really is. | The Central Limit Theorem, Standard error of the mean, Where the theorem breaks: dependence and infinite variance | 4 | **playable** |
| **B3.B1** The retirement odds | boss | A couple asks Camille the question every client eventually asks: what are the odds our money outlasts us? Build the simulation, report the answer with its error, and explain why the average outcome is the wrong headline. | integrates earlier concepts | 15 | **playable** |

#### B4 Statistics

Inference from limited, noisy investment data: estimating, testing and regressing without fooling yourself.

*Tier 3 (Quantitative Analyst) · Stage 2 (Quantitative research) · Quantitative Research Laboratory · briefs: specified · requires B3*

**Outcome.** After this module you can estimate quantities from samples with honest uncertainty, design and interpret hypothesis tests and regressions, check their assumptions, correct for multiple testing, and use resampling and Bayesian updating where textbook formulas do not apply.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **B4.1** Descriptive statistics: summarising a return history | lesson | The fact sheets for the model portfolios quote 'average return' and 'risk' computed three different ways by three advisers; Eleanor wants one definition and one number. | Location, spread and shape, Quantiles and empirical distributions, Annualising means and volatilities correctly | 4 | **playable** |
| **B4.2** Sampling and inference | lesson | The fund database the firm bought contains only funds that still exist; Tobias notices that the average fund in it has beaten the market, which cannot be true. | Populations, samples and sampling bias, Estimators: bias, variance and consistency, Sampling distributions | 4 | **playable** |
| **B4.3** Confidence intervals | lesson | A manager has outperformed by 2 per cent a year over 36 months; Eleanor asks for the range of true skill that is consistent with that record. | Confidence intervals, Small samples and the t distribution, What a confidence interval does and does not say | 5 | **playable** |
| **B4.4** Hypothesis testing and p-values | lesson | Tobias believes companies that raise their dividend outperform over the following year; he wants the claim tested properly before it goes anywhere near a client portfolio. | Null and alternative hypotheses, P-values and what they are not, Type I and Type II errors, One-sample and two-sample t-tests | 5 | **playable** |
| **B4.5** Statistical power and multiple testing | lesson | Research tested forty screening rules last quarter and two came out 'significant'; Eleanor asks how many would have by chance, and how long a record would be needed to detect a real edge. | Power, effect size and sample size, Multiple comparisons and false discoveries, Statistical versus economic significance | 4 | **playable** |
| **B4.6** Correlation | lesson | A broker note shows a 0.9 correlation between a client's favourite share price and the copper price; both simply went up for ten years. | Pearson and rank correlation, Uncertainty in a correlation estimate, Spurious correlation: trends, outliers and confounders | 4 | **playable** |
| **B4.7** Linear regression | lesson | Naledi wants to know how much of a fund's return is simply the market's return, and how much is left over once that is removed. | Ordinary least squares, Standard errors, t-statistics and R-squared, Residual diagnostics | 5 | **playable** |
| **B4.8** Regression assumptions: multicollinearity and heteroscedasticity | lesson | A regression of fund returns on six market indices gives coefficients that flip sign when one month is added; Tobias wants to know whether the model or the data is at fault. | Multicollinearity and variance inflation, Heteroscedasticity and robust standard errors, Autocorrelated errors and Newey-West, Checking the assumptions behind a test | 5 | **playable** |
| **B4.9** Bootstrap methods | lesson | Ingrid wants a confidence interval for a manager's worst drawdown, a statistic for which no textbook formula exists. | The bootstrap, Block bootstrap for dependent data, Bootstrap confidence intervals | 6 | **playable** |
| **B4.10** Permutation tests | lesson | Tobias's dividend-raiser result relies on a t-test whose assumptions the data plainly violates; he wants a test that assumes almost nothing. | Permutation tests, Exchangeability and what may be shuffled | 5 | **playable** |
| **B4.11** Bayesian statistics | lesson | A new fund has twelve spectacular months and no other history; Eleanor's prior is that most managers have no skill, and she wants both facts combined into one estimate. | Priors, likelihoods and posteriors, Conjugate updating: beta-binomial and normal-normal, Shrinkage: pulling noisy estimates towards a prior, Credible intervals | 5 | **playable** |
| **B4.B1** Skill or luck? The manager review | boss | Eleanor is reviewing the twenty external managers on the buy list and asks one question of each: is there evidence of skill that would survive a sceptic? Deliver the analysis and a recommendation she can defend to clients. | integrates earlier concepts | 15 | **playable** |

#### B5 Advanced Statistical Methods

Likelihood, simulation, dependence and tail modelling for the problems where simple statistics are not enough.

*Tier 4 (Senior Quantitative Engineer) · Stage 4 (Portfolio intelligence) · Quantitative Research Laboratory · briefs: open · requires B1, B2, B4*

**Outcome.** After this module you can fit and compare models by maximum likelihood and Bayesian methods, design efficient Monte Carlo experiments, and model fat tails and joint dependence well enough to defend a tail-risk estimate to the Head of Risk.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **B5.1** Maximum likelihood estimation | lesson | Ingrid wants to know whether a Student t distribution describes the firm's daily returns better than a normal, and by how much, with the evidence. | Likelihood and log-likelihood, Maximum likelihood estimation, Fisher information and standard errors, AIC, BIC and likelihood-ratio tests | 6 | **playable** |
| **B5.2** Monte Carlo methods | lesson | The overnight scenario run needs a million paths to pin down a one-in-a-hundred loss; Ingrid wants the same precision from a tenth of the computation. | Designing a Monte Carlo experiment, Variance reduction: antithetic and control variates, Sampling correlated variables with Cholesky, Importance sampling for rare events | 6 | **playable** |
| **B5.3** Markov chains | lesson | The bond sleeve holds issuers across the rating scale; Ingrid asks what share of them should be expected to default or fall below investment grade within five years. | Markov chains and transition matrices, Stationary distributions, Absorbing states and expected hitting times | 5 | **playable** |
| **B5.4** Bayesian inference | lesson | Estimating skill for each of twenty managers separately gives wild numbers for the ones with short records; Eleanor wants estimates that borrow strength from the group. | Hierarchical models and partial pooling, Posterior predictive checks, Prior sensitivity analysis | 5 | **playable** |
| **B5.5** Markov Chain Monte Carlo | lesson | The manager-skill model has no closed-form posterior; a sampler is required, and Ingrid will not accept its output without proof that it has converged. | The Metropolis-Hastings algorithm, Convergence diagnostics: burn-in, R-hat and effective sample size, Hamiltonian Monte Carlo and probabilistic programming in outline | 8 | **playable** |
| **B5.6** Kernel density estimation | lesson | A histogram of portfolio returns changes its story every time the bin width changes; Camille wants one smooth, defensible picture of the distribution for a client meeting. | Kernel density estimation, Bandwidth selection and the bias-variance trade-off | 4 | **playable** |
| **B5.7** Robust statistics | lesson | Three misprinted days in a new price feed cut the estimated correlation between two holdings from 0.47 to 0.06 and moved every risk figure in the firm. | M-estimators and Huber loss, Robust and shrinkage covariance: Ledoit-Wolf, Breakdown point and influence | 6 | **playable** |
| **B5.8** Extreme value theory | lesson | A client asks what a one-in-fifty-year loss looks like for their portfolio; the firm has only three years of daily data and must extrapolate honestly or not at all. | Block maxima and the generalised extreme value distribution, Peaks over threshold and the generalised Pareto distribution, Tail index estimation and its uncertainty | 6 | **playable** |
| **B5.9** Copulas | lesson | In calm markets the financials and property sleeves look only loosely related; in every crisis they have fallen together, and a single correlation number cannot say both things. | Copulas: separating marginals from dependence, Tail dependence, Simulating from Gaussian and t copulas | 6 | **playable** |
| **B5.10** Survival analysis | lesson | Eleanor wants to know how long listed companies typically survive before delisting, and which characteristics shorten that life, using a database where most companies are still listed and which only begins in 2021. | Survival and hazard functions, Censoring and the Kaplan-Meier estimator, Proportional hazards regression | 4 | **playable** |
| **B5.B1** The tail model | boss | Ingrid needs a joint tail model for the equity book's five sector sleeves that she can defend to the partners: choose the marginals, the dependence structure and the simulation design, quantify the uncertainty, and state plainly what the model cannot know. | integrates earlier concepts | 18 | **playable** |

### Track C: Financial Markets and Quantitative Finance

#### C1 Financial Markets

How the instruments in a private client's portfolio work, trade and cost money, implemented in plain Python.

*Tier 1 (Apprentice) · Stage 1 (Establishing the foundation) · Financial Markets Room · briefs: guided · requires A1*

**Outcome.** After this module you can explain how each major asset class generates return and risk, compute total, currency-adjusted and fee-adjusted returns, and estimate what it costs to trade a position, in code.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **C1.1** Equity markets: what a share is | lesson | A client's statement shows a holding 'down 50 per cent overnight'; the company split its shares two for one and the report has no idea. | Shares, ownership and market capitalisation, Price return versus total return, Splits, dividends and adjusted prices, Market indices and weighting schemes | 4 | **playable** |
| **C1.2** Market participants and exchanges | lesson | Dev's cash forecast was wrong on Monday because a sale agreed on Thursday had not yet settled; he asks you to model who holds what, and when, between trade and settlement. | Buy side, sell side, custodians and regulators, Primary and secondary markets, clearing and settlement, Order types: market, limit and stop | 4 | **playable** |
| **C1.3** Market microstructure: liquidity and the cost of trading | lesson | Eleanor needs to sell a family's large holding in a thinly traded company; she asks what the sale will really fetch if it is pushed through the order book in a day. | The limit order book, Bid-ask spreads and the mid price, Liquidity: depth, volume and market impact, Explicit and implicit trading costs | 5 | **playable** |
| **C1.4** Money markets and the time value of money | lesson | A client is holding eight million in cash for a property purchase in five months; Camille asks which of three money-market quotes actually pays the most. | Time value of money and discounting, Simple interest, discount yields and day-count conventions, Treasury bills, deposits and commercial paper | 4 | **playable** |
| **C1.5** Fixed income: government and corporate bonds | lesson | A cautious family was told their government bond fund was 'safe' and it fell 12 per cent in a year of rising rates; Eleanor wants every adviser able to explain why. | Coupons, par, maturity and yield, Why bond prices fall when yields rise, Credit ratings, spreads and default risk | 5 | **playable** |
| **C1.6** Foreign exchange | lesson | A Johannesburg family's dollar portfolio rose 8 per cent this year, yet their rand statement shows a loss; both numbers are correct and the client wants to understand how. | Currency pairs, quotes and cross rates, Local versus base-currency returns, Why some clients hedge currency exposure | 4 | **playable** |
| **C1.7** Funds: ETFs and mutual funds | lesson | Two funds tracking the same index sit on the buy list, one charging 0.1 per cent and one 0.9; Camille asks what the difference costs a client over thirty years. | Net asset value, units and fund structures, Expense ratios and the compounding cost of fees, ETF creation, redemption and premiums to NAV, Tracking difference and tracking error | 4 | **playable** |
| **C1.8** Commodities and derivatives: a first look | lesson | A client bought an oil fund expecting it to follow the oil price; oil rose 20 per cent and the fund fell, and the reason is in how futures are rolled. | Commodities: spot prices, storage and roll, Forwards, futures and options as payoffs, Leverage and margin | 4 | **playable** |
| **C1.9** Alternative investments | lesson | A family's private equity commitment reports a smooth 14 per cent a year with almost no volatility; Eleanor suspects the smoothness is an artefact of how it is priced. | Private equity, hedge funds and real assets in a family portfolio, Illiquidity, lock-ups and stale pricing, Capital calls, distributions and multiples | 5 | **playable** |
| **C1.B1** The new client briefing book | boss | A new family arrives with shares, bonds, funds, cash and a private holding across four currencies; Eleanor wants their true base-currency value, total return, annual fee drag and the cost of liquidating within a week, before the first meeting. | integrates earlier concepts | 17 | **playable** |

#### C2 Financial Statements and Fundamental Analysis

Reading, checking and analysing company accounts the way the firm's analysts do, with pandas doing the arithmetic.

*Tier 2 (Junior Analyst) · Stage 1 (Establishing the foundation) · Investment Research Department · briefs: scaffolded · requires C1, A3*

**Outcome.** After this module you can load a company's three financial statements, verify that they articulate, compute and interpret profitability, leverage, per-share and valuation ratios, flag earnings-quality concerns and build a simple driver-based forecast.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **C2.1** The income statement | lesson | Tobias hands you five years of a retailer's accounts and asks one question: is this business becoming more or less profitable as it grows? | Reading an income statement, Gross, operating and net margins, Growth rates and CAGR across reporting periods, EBITDA: use and abuse | 4 | **playable** |
| **C2.2** The balance sheet | lesson | A company on the buy list looks cheap on earnings; Tobias wants to know how much debt stands in front of the shareholders before he believes it. | Assets, liabilities and equity, Working capital, Net debt, Leverage and interest-coverage ratios | 4 | **playable** |
| **C2.3** The cash flow statement and free cash flow | lesson | A software company reports record profits and is running out of cash; Tobias wants the reconciliation between the two laid out line by line. | Operating, investing and financing cash flows, Accrual accounting versus cash, Free cash flow to the firm and to equity | 5 | **playable** |
| **C2.4** Returns on capital | lesson | Two banks report the same return on equity; Eleanor suspects one of them earns it through leverage rather than a better business and wants it shown. | Return on equity and the DuPont decomposition, Return on invested capital, Reinvestment and capital allocation | 5 | **playable** |
| **C2.5** Per-share measures | lesson | Income-seeking families hold a company for its 7 per cent dividend yield; Camille asks whether the dividend is covered by cash or is being paid out of borrowing. | Basic and diluted earnings per share, Dividend yield, payout ratio and cover, Buybacks and the share count | 5 | **playable** |
| **C2.6** Valuation multiples | lesson | The screener ranks a loss-making miner as the cheapest company in the universe because its P/E is negative; Tobias wants multiples that mean what they say. | P/E: trailing, forward and what it implies, P/B and its link to return on equity, Enterprise value and EV/EBITDA, Negative earnings, cyclicality and other multiple traps | 7 | **playable** |
| **C2.7** Financial statement analysis | lesson | Tobias covers forty companies and cannot read every filing each quarter; he wants the three that changed most relative to their own history and their peers. | Common-size and trend analysis, Peer and sector-relative comparison, Reporting lags and restatements: what was known when | 6 | **playable** |
| **C2.8** Earnings quality | lesson | A holding has beaten earnings forecasts by exactly one cent for nine quarters while its receivables grow twice as fast as its sales; Eleanor does not believe in that kind of luck. | Accrual ratios and cash conversion, Accounting red flags: receivables, inventory and capitalised costs, Normalising for one-off items | 5 | **playable** |
| **C2.9** Financial statement forecasting | lesson | Tobias's forecasts live in a spreadsheet where the balance sheet stops balancing in year three; he wants a model that is linked, tested and honest about how wrong forecasts usually are. | Driver-based forecasting, Linking the three statements in a forecast, Forecast error and base rates of growth | 6 | **playable** |
| **C2.P1** Company financial analysis tool | project | Research wants one command that turns any company's raw statements into the firm's standard analysis pack: checked figures, ratios, peer comparison, quality flags and charts. | integrates earlier concepts | 15 | **playable** |
| **C2.B1** The Brightwater dossier | boss | Brightwater Software looks like the best company in its sector on every headline ratio; Tobias hands over its raw filings and asks you to find out what the headlines are hiding before the committee meets. | integrates earlier concepts | 14 | **playable** |

#### C3 Valuation

Estimating what a business is worth, and being honest about the width of the answer.

*Tier 2 (Junior Analyst) · Stage 1 (Establishing the foundation) · Investment Research Department · briefs: scaffolded · requires C2*

**Outcome.** After this module you can build a discounted cash flow and a comparables valuation from a company's statements, bridge enterprise value to value per share, and present the result as a range with its key sensitivities rather than a single number.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **C3.1** Discounting and the dividend discount model | lesson | A family holds a utility purely for its dividend; Camille asks what that stream of dividends is worth today and how much of the price depends on the assumed growth rate. | Present value of a cash-flow stream, The Gordon growth model, Multi-stage dividend models | 4 | **playable** |
| **C3.2** Cost of equity and cost of debt | lesson | Two analysts value the same South African retailer, one in rand and one in dollars, with the same discount rate; Tobias wants to know which of them is wrong. | Cost of equity: risk-free rate, beta and the equity risk premium, Cost of debt and the tax shield, Currency and country risk in discount rates | 4 | **playable** |
| **C3.3** Weighted Average Cost of Capital | lesson | Tobias's team uses 'about 9 per cent' as the discount rate for every company; he suspects that habit is costing the firm good ideas and flattering bad ones. | The weighted average cost of capital, Market-value weights and target capital structure, Circularity and matching cash flows to discount rates | 5 | **playable** |
| **C3.4** Free cash flow valuation: the DCF | lesson | The investment committee is considering a logistics company; Eleanor wants its value built up from the cash it will generate, with every assumption visible. | Discounting free cash flow to the firm, Free cash flow to equity valuation, Building the explicit forecast period | 6 | **playable** |
| **C3.5** Terminal value | lesson | In the logistics valuation, 82 per cent of the value comes from the years after the forecast ends; Eleanor asks whether the model is a valuation or a guess about the distant future. | Perpetuity-growth terminal value, Exit-multiple terminal value, Sanity checks: implied growth, returns and the share of value in the terminal | 7 | **playable** |
| **C3.6** From enterprise value to equity value | lesson | The DCF says the business is worth 4.2 billion, the shares trade as if it were worth 3.1 billion, and the gap turns out to be debt, leases and a pile of management options. | The bridge from enterprise value to equity value per share, Options, convertibles and the diluted share count, Non-operating assets, minorities and leases | 6 | **playable** |
| **C3.7** Comparable company analysis | lesson | A broker says the logistics company is cheap because it trades below 'peers' that turn out to include an airline and a software firm; Tobias wants a peer set he can defend. | Selecting genuinely comparable peers, Relative valuation with multiples, What justifies a multiple: growth, returns and risk | 7 | **playable** |
| **C3.8** Sensitivity and scenario analysis | lesson | Eleanor never asks what a company is worth; she asks what has to be true for the investment to lose money. | One-way and two-way sensitivity tables, Coherent bull, base and bear scenarios, Ranking the drivers of value | 5 | **playable** |
| **C3.9** Valuation uncertainty | lesson | A research note states a fair value of 147.32 per share; Eleanor asks how a figure built on five guessed inputs can be known to the cent. | Simulating a distribution of values, Ranges, margin of safety and the reverse DCF, False precision and reporting a valuation honestly | 7 | **playable** |
| **C3.B1** The Harrow valuation memo | boss | Tobias is presenting a new idea to the investment committee on Thursday and wants your valuation beside his: cash-flow based, cross-checked against peers, stated as a range, with the three assumptions most likely to be wrong. | integrates earlier concepts | 19 | **playable** |

#### C4 Portfolio Theory

Measuring return and risk at the portfolio level, and separating market exposure, factor tilts and genuine skill.

*Tier 3 (Quantitative Analyst) · Stage 2 (Quantitative research) · Portfolio Management Department · briefs: specified · requires C1, B1, B4*

**Outcome.** After this module you can compute portfolio return and risk correctly across cash flows and currencies, build an efficient frontier, evaluate risk-adjusted performance with its uncertainty, and attribute a portfolio's return to market beta, factor exposures and residual alpha.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **C4.1** Returns done properly | lesson | A fund advertises an average annual return of 10 per cent, yet a client who held it for five years earned 7; Naledi wants the difference explained and the firm's own reporting made unambiguous. | Log returns and time-additivity, Arithmetic versus geometric mean and volatility drag, Time-weighted return across cash flows | 7 | **playable** |
| **C4.2** Portfolio weights and portfolio returns | lesson | The balanced portfolio returned 6.1 per cent last year; Naledi asks which holdings earned it and why the contributions in the client report do not add up to the total. | Portfolio return as a weighted sum, Weight drift and rebalancing assumptions, Return contribution by holding | 5 | **playable** |
| **C4.3** Covariance, correlation and portfolio variance | lesson | Ingrid's risk figure for the same portfolio is 9 per cent using three years of data and 14 per cent using ten; Naledi asks which to put in front of clients. | Portfolio variance from weights and covariance, Estimating covariance: window length and sampling frequency, Correlations change, especially in crises | 5 | **playable** |
| **C4.4** Diversification | lesson | A family holds 45 shares and believes it is diversified; 30 of them are banks and miners listed on one exchange. | Diversification and its limits, Systematic versus idiosyncratic risk, Effective number of holdings and of bets | 6 | **playable** |
| **C4.5** Modern Portfolio Theory and the efficient frontier | lesson | Naledi wants to see where each of the firm's five model portfolios sits relative to the best achievable trade-off between risk and return, and how far that line moves when the inputs are nudged. | The mean-variance framework, The efficient frontier, The risk-free asset and the capital market line, Estimation error: why optimised portfolios disappoint | 6 | **playable** |
| **C4.6** Risk-adjusted performance | lesson | Two external managers are competing for a mandate; one has the higher return, the other the smoother ride, and Eleanor wants a comparison that accounts for luck. | The Sharpe ratio and its standard error, Downside deviation and the Sortino ratio, The Treynor ratio, Tracking error and the information ratio | 6 | **playable** |
| **C4.7** The Capital Asset Pricing Model, alpha and beta | lesson | A manager claims 4 per cent of outperformance; Naledi suspects the fund simply carries more market risk than its benchmark and wants the claim tested. | The Capital Asset Pricing Model, The security market line, Estimating beta by regression, Alpha and its statistical uncertainty | 6 | **playable** |
| **C4.8** Factor investing and the Fama-French models | lesson | A second fund's alpha, 5.8 per cent a year, survives the market adjustment; Tobias asks whether it survives once you notice the fund only ever buys small, cheap companies. | Factor models of returns, The Fama-French three- and five-factor models, Constructing long-short factor portfolios, Size and value premia: evidence and decay | 7 | **playable** |
| **C4.9** Momentum, quality and low volatility | lesson | Eleanor's philosophy is to own high-quality businesses; she wants to know whether 'quality' is a measurable tilt in the portfolios, what it has paid, and when it has hurt. | The momentum factor, The quality factor, The low-volatility anomaly, Factor cyclicality, crowding and crashes | 5 | **playable** |
| **C4.P1** Return analysis and portfolio analytics | project | Naledi's team rebuilds the same performance and risk numbers by hand each quarter; the firm needs a tested return-analysis and portfolio-analytics library that every report draws from. | integrates earlier concepts | 14 | **playable** |
| **C4.P2** Factor analysis report | project | The investment committee wants a standing factor analysis of every model portfolio, equity strategy and external fund: what each is exposed to, how stable that exposure is and what is left unexplained. | integrates earlier concepts | 11 | **playable** |
| **C4.B1** The model portfolio review | boss | The flagship balanced portfolio has beaten its benchmark in the three years since it launched and Naledi must explain why to the partners: was it market exposure, a factor tilt or skill? Deliver the decomposition and state how confident anyone can be. | integrates earlier concepts | 16 | **playable** |

#### C5 Portfolio Optimisation

Constructing portfolios under real mandates, costs and uncertainty, and knowing when the optimiser is fitting noise.

*Tier 4 (Senior Quantitative Engineer) · Stage 4 (Portfolio intelligence) · Portfolio Management Department · briefs: open · requires C4, B2*

**Outcome.** After this module you can formulate and solve constrained portfolio problems with SciPy, incorporate views, costs, turnover and tax, make the result robust to estimation error, and defend the construction method you chose for a specific family mandate.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **C5.1** Mean-variance optimisation | lesson | Naledi has drawn the efficient frontier; now she wants the actual weights for a client who will accept 8 per cent volatility and no more. | Formulating mean-variance optimisation, Quadratic programmes and their solvers, The risk-aversion parameter and the frontier | 8 | **playable** |
| **C5.2** Minimum variance and maximum Sharpe portfolios | lesson | The 'optimal' portfolio puts 27 per cent in the index fund; assume Halberd earns 1.6 points more, well inside the uncertainty of its measured alpha, and the index fund drops to zero, and Naledi cannot take either answer to a client. | The minimum variance portfolio, The maximum Sharpe (tangency) portfolio, Sensitivity of optimal weights to their inputs | 5 | **playable** |
| **C5.3** Equal weighting and risk parity | lesson | A 60/40 portfolio takes 106 per cent of its risk from equities, because its bonds hedge; Ingrid asks what a portfolio would look like if each asset class carried an equal share of the risk instead of the capital. | Equal weighting as a robust benchmark, Marginal and total risk contributions, Risk parity, Hierarchical risk parity | 6 | **playable** |
| **C5.4** Position, sector and factor constraints | lesson | A foundation's mandate forbids fossil fuels, caps any company at 15 per cent and any sector at a quarter of the portfolio, and requires a beta between 0.95 and 1.05; the first optimisation run reports that no such portfolio exists. | Position limits as bounds, Sector and factor exposure limits as linear constraints, Translating a client mandate into constraints, Infeasible problems and binding constraints | 5 | **playable** |
| **C5.5** Black-Litterman | lesson | Eleanor has strong fundamental views on six companies and none on the other fifty-four; she wants those views to tilt the portfolio in proportion to her conviction, not to flip it. | Reverse optimisation: equilibrium implied returns, Blending views with the Black-Litterman model, Expressing views and their confidence | 5 | **playable** |
| **C5.6** Robust optimisation | lesson | Every quarter the optimiser recommends replacing more than a quarter of the portfolio because the estimates moved a little; Naledi wants weights that are still sensible if the inputs are wrong. | Shrinking expected returns and covariances, Resampled efficiency, Uncertainty sets and worst-case optimisation | 10 | **playable** |
| **C5.7** Transaction costs and turnover | lesson | Moving a family to the new target would realise a large capital gain: tax and spreads would cost about as much as a year of the improvement is worth, and the optimiser has to know that. | Cost-aware objectives, Turnover constraints, Tax-aware trading for private clients | 6 | **playable** |
| **C5.8** Rebalancing | lesson | Advisers rebalance client portfolios whenever they remember to; Naledi wants a firm-wide policy and evidence for how often and how far portfolios should be allowed to drift. | Calendar versus threshold rebalancing, No-trade regions, Simulating rebalancing policies net of costs | 5 | **playable** |
| **C5.9** Position sizing and the Kelly criterion | lesson | Tobias is certain about a new idea and wants it to be 15 per cent of the portfolio; Eleanor asks what size maximises long-run growth if he is right only as often as he has been in the past. | The Kelly criterion, Fractional Kelly and estimation risk, Conviction-based position sizing rules | 6 | **playable** |
| **C5.10** Multi-objective optimisation | lesson | A family wants growth for the grandchildren's trust, income for the parents, low tax and no drawdown worse than 15 per cent; Camille needs to show them which of those they must trade against each other. | Pareto fronts and trade-offs, Scalarising competing objectives, Goals-based allocation for families | 5 | **playable** |
| **C5.P1** The rebalancing engine | project | Seventy-two client accounts drift every day; the firm's rebalancing engine must propose, for each, the trades that restore the mandate at the lowest cost and tax, and explain every one. | integrates earlier concepts | 12 | **playable** |
| **C5.P2** The portfolio attribution system | project | Clients ask why they beat or lagged the benchmark and advisers answer with anecdotes; the firm's attribution system must split every result into allocation, selection, currency and factor effects that reconcile to the total. | Brinson allocation, selection and interaction attribution | 8 | **playable** |
| **C5.B1** The mandate | boss | A new family arrives with a legacy portfolio, embedded gains, an ethical exclusion list and Eleanor's views on eight holdings; Naledi asks you to choose the construction method, build the target portfolio and the path to it, and defend both to the committee. | integrates earlier concepts | 23 | **playable** |

#### C6 Risk Management

Measuring what a portfolio can lose, where the risk comes from, and how it behaves when markets break.

*Tier 3 (Quantitative Analyst) · Stage 2 (Quantitative research) · Risk Management Department · briefs: specified · requires C4, B4*

**Outcome.** After this module you can estimate volatility, VaR and Expected Shortfall by three methods and backtest them, decompose risk by holding and factor, measure concentration, liquidity, currency, rate and credit exposure, and run stress tests that the Head of Risk can present to clients.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **C6.1** Volatility | lesson | Two weeks into the most violent market of the year, Ingrid's volatility figure for the equity sleeve still said 15 per cent because it averaged every day since 2023; she wants an estimate that reacts. | Estimating volatility: windows and frequency, Exponentially weighted volatility, Volatility clustering | 5 | **playable** |
| **C6.2** Maximum drawdown | lesson | Clients do not experience volatility, they experience being down 18 per cent for 21 months; Camille wants every portfolio's worst historical fall and how long recovery took. | Maximum drawdown and time under water, The distribution of drawdowns a strategy should expect | 5 | **playable** |
| **C6.3** Historical and parametric VaR | lesson | A partner asks Ingrid for one number: how much could the firm's largest client lose in a bad month? She wants it computed two ways and the disagreement explained. | Value at Risk: definition, confidence and horizon, Historical simulation VaR, Parametric (variance-covariance) VaR, Scaling VaR across horizons and what that assumes | 7 | **playable** |
| **C6.4** Monte Carlo VaR | lesson | One family's portfolio includes a structured note whose payoff no formula in the risk system handles; Ingrid needs its risk simulated alongside everything else. | Monte Carlo VaR, Choosing distributions and dependence for simulation | 5 | **playable** |
| **C6.5** Expected Shortfall and tail risk | lesson | Replayed through a market that turned, the monthly VaR model said losses beyond 6 per cent should happen one month in twenty; it happened four times in twelve, and nobody had asked how bad those months were. | Expected Shortfall (Conditional VaR), Coherent risk measures and where VaR fails, Backtesting VaR with exceedance tests | 6 | **playable** |
| **C6.6** Factor exposure and risk attribution | lesson | Ingrid can say the Reyes-Montoya family's risk is 12 per cent a year; Naledi asks which holdings it comes from and how much of it is one big bet on the market. | Factor risk models, Decomposing risk by holding and by factor, Marginal and component contribution to risk | 5 | **playable** |
| **C6.7** Concentration and liquidity risk | lesson | A founder's family has 60 per cent of its wealth in the listed company that bears its name, and the standard risk report treats it like any other holding. | Concentration measures: Herfindahl index and top-N share, Days to liquidate and liquidity-adjusted risk, Concentrated single-stock wealth | 7 | **playable** |
| **C6.8** Currency, interest rate and credit risk | lesson | A London family spends in sterling, holds dollar equities and rand property bonds; Ingrid wants to show how much of their risk has nothing to do with the assets they chose. | Currency exposure: hedged versus unhedged risk, Interest rate sensitivity of a portfolio, Credit exposure, spread risk and expected loss | 5 | **playable** |
| **C6.9** Stress testing and scenario analysis | lesson | A client asks what would happen to their portfolio in another 2008, and what combination of events it would take to lose a third of it; statistical risk numbers answer neither. | Replaying historical crises, Designing hypothetical scenarios and factor shocks, Portfolio sensitivities to market moves, Reverse stress testing | 7 | **playable** |
| **C6.P1** The risk dashboard | project | Ingrid assembles the weekly risk pack from five spreadsheets; the firm's risk dashboard must compute, check and present the same view for every client portfolio from one tested code base. | integrates earlier concepts | 15 | **playable** |
| **C6.B1** The Solberg review | boss | Ingrid presents the quarterly risk review of a multi-asset, multi-currency family portfolio to the partners; she wants every figure computed under calm, stressed and crisis conditions, the model's past failures shown, and a recommendation. | integrates earlier concepts | 18 | **playable** |

#### C7 Fixed Income and Derivatives

Pricing bonds and options from first principles and using them to manage the risks private clients actually carry.

*Tier 3 (Quantitative Analyst) · Stage 4 (Portfolio intelligence) · Financial Markets Room · briefs: specified · requires C1, B2, B3*

**Outcome.** After this module you can price bonds and vanilla options, compute yields, duration, convexity and Greeks numerically and analytically, build a zero curve, extract implied volatility, and design and cost a hedge for a rate or equity exposure.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **C7.1** Bond pricing and yield to maturity | lesson | The custodian's bond valuations and the firm's own differ by small amounts on every position; nobody can say whose price is right without rebuilding it from the cash flows. | Pricing a bond as discounted cash flows, Yield to maturity by root finding, Accrued interest, clean and dirty prices | 6 | **playable** |
| **C7.2** Duration, convexity and interest rate sensitivity | lesson | A retired couple's bond ladder lost 9 per cent when rates rose; Camille wants to tell each bond-holding family in advance what a one-point rise would cost them. | Macaulay duration, Modified duration and DV01, Convexity, Duration-convexity approximation of price change | 5 | **playable** |
| **C7.3** Yield curves | lesson | Two bonds with the same duration reacted very differently when the curve steepened; a single 'rates up one point' scenario had hidden where on the curve each family is exposed. | Spot, par and forward rates, Bootstrapping a zero curve, Curve shapes and what moves them, Key-rate durations | 7 | **playable** |
| **C7.4** Credit spreads | lesson | An adviser proposes a corporate bond yielding 3 points more than the government equivalent; Eleanor asks what chance of default that extra yield is paying for. | Credit spreads over the risk-free curve, Spread-implied default probability and recovery, Spread duration | 5 | **playable** |
| **C7.5** Forwards and futures | lesson | A family will receive a large dollar inheritance in six months and spends in rand; Camille asks what rate they can lock in today and why it is not today's exchange rate. | No-arbitrage forward pricing and cost of carry, Futures, margining and basis, Currency forwards and covered interest parity | 5 | **playable** |
| **C7.6** Options: calls, puts and payoffs | lesson | A founder cannot sell her shares for two years but wants to limit how much she could lose; an investment bank has offered a collar and Eleanor wants its payoff understood before anyone signs. | Option payoffs and profit diagrams, Put-call parity, Protective puts, covered calls and collars | 5 | **playable** |
| **C7.7** Black-Scholes | lesson | The bank's quote for the collar is a single price with no explanation; Eleanor wants an independent estimate of what each leg should cost. | Risk-neutral valuation, The Black-Scholes formula and its assumptions, Pricing by simulation and by binomial tree | 8 | **playable** |
| **C7.8** Option Greeks | lesson | The collar is in place and the share has rallied 20 per cent; the founder asks why her protected position gained so much less than the share did. | Delta and gamma, Vega, theta and rho, Greeks by finite differences | 5 | **playable** |
| **C7.9** Implied volatility | lesson | Protection that cost 3 per cent of the position last year is quoted at 6 per cent today; Eleanor asks what the market now believes that it did not believe then. | Implied volatility by root finding, The volatility smile and what it says about Black-Scholes | 6 | **playable** |
| **C7.10** Hedging | lesson | A family asks to have 'all the risk hedged'; Eleanor wants them shown what each hedge removes, what it costs every year and what return is left. | Delta hedging and hedging error, Hedging interest rate risk with duration, The cost of protection and when not to hedge | 8 | **playable** |
| **C7.P1** Rates and options module for the risk engine | project | The firm's risk engine treats every bond as a share and ignores options altogether; Ingrid needs instruments priced and shocked properly so that fixed income and hedged positions show their true risk. | integrates earlier concepts | 16 | **playable** |
| **C7.B1** The concentrated founder | boss | A founder's family holds one large share position, a bond ladder funding fixed school and care costs, and income in two currencies; design, price and stress the hedges, and tell Eleanor which of them are worth paying for. | integrates earlier concepts | 16 | **playable** |

#### C8 Quantitative Research

The discipline of turning an investment idea into evidence, and of not being fooled by a backtest.

*Tier 4 (Senior Quantitative Engineer) · Stage 2 (Quantitative research) · Quantitative Research Laboratory · briefs: open · requires C4, B4, A5*

**Outcome.** After this module you can take an investment hypothesis from economic rationale to a point-in-time dataset, a constructed and evaluated signal, and a cost-aware walk-forward backtest, and write a research report that states honestly how likely the result is to be noise.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **C8.1** Hypothesis development: research before data | lesson | Tobias arrives with an idea, 'companies whose founders still run them outperform', and wants it tested by Friday; Eleanor insists the test is written down before any data is opened. | Economic rationale before the backtest, Writing the test down before running it, Where alpha could come from: risk, behaviour and structure | 5 | **playable** |
| **C8.2** Building a research dataset: survivorship and look-ahead bias | lesson | The first test of Tobias's idea shows spectacular results; the dataset contains only companies that exist today and uses annual results on the date of the year end, months before anyone could read them. | Survivorship bias, Look-ahead bias, Point-in-time universes and reporting lags | 6 | **playable** |
| **C8.3** Signal development and cross-sectional analysis | lesson | A raw measure of founder ownership mostly identifies small technology companies; Tobias wants a score that compares like with like on each date. | Constructing a signal: from raw measure to tradable score, Cross-sectional ranks, z-scores and neutralisation, Quantile portfolio sorts | 6 | **playable** |
| **C8.4** Signal evaluation and factor research | lesson | The founder signal seems to predict returns; Eleanor asks whether it is anything more than the quality and size tilts the firm already knows it has. | Information coefficient and its stability, Signal decay and turnover, Fama-MacBeth cross-sectional regressions, Is it new? Spanning tests against known factors | 7 | **playable** |
| **C8.5** Time-series analysis | lesson | A colleague regresses one price series on another, reports an R-squared of 0.95 and proposes a trade; Tobias asks you to explain to the room why that number means nothing. | Autocorrelation in returns and signals, Stationarity and why prices are not, Rolling estimation without peeking | 5 | **playable** |
| **C8.6** Backtesting | lesson | Naledi wants to know what a portfolio that had followed the founder signal would actually have earned; that means simulating every decision using only what was known on the day. | Anatomy of an event-ordered backtest, Signal date, trade date and execution lag, Reading a backtest: return, risk, drawdown and turnover | 7 | **playable** |
| **C8.7** Transaction costs and slippage | lesson | A value-and-reversal portfolio built on what C8.4 found beats its benchmark by 4 per cent a year before costs and replaces three fifths of itself every month, in smaller companies; Naledi asks what is left after trading. | Modelling spread, commission and market impact, Slippage and capacity, Net-of-cost performance and break-even turnover | 6 | **playable** |
| **C8.8** Momentum and mean reversion strategies | lesson | Eleanor distrusts momentum on principle; Naledi wants the evidence laid out on both of the firm's markets, which disagree, including when a momentum portfolio is most exposed to a crash. | Time-series versus cross-sectional momentum, Mean reversion and half-life, Momentum crashes | 5 | **playable** |
| **C8.9** Statistical arbitrage | lesson | A dual-listed company trades at a persistent discount in one market; an adviser calls it free money and Eleanor wants to know what could go wrong before it converges. | Pairs and cointegration, Trading a spread: entry, exit and stop rules, Limits to arbitrage: why spreads can widen first | 5 | **playable** |
| **C8.10** Market regime identification | lesson | By the hindsight labels the firm's index made all of its money in bull and calm markets and gave much of it back in two bear spells and two bouts of high volatility; Ingrid asks whether the firm could have known which kind of market it was in at the time. | Volatility and trend regime indicators, Regime-conditional performance, Regimes are obvious only in hindsight | 7 | **playable** |
| **C8.11** Walk-forward validation, data snooping and overfitting | lesson | After thirty variations the founder strategy shows a Sharpe ratio of 1.4; Eleanor asks what Sharpe ratio thirty random strategies would have produced by luck. | Walk-forward validation, Data snooping and the multiple-testing haircut, Backtest overfitting and the deflated Sharpe ratio, Holding out data you look at only once | 8 | **playable** |
| **C8.P1** The investment committee's factor model | project | The investment committee wants a factor-based stock selection model to support its fundamental process: design the methodology, build the data, engineer the signals, validate without look-ahead bias and write the research report. | integrates earlier concepts | 16 | **playable** |
| **C8.B1** The backtest that was too good | boss | A vendor is selling Eleanor a strategy with a backtested Sharpe ratio of 3 and has supplied its code and data; find everything that is wrong with it, rebuild it honestly and report what, if anything, survives. | integrates earlier concepts | 17 | **playable** |

### Track D: Machine Learning

#### D1 ML Fundamentals

What it means for a model to learn, how to tell whether it has, and the ways evaluation quietly goes wrong.

*Tier 3 (Quantitative Analyst) · Stage 3 (Machine learning) · Quantitative Research Laboratory · briefs: specified · requires A3, B1, B4*

**Outcome.** After this module you can frame a business question as a learning problem, build a leakage-free pipeline, estimate out-of-sample performance with its uncertainty, tune and select features inside cross-validation, and find the leak in someone else's model.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **D1.1** The learning problem | lesson | Eleanor has read that competitors 'use machine learning' and asks what, concretely, it could do for a fundamental firm; four requests from four departments need sorting into problems a model can and cannot address. | Supervised, unsupervised, semi-supervised and reinforcement learning, Framing a business question as a learning problem, Naive baselines first | 4 | **playable** |
| **D1.2** Training, testing and generalisation | lesson | A model that predicts which companies will cut their dividend scores 97 per cent on the data it was built from; Tobias asks what it would have scored on companies it had never seen. | Train, validation and test sets, Generalisation error, Loss functions and evaluation metrics, The scikit-learn estimator interface | 5 | **playable** |
| **D1.3** The bias-variance tradeoff | lesson | Making the dividend model more complex keeps improving its training score while its test score gets worse; Tobias wants to see where it stopped learning and started memorising. | The bias-variance decomposition, Overfitting and underfitting, Learning and validation curves | 5 | **playable** |
| **D1.4** Data leakage | lesson | The dividend model's best feature turns out to be a field the vendor fills in after a cut is announced; the model had learned to read the answer. | Target leakage, Train-test contamination through preprocessing, Temporal leakage: features from the future, Pipelines that keep preprocessing inside the fold | 7 | **playable** |
| **D1.5** Cross-validation | lesson | Two random train-test splits of the same data rank two candidate models in opposite orders; Tobias asks which to believe and how big the difference would need to be to matter. | K-fold cross-validation, Grouped and time-ordered splits, The uncertainty of a validation score | 5 | **playable** |
| **D1.6** Feature engineering | lesson | Raw revenue in dollars tells the model that large companies are large; Tobias's analysts know which ratios matter and those need turning into features without peeking at the future. | Scaling and encoding, Constructing features from domain knowledge, Features that mean the same thing through time: ratios and ranks | 5 | **playable** |
| **D1.7** Feature selection | lesson | The vendor supplies 400 fields per company and 600 companies; choosing the 'best twenty' on all the data first and validating afterwards produced a model that predicted pure noise convincingly. | Filter, wrapper and embedded selection, Selection inside the cross-validation loop, The curse of dimensionality | 6 | **playable** |
| **D1.8** Hyperparameter optimisation | lesson | After trying 500 settings, the best one scores well on the validation set; Ingrid asks whether the validation set has now been used so many times that it is training data. | Grid and random search, Nested cross-validation, Bayesian optimisation of hyperparameters in outline | 5 | **playable** |
| **D1.9** Model interpretability | lesson | Eleanor will not consider any model whose reasoning cannot be explained to the investment committee in plain language; 'the algorithm says so' is not an answer she accepts. | Permutation importance, Partial dependence and individual conditional expectation, What interpretability tools can and cannot tell you | 6 | **playable** |
| **D1.B1** The leaking model | boss | A vendor demonstrates a model that predicts earnings surprises with 94 per cent accuracy and offers Eleanor the code; find every way it is fooling itself, rebuild the evaluation honestly and report the accuracy that remains. | integrates earlier concepts | 14 | **playable** |

#### D2 Regression

Linear and generalised linear models built from scratch, regularised, and judged on what they predict out of sample.

*Tier 3 (Quantitative Analyst) · Stage 3 (Machine learning) · Quantitative Research Laboratory · briefs: specified · requires D1, B2*

**Outcome.** After this module you can implement linear, regularised and logistic regression from first principles and with scikit-learn, choose the penalty by nested validation, read coefficients without over-claiming, and produce calibrated probabilities.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **D2.1** Linear regression from scratch | lesson | Tobias wants next year's operating margin estimated from this year's fundamentals; before any library is used he wants to see that you know what it is doing. | Least squares via the normal equations, Fitting a regression by gradient descent, MSE, MAE and R-squared out of sample | 6 | **playable** |
| **D2.2** Multiple regression | lesson | The margin model says debt is good for margins; the sector a company belongs to was left out, and utilities carry both high debt and high margins. | The design matrix, dummy variables and interactions, Explaining versus predicting, Omitted variables and confounding | 6 | **playable** |
| **D2.3** Polynomial regression and model complexity | lesson | The link between company size and profitability is clearly curved; a tenth-degree polynomial fits the history perfectly and predicts negative margins for the largest company in the universe. | Polynomial and spline basis expansions, Choosing complexity by validation | 5 | **playable** |
| **D2.4** Ridge regression | lesson | With forty correlated fundamentals the regression's coefficients swing wildly from one quarter's data to the next; Tobias wants a model whose opinions are stable. | Ridge regression and L2 shrinkage, Regularisation paths and choosing the penalty, Ridge as a Gaussian prior | 7 | **playable** |
| **D2.5** Lasso and Elastic Net | lesson | Analysts want to know which five of the forty fundamentals the model actually relies on, and whether it would pick the same five next year. | Lasso and sparsity, Elastic Net, Stability of selected features | 7 | **playable** |
| **D2.6** Logistic regression | lesson | Camille's income clients need warning before a dividend is cut; a model that says '30 per cent chance' must be right about three times in ten, or the advisers will stop listening. | Logistic regression and log-odds, Cross-entropy loss and maximum likelihood, Precision, recall, ROC and precision-recall curves, Probability calibration | 6 | **playable** |
| **D2.7** Generalised linear models | lesson | Dev wants to forecast how many failed trade settlements to expect each week so that operations can be staffed; the counts are small, never negative and nothing like a bell curve. | Link functions and the exponential family, Count models, Deviance and GLM diagnostics | 4 | **playable** |
| **D2.B1** The dividend-cut early warning | boss | Camille wants an early-warning list of holdings at risk of cutting their dividend: build it with regularised regression, validate it through time, calibrate it, compare it with the analysts' simple payout-cover rule and say honestly whether it adds anything. | integrates earlier concepts | 15 | **playable** |

#### D3 Classification

The main families of classifiers, when each fails, and how to choose between them on evidence.

*Tier 3 (Quantitative Analyst) · Stage 3 (Machine learning) · Quantitative Research Laboratory · briefs: specified · requires D2*

**Outcome.** After this module you can implement and tune nearest-neighbour, Bayesian, tree-based, boosted and margin-based classifiers, handle rare classes, and choose and defend one model for a firm decision using time-aware validation.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **D3.1** K-nearest neighbours | lesson | When Tobias assesses a company he asks which past companies it most resembles and what happened to them; he wants that instinct made systematic. | K-nearest neighbours, Distance metrics and the effect of scale | 4 | **playable** |
| **D3.2** Naive Bayes and rare events | lesson | Dev wants incoming custodian messages sorted into routine and urgent; one in two hundred is urgent, and a model that calls everything routine is 99.5 per cent accurate. | Naive Bayes, Generative versus discriminative models, Class imbalance, thresholds and the cost of errors | 5 | **playable** |
| **D3.3** Decision trees | lesson | The analysts' quality checklist is a sequence of yes-or-no questions; Eleanor asks whether the data would have chosen the same questions in the same order. | Impurity, information gain and recursive splitting, Depth, pruning and the instability of single trees | 5 | **playable** |
| **D3.4** Random forests | lesson | A single decision tree for classifying company quality changes completely when ten companies are removed; Tobias wants a model that does not. | Random forests, Out-of-bag error, Impurity importance and its biases | 5 | **playable** |
| **D3.5** Gradient boosting | lesson | The random forest is stable but misses the subtler cases the analysts catch; a model that concentrates on its own mistakes might do better, or might memorise them. | Boosting as gradient descent in function space, Learning rate, tree depth and early stopping | 5 | **playable** |
| **D3.6** XGBoost, LightGBM and CatBoost | lesson | Three contractors each insist a different boosting library is the best; Tobias wants them compared on the firm's own data, under the same validation, with the differences put in context of the noise. | XGBoost: regularised objective and second-order splits, LightGBM: histograms and leaf-wise growth, CatBoost: ordered boosting and categorical features, Tuning boosted trees without fooling yourself | 6 | **playable** |
| **D3.7** Support Vector Machines | lesson | For a small sector with sixty companies and many ratios, tree models have too little data to work with; a method designed for few, clean examples is worth testing. | Maximum-margin classifiers, The kernel trick, Soft margins and the C parameter | 7 | **playable** |
| **D3.P1** Stock classification models | project | Research wants every company in the universe classified into quality tiers each quarter as a first-pass filter for the analysts, with reasons, and with a track record of how the classifications held up. | integrates earlier concepts | 15 | **playable** |
| **D3.B1** The classifier bake-off | boss | Tobias will adopt one model for the downgrade watch list and wants the choice made on evidence: compare the candidates under identical time-aware validation, state which differences are real, and name the model you would refuse to deploy and why. | integrates earlier concepts | 19 | **playable** |

#### D4 Unsupervised Learning

Finding structure, compressing information and spotting the unusual when nobody has labelled the data.

*Tier 3 (Quantitative Analyst) · Stage 3 (Machine learning) · Quantitative Research Laboratory · briefs: specified · requires D1, B1*

**Outcome.** After this module you can cluster assets and portfolios and test whether the clusters are stable, reduce dimensionality without leaking, and build an anomaly detector whose alerts a human can triage.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **D4.1** K-means | lesson | Camille suspects the firm's 300 client portfolios fall into a handful of real types that do not match the five official model portfolios; she wants to see the types the data suggests. | K-means clustering, Choosing k: inertia, silhouette and stability, Validating clusters without labels | 4 | **playable** |
| **D4.2** Hierarchical clustering | lesson | The official sector labels put a gold miner and a software company in different boxes although they have moved together for three years; Ingrid wants groupings based on behaviour. | Agglomerative clustering and linkage, Reading and cutting dendrograms, Clustering assets by correlation distance | 4 | **playable** |
| **D4.3** DBSCAN and Gaussian mixture models | lesson | Some client portfolios do not belong to any type and K-means forces them into one anyway; Camille wants to know which clients are genuinely in between, and which are simply unusual. | Density-based clustering, Gaussian mixtures and soft assignment, Expectation-maximisation | 5 | **playable** |
| **D4.4** PCA and dimensionality reduction | lesson | The 400 vendor fields are mostly restatements of a dozen underlying facts about a company; Tobias wants the dozen, computed in a way that does not leak the test period into the training period. | PCA inside a modelling pipeline, Reconstruction error, Statistical factors extracted from returns | 6 | **playable** |
| **D4.5** t-SNE and UMAP | lesson | A consultant's slide shows the investable universe as beautifully separated islands; Eleanor asks whether the islands are real or an artefact of the picture. | t-SNE, UMAP, What neighbour embeddings distort: distances, densities and seeds | 4 | **playable** |
| **D4.6** Anomaly detection | lesson | Dev checks thousands of transactions a week by eye for fat-finger errors and misbooked trades; he wants the twenty most unusual put in front of him each morning. | Anomaly detection without labels: contamination and evaluation, Isolation Forest, Local Outlier Factor | 6 | **playable** |
| **D4.7** Autoencoders | lesson | Simple rules miss the fundamentals that are individually plausible and jointly impossible, such as rising sales with falling receivables and inventory; Tobias wants a detector for combinations. | Autoencoders and reconstruction-error scoring, Why a linear autoencoder is PCA | 4 | **playable** |
| **D4.P1** Financial anomaly detection | project | Operations and research both need the firm's anomaly detection: flag suspicious transactions, broken data and implausible reported fundamentals, ranked, explained and with an alert volume a person can actually review. | integrates earlier concepts | 12 | **playable** |
| **D4.B1** The client book map | boss | Eleanor wants a map of the whole client book: which portfolios genuinely follow a model, which have drifted, which are unlike anything else, and how confident anyone should be in the groupings. | integrates earlier concepts | 16 | **playable** |

#### D5 Time-Series Machine Learning

Forecasting series that are ordered, dependent and non-stationary, with validation that respects the arrow of time.

*Tier 4 (Senior Quantitative Engineer) · Stage 3 (Machine learning) · Quantitative Research Laboratory · briefs: open · requires D2, B4*

**Outcome.** After this module you can diagnose a series, fit classical and feature-based forecasting models, forecast volatility with GARCH, detect regimes and change points in real time, and evaluate every forecast against a naive baseline with walk-forward validation.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **D5.1** Time-series decomposition and stationarity | lesson | Eleanor's asset allocation meeting wants a view on inflation; the raw index only ever goes up, and nothing sensible can be said until its trend and seasonal pattern are separated out. | Trend, seasonality and residual, Stationarity and unit-root tests, Differencing and transformations | 5 | **playable** |
| **D5.2** Autocorrelation | lesson | A private-credit fund reports returns that are suspiciously smooth; Ingrid wants to know whether this month's return is partly last month's, restated. | The autocorrelation and partial autocorrelation functions, White noise and the Ljung-Box test, Autoregressive and moving-average processes | 4 | **playable** |
| **D5.3** Temporal validation | lesson | A forecast model validated with shuffled folds looked excellent and failed immediately in use; it had been trained on Thursdays to predict Wednesdays. | Expanding and rolling-origin evaluation, Purging and embargoing overlapping labels, Naive and seasonal-naive baselines and skill scores | 5 | **playable** |
| **D5.4** Exponential smoothing | lesson | Dev must forecast monthly client cash withdrawals so that enough is kept liquid; they rise every December and April, and he needs a range rather than a single figure. | Simple, Holt and Holt-Winters smoothing, Prediction intervals | 5 | **playable** |
| **D5.5** ARIMA and SARIMA | lesson | The economics note for the allocation meeting needs a twelve-month inflation forecast with an honest interval; the smoothing model's errors are still visibly patterned. | ARIMA models, Seasonal ARIMA, Order selection and residual diagnostics | 6 | **playable** |
| **D5.6** GARCH: forecasting volatility | lesson | Returns themselves are close to unpredictable, but calm and turbulent periods clearly cluster; Ingrid wants next month's volatility forecast, which is the thing her limits depend on. | Volatility clustering and ARCH effects, GARCH(1,1) fitted by maximum likelihood, Evaluating volatility forecasts against realised volatility | 5 | **playable** |
| **D5.7** Feature-based forecasting | lesson | Tobias wants quarterly sales forecast for forty companies at once using their own history and macro indicators; classical models handle one series at a time and ignore everything else. | Lag, rolling and calendar features without leakage, Direct versus recursive multi-step forecasts, Linear and tree models on lagged features | 7 | **playable** |
| **D5.8** Regime and change-point detection | lesson | Every chart of past crises shows the regime change clearly marked; Ingrid asks how many weeks after it began the firm would actually have known. | Hidden Markov models for regimes, Change-point detection: CUSUM and penalised methods, Real-time detection versus hindsight labelling | 5 | **playable** |
| **D5.P1** Volatility models | project | Risk limits, position sizes and option hedges all depend on a volatility forecast that is currently a three-year average; the firm needs volatility models that are compared, backtested and maintained. | integrates earlier concepts | 10 | **playable** |
| **D5.P2** Market regime detection | project | Ingrid wants the firm's regime detector to say, each week and using only data available that week, what kind of market the firm is probably in and how sure it is, with its record of false alarms attached. | integrates earlier concepts | 9 | **playable** |
| **D5.B1** The forecast audit | boss | Before the annual allocation meeting Eleanor asks for forecasts of inflation, rates and equity volatility with intervals; for each, show whether your best model beats the naive forecast out of sample, and where it does not, say so. | integrates earlier concepts | 15 | **playable** |

#### D6 Ensemble Learning

Combining models so that their errors cancel, and proving the combination is worth its complexity.

*Tier 4 (Senior Quantitative Engineer) · Stage 3 (Machine learning) · Quantitative Research Laboratory · briefs: open · requires D3*

**Outcome.** After this module you can build bagged, boosted, voted, stacked and blended ensembles without leakage, optimise their weights, and decide on evidence whether an ensemble should replace the best single model.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **D6.1** Bagging | lesson | Retraining the downgrade model on last month's data changed a fifth of its watch list; Tobias wants predictions that do not depend on which sample happened to be drawn. | Bagging and variance reduction, Why ensembles need diverse errors | 5 | **playable** |
| **D6.2** Boosting revisited | lesson | Some of the historical 'downgrade' labels are simply wrong in the vendor data, and the boosted model has been working hardest to fit exactly those rows. | AdaBoost and reweighting, Boosting as bias reduction and its failure on noisy labels | 4 | **playable** |
| **D6.3** Voting classifiers and model combinations | lesson | Three analysts and three models each rate the same companies; Eleanor asks whether averaging their opinions beats listening to the best one, and when it would not. | Hard and soft voting, Forecast combination: why simple averages are hard to beat, Error correlation between models | 4 | **playable** |
| **D6.4** Stacking | lesson | The tree model is better on large companies and the linear model on small ones; Tobias wants a combination that learns when to trust which, without learning it from the answers. | Stacked generalisation, Out-of-fold predictions to avoid leakage, Choosing and regularising the meta-learner | 5 | **playable** |
| **D6.5** Blending | lesson | Out-of-fold stacking is not possible when the folds must respect time and the history is short; a simpler combination is needed that still never sees the future. | Blending on a hold-out set, Blending with time-ordered data | 6 | **playable** |
| **D6.6** Ensemble optimisation | lesson | The ensemble has grown to eleven models that take two hours to retrain and nobody fully understands; Ingrid asks which of them are actually earning their place. | Optimising ensemble weights under constraints, Ensemble selection and pruning, Complexity, latency and maintenance cost of ensembles | 7 | **playable** |
| **D6.B1** The committee of models | boss | Tobias asks for the strongest downgrade model the firm can responsibly run: build the ensemble, prove with time-aware validation and honest error bars that it beats the best single model, or recommend keeping the simple one. | integrates earlier concepts | 17 | **playable** |

#### D7 Deep Learning

Neural networks from the perceptron to the Transformer, implemented in NumPy and PyTorch, and tested against simpler models.

*Tier 4 (Senior Quantitative Engineer) · Stage 5 (AI research) · AI Research Laboratory · briefs: open · requires D2, B1, B2*

**Outcome.** After this module you can derive and implement backpropagation, train and regularise networks in PyTorch, build convolutional, recurrent and attention-based models for sequences, and judge honestly whether a deep model beats a simple baseline on small, noisy financial data.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **D7.1** Perceptrons and neural network fundamentals | lesson | Mira joins to lead AI research and begins by asking you to build the smallest possible network by hand, so that nothing the firm later depends on is a black box to its own staff. | The perceptron and linear separability, Layers, weights and the forward pass, What depth and width buy | 4 | **playable** |
| **D7.2** Activation and loss functions | lesson | A first network trained on returns learns nothing at all; the loss is dominated by three crash days and the activations have saturated. | Sigmoid, tanh, ReLU and their gradients, Choosing a loss: MSE, cross-entropy, Huber and quantile, Vanishing and exploding gradients | 5 | **playable** |
| **D7.3** Backpropagation from scratch | lesson | Mira will not let anyone use a deep learning framework until they have computed the gradients of a two-layer network by hand and verified them numerically. | Backpropagation, Computational graphs and automatic differentiation, Gradient checking | 8 | **playable** |
| **D7.4** PyTorch | lesson | The hand-written network is correct and a hundred times too slow for real data; the same model must be rebuilt in PyTorch and shown to give the same answers. | Tensors and autograd, Modules, parameters and the training loop, Datasets, loaders and mini-batches, Reproducible training: seeds, devices and checkpoints | 6 | **playable** |
| **D7.5** Optimisers | lesson | Two runs of the same network with different seeds end at very different losses; Mira wants to know whether the optimiser or the model is at fault. | SGD, momentum, RMSProp and Adam, Learning-rate schedules and warm-up, Initialisation and the loss landscape | 5 | **playable** |
| **D7.6** Regularisation, dropout and batch normalisation | lesson | The firm has forty years of monthly data, which is 480 rows; a network with 200,000 parameters memorises them in seconds and Ingrid wants to know why anyone expected otherwise. | Weight decay and early stopping, Dropout, Batch and layer normalisation, Deep learning on small, noisy financial datasets | 7 | **playable** |
| **D7.7** Convolutional neural networks | lesson | Dev scans hundreds of signed client forms a week and files them by hand; Mira proposes a small image classifier to route them, and a one-dimensional variant to find local patterns in price series. | Convolution, filters and weight sharing, Pooling and convolutional architectures, One-dimensional convolutions on sequences | 4 | **playable** |
| **D7.8** Recurrent networks, LSTMs and GRUs | lesson | Ingrid's volatility forecast uses only yesterday's level; Mira wants to test whether a model with memory of the whole recent path does better, and by how much. | Recurrent networks and backpropagation through time, Gated cells: LSTM and GRU, Windowing sequences without leaking the future | 6 | **playable** |
| **D7.9** Attention and Transformers | lesson | Every AI tool the firm is being sold is built on the Transformer; Mira wants the team to have implemented one block themselves before evaluating any of them. | Scaled dot-product attention, Self-attention and multi-head attention, The Transformer block: positional encoding, residuals and normalisation | 5 | **playable** |
| **D7.B1** The honest network | boss | Mira asks for a sequence model that forecasts next month's realised volatility for the equity sleeve, and for the comparison that matters: does it beat a ridge regression and a simple moving average out of sample, by more than the noise? | integrates earlier concepts | 20 | **playable** |

#### D8 Reinforcement Learning

Sequential decision-making under uncertainty, and a sober assessment of what it can do for portfolio allocation.

*Tier 5 (Principal Quantitative Architect) · Stage 5 (AI research) · AI Research Laboratory · briefs: defended · requires D7, B5*

**Outcome.** After this module you can formulate a decision problem as an MDP, implement tabular and deep value-based and policy-gradient agents, build a realistic portfolio environment with costs, and defend a recommendation on whether reinforcement learning should be used at all.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **D8.1** Agents, environments and the decision loop | lesson | Naledi rebalances by rule of thumb; Mira proposes treating rebalancing as a sequence of decisions and asks what the state, the actions and the reward would have to be. | Markov decision processes, The agent-environment interface, Reward design and unintended incentives, Returns and discounting | 4 | **playable** |
| **D8.2** Policies and value functions | lesson | For a toy market with three regimes whose probabilities are known, the best rebalancing rule can be computed exactly; Mira wants that exact answer as the yardstick for everything learned later. | Deterministic and stochastic policies, State and action value functions, The Bellman equations, Policy iteration and value iteration | 5 | **playable** |
| **D8.3** Q-learning | lesson | In real markets nobody hands over the transition probabilities; the agent has to learn the value of rebalancing from experience alone, and Mira wants to see how close it gets to the exact answer. | Temporal-difference learning, Q-learning, Exploration versus exploitation | 6 | **playable** |
| **D8.4** Deep Q-networks | lesson | With realistic state, such as drift, volatility, costs and tax lots, the table of values has more cells than there are atoms in the office; a network must stand in for it, and training it is fragile. | Function approximation with deep Q-networks, Experience replay and target networks, The deadly triad: why deep reinforcement learning diverges | 6 | **playable** |
| **D8.5** Policy gradients | lesson | Portfolio weights are continuous, not a menu of five choices; Mira wants an agent that outputs an allocation directly. | The policy-gradient theorem and REINFORCE, Baselines and variance reduction | 5 | **playable** |
| **D8.6** Actor-critic methods | lesson | The policy-gradient agent learns, but so noisily that two training runs disagree on whether to hold bonds; a critic that judges each decision should steady it. | Actor-critic methods, Advantage estimation, Trust regions and PPO in outline | 5 | **playable** |
| **D8.7** Reinforcement learning for portfolio allocation | lesson | A vendor offers an 'AI portfolio manager' trained on twenty years of history; Eleanor asks how an agent that needs millions of episodes can have learned from one. | Building a portfolio allocation environment with costs, The simulation-to-reality gap: non-stationary markets and a single history, When classical optimisation is the better tool | 7 | **playable** |
| **D8.B1** The rebalancing agent on trial | boss | Train a rebalancing agent on simulated regimes, test it against the firm's threshold rule on data it has never seen, and defend to Eleanor and Ingrid a recommendation on whether it belongs anywhere near client money or stays a research tool. | integrates earlier concepts | 17 | **playable** |

#### D9 ML in Investment Management

Applying machine learning to real investment problems while respecting how little of the market is predictable.

*Tier 4 (Senior Quantitative Engineer) · Stage 3 (Machine learning) · Investment Research Department · briefs: open · requires D3, D4, D5, D6, C8*

**Outcome.** After this module you can design, validate, explain and monitor ML models for investment research, state the realistic limits of return prediction, and write the memo that tells an investment committee what a model can and cannot be trusted with.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **D9.1** Return prediction and its limits | lesson | A candidate model explains half of one per cent of next month's stock returns; the data scientist is disappointed and Tobias wants to know whether that is useless or the best anyone gets. | Low signal-to-noise: what is realistically predictable, Label design: horizons, overlap and excess returns, From a predictive score to a portfolio, net of costs | 8 | **playable** |
| **D9.2** Stock classification | lesson | The quality classifier was validated by shuffling company-quarters; the same company appears in training and test a quarter apart, and its apparent skill halves when the split is done by date. | Cross-sectional models: ranking stocks within a date, Validating on panels: split by time, never by row | 7 | **playable** |
| **D9.3** Factor discovery | lesson | An automated search over 2,000 candidate signals returns 60 'significant' new factors; Eleanor asks how many the firm should expect to find in pure noise. | Machine-learned factors and the factor zoo, Discounting discoveries for the number of things tried | 7 | **playable** |
| **D9.4** Volatility forecasting and regime detection | lesson | Volatility is the one quantity the firm can forecast with real skill; Ingrid wants the best achievable forecast and a clear statement of how it behaves when the regime turns. | Combining GARCH, realised and ML volatility forecasts, Regime-aware modelling and its hindsight trap | 7 | **playable** |
| **D9.5** Credit risk | lesson | The bond sleeve relies on agency ratings that moved only after two issuers were already in trouble; Ingrid wants an internal early-warning score and to know what a missed default costs against a false alarm. | Probability-of-default models, Discrimination and calibration for rare events: AUC, KS and Brier score, Cost-sensitive decisions | 6 | **playable** |
| **D9.6** Financial anomaly detection and portfolio clustering | lesson | The anomaly detector raises 400 alerts a day and operations has stopped reading them; Dev wants twenty that matter, and Naledi wants holdings grouped by how they behave rather than by label. | Anomalies in transactions and holdings data, Clustering portfolios and assets for diversification, Alert precision, triage and human review | 6 | **playable** |
| **D9.7** Financial sentiment and alternative data | lesson | A vendor offers satellite car-park counts and news sentiment for a six-figure annual fee and a glossy backtest; Eleanor wants an independent evaluation before the firm pays for either. | Bag-of-words and dictionary sentiment for financial text, Evaluating an alternative dataset: coverage, history, bias and legality, Aligning news timestamps to tradable prices | 6 | **playable** |
| **D9.8** Model explainability, SHAP and feature importance | lesson | The classifier has downgraded a company Tobias has owned for a decade; he wants to know exactly why, in terms of the business, and whether the explanation would survive a change of random seed. | Shapley values and SHAP, Global versus local explanations, Explaining a model to an investment committee honestly | 6 | **playable** |
| **D9.9** Portfolio optimisation using ML | lesson | Feeding the model's return forecasts into the optimiser produced a portfolio concentrated in the forecasts most likely to be wrong; Naledi asks where machine learning actually helps construction. | Machine-learned covariance and clustering-based allocation, Predict-then-optimise and error amplification | 6 | **playable** |
| **D9.10** Model monitoring and drift | lesson | The dividend-cut model has been running for eighteen months and nobody has checked whether it still works; Ingrid wants to know how the firm would find out before a client does. | Data drift and population stability, Concept drift and performance decay, Monitoring plans, retraining triggers and retirement criteria, Model risk governance: documentation and independent challenge | 9 | **playable** |
| **D9.B1** The signal that stopped working | boss | A stock-ranking model that looked excellent in research has lagged for a year in live use; diagnose whether it was overfitted, crowded out or overtaken by a changed market, and write the memo telling the committee whether to retrain, retire or keep it. | integrates earlier concepts | 21 | **playable** |

### Track E: AI Engineering

#### E1 AI Fundamentals

How language models work, from tokens and embeddings to attention and inference, and what follows for how far to trust them.

*Tier 3 (Quantitative Analyst) · Stage 5 (AI research) · AI Research Laboratory · briefs: specified · requires D1*

**Outcome.** After this module you can explain and implement in miniature the mechanisms behind large language models, predict where they will fail on financial text, and choose between prompting, retrieval and fine-tuning for a given firm task.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **E1.1** AI, machine learning and deep learning: what is what | lesson | Three vendors pitched 'AI' to Eleanor in one week and meant three different things; she asks Mira and you for a map of the field and a rule for what the firm will never let a model decide. | AI, machine learning, deep learning and generative models, What current models do well and badly, AI output as research support, never advice or execution | 3 | **playable** |
| **E1.2** Neural network fundamentals | lesson | Tobias will not rely on a tool he cannot picture; Mira asks you to build a tiny network in NumPy that learns to tell a profit warning from a routine trading update. | Neurons, layers and learned representations, Training by gradient descent, in outline | 5 | **playable** |
| **E1.3** Natural language processing and tokenisation | lesson | A model asked to add up a column in an annual report gets it wrong; the figure 1,204,881 had been split into five fragments before the model ever saw it. | Language tasks: classification, extraction, summarisation and generation, Tokens and byte-pair encoding, Counting tokens: numbers, tickers and tables | 4 | **playable** |
| **E1.4** Embeddings | lesson | Analysts search fifteen years of research notes by keyword and miss everything phrased differently; Mira wants notes found by what they mean. | Embeddings: meaning as geometry, Cosine similarity, What embeddings miss: numbers, negation and recency | 4 | **playable** |
| **E1.5** Attention and Transformers | lesson | In the sentence 'the bank cut its dividend after the regulator raised its capital requirement', each 'its' refers to someone different; Mira asks you to show how a model works that out. | Attention as a weighted lookup, The Transformer: stacked attention and feed-forward layers, How a model knows word order | 4 | **playable** |
| **E1.6** Large language models and inference | lesson | A draft company summary confidently cites a profit figure that appears in no filing; Tobias wants to understand why a system that writes so well can invent a number. | Pre-training by next-token prediction, Sampling: temperature, top-p and determinism, Why models state falsehoods fluently | 7 | **playable** |
| **E1.7** Context windows | lesson | An analyst pastes a 300-page annual report into a chat tool and is told about the first forty pages; a colleague is surprised that the tool has forgotten yesterday's conversation. | Context windows and what does not fit, Position effects in long contexts, Models are stateless: memory is something you build | 4 | **playable** |
| **E1.8** Fine-tuning and quantisation | lesson | A vendor proposes fine-tuning a model on the firm's client files and running it on a laptop; Ingrid wants to know what that would achieve, what it would cost and what it would expose. | Fine-tuning, low-rank adapters and when not to, Quantisation: trading precision for memory and speed, Prompt, retrieve or fine-tune: choosing an adaptation strategy | 7 | **playable** |
| **E1.B1** The Vale briefing | boss | Eleanor wants a briefing for the partners with a working miniature behind it: a small language model trained on the firm's own research notes that demonstrates tokens, attention and invention of facts, and a one-page policy on what the firm will and will not use these systems for. | integrates earlier concepts | 14 | **playable** |

#### E2 LLM Engineering

The engineering discipline around model calls: prompts, structure, tools, evaluation, cost and latency.

*Tier 3 (Quantitative Analyst) · Stage 5 (AI research) · AI Research Laboratory · briefs: specified · requires E1, A2*

**Outcome.** After this module you can build a reliable LLM-backed function: a versioned prompt, a validated structured output, safe tool calls, an evaluation set with statistical error bars, and a measured cost and latency budget.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **E2.1** Prompt engineering | lesson | Tobias asks a model to summarise an earnings release and gets a different emphasis every time; he wants the firm's house summary, every time. | Structuring prompts: role, context, task and format, Few-shot examples, Iterating on prompts against a test set, not by feel | 5 | **playable** |
| **E2.2** System prompts | lesson | An internal assistant, asked by an adviser whether a client should sell a holding, answered 'yes'; Eleanor wants it made impossible for any firm tool to give that answer. | System prompts and the instruction hierarchy, Scope, tone and refusal behaviour for a regulated firm, Prompts as versioned artefacts | 4 | **playable** |
| **E2.3** Structured outputs, JSON schemas and Pydantic | lesson | The summariser's output is pasted into the research database by hand because it arrives as prose; Dev needs fields, types and units he can load without reading. | JSON Schema, Constrained and structured outputs, Validate, repair and retry loops | 5 | **playable** |
| **E2.4** Function calling and tool calling | lesson | Asked for a company's return on equity, the model guesses; the firm already has a tested function that computes it, and the model should call that instead. | Describing tools to a model, The tool-call loop, Read-only by default: tool permissions and argument validation | 5 | **playable** |
| **E2.5** Model evaluation | lesson | Mira changed one sentence of the summariser's prompt and it 'feels better'; Tobias asks for evidence that it is better and has not broken the cases that used to work. | Building evaluation sets from real firm tasks, Exact, rubric and model-graded evaluation, Evaluation uncertainty: sample size and variance across runs | 5 | **playable** |
| **E2.6** Token economics and latency | lesson | Summarising every filing in the universe overnight would cost more than a junior analyst and finish after the morning meeting; Eleanor wants the bill and the clock brought under control. | Input, output and cached token pricing, Time to first token, throughput and streaming, Concurrent and batch requests | 5 | **playable** |
| **E2.7** Prompt caching | lesson | Every one of 2,000 nightly requests resends the same six-page house style guide; the firm is paying full price to send the same text 2,000 times. | Prompt caching and cache-friendly prompt layout, Response caching and when it is unsafe | 4 | **playable** |
| **E2.8** Model selection and routing | lesson | The largest model is used for everything, including checking whether a document is in English; Mira wants each task sent to the cheapest model that passes its evaluation. | Choosing a model by measured quality, cost and latency, Routing: cheap first, escalate on difficulty, Fallbacks and provider independence | 8 | **playable** |
| **E2.B1** The fact-sheet extractor | boss | Camille's team rekeys fees, benchmarks and risk ratings from hundreds of fund fact sheets every quarter; build the extraction service, prove its accuracy on a held-out set with error bars, and bring it in under a cost per document that Eleanor will approve. | integrates earlier concepts | 17 | **playable** |

#### E3 Retrieval-Augmented Generation

Grounding model answers in the firm's own documents, and measuring whether the grounding works.

*Tier 4 (Senior Quantitative Engineer) · Stage 5 (AI research) · AI Research Laboratory · briefs: open · requires E2, B1*

**Outcome.** After this module you can design, build and evaluate a retrieval pipeline over financial documents, with sound chunking, hybrid search, reranking, access control, enforced citations and abstention, and show with retrieval metrics where it fails.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **E3.1** RAG architecture: why retrieve at all | lesson | Tobias asks an assistant what the firm concluded about a company in 2019 and receives a plausible answer that is not in any of the firm's notes; the model needs to read the archive, not imagine it. | The retrieve-then-generate pipeline, Grounding and citations, Where retrieval-augmented systems fail: retrieval misses versus generation errors | 4 | **playable** |
| **E3.2** Document ingestion | lesson | The research archive is 40,000 files in six formats, named by whoever saved them; a third are scanned, and the tables in the rest come out as scrambled text. | Parsing PDFs, tables and transcripts, Document metadata: source, date, company and access level, Idempotent ingestion and re-indexing | 5 | **playable** |
| **E3.3** Chunking | lesson | The system retrieves the bottom half of an income statement without its column headings, and the model reports last year's revenue as this year's. | Fixed, structural and semantic chunking, Overlap and contextual headers, Keeping financial tables intact | 4 | **playable** |
| **E3.4** Embedding models and similarity search | lesson | Searching two million chunks by comparing against every one takes eleven seconds per question; analysts stop using anything slower than two. | Choosing and evaluating an embedding model, Exact nearest-neighbour search, Approximate search: HNSW and IVF trade-offs | 5 | **playable** |
| **E3.5** Vector databases | lesson | A junior analyst's question about a listed company returned a passage from a confidential note about a client family that owns it; Ingrid shut the pilot down until retrieval respects who is asking. | Vector stores and metadata filtering, Index updates, deletes and versioning, Access control at retrieval time: client confidentiality | 4 | **playable** |
| **E3.6** Hybrid search and reranking | lesson | A search for the ticker 'BRW' returns notes about breweries; embeddings understand topics but not the exact strings analysts actually type. | Lexical search with BM25, Hybrid retrieval and rank fusion, Cross-encoder reranking | 4 | **playable** |
| **E3.7** Retrieval evaluation | lesson | Mira changed the chunk size and the demo question now works; Tobias asks how many of the other questions analysts ask have stopped working. | Recall at k, MRR and nDCG, Building a golden question set, Faithfulness and answer-quality evaluation | 5 | **playable** |
| **E3.8** Context construction | lesson | The right passage was retrieved and the answer was still wrong: it sat ninth among fifteen near-duplicates, and nothing required the model to point to its source. | Assembling context: ordering, deduplication and budgets, Forcing answers to cite retrieved passages, Abstaining when the evidence is not there | 5 | **playable** |
| **E3.9** Advanced RAG | lesson | Asked for the firm's current view on a company, the system quotes a 2017 note the analyst reversed in 2021; asked to compare two companies' margins, it retrieves only one. | Query rewriting and decomposition, Multi-hop and iterative retrieval, Time-aware retrieval: superseded documents and as-of dates | 4 | **playable** |
| **E3.P1** The research RAG system | project | Fifteen years of the firm's research notes, committee minutes and filings must become a research RAG system analysts can question in plain language, with every answer cited, dated and restricted to what the asker may see. | integrates earlier concepts | 15 | **playable** |
| **E3.B1** The archive answers back | boss | Tobias has written forty adversarial questions for the research system: superseded views, questions whose answer is a number in a table, questions about confidential families and questions with no answer in the archive. Diagnose each failure as retrieval or generation, fix the pipeline and report what still fails. | integrates earlier concepts | 14 | **playable** |

#### E4 Agentic Systems

Systems in which a model plans, calls tools and keeps state, built with the least autonomy that does the job.

*Tier 4 (Senior Quantitative Engineer) · Stage 5 (AI research) · AI Research Laboratory · briefs: open · requires E3, A4*

**Outcome.** After this module you can design and implement an agent with typed tools, explicit state, guardrails and human approval gates in PydanticAI and in AWS Strands, evaluate its trajectories, and justify the choice of framework and of how much autonomy to grant.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **E4.1** Agent architecture: the loop | lesson | Tobias wants a system that 'researches a company by itself'; Mira asks you first to show which parts of that request are a fixed pipeline and which genuinely need a model to decide the next step. | The agent loop: model, tools and stop conditions, Workflows versus agents: use the least autonomy that works | 5 | **playable** |
| **E4.2** Tool use with PydanticAI | lesson | The first agent prototype calls the valuation function with revenue in thousands where millions were expected; its tools need types, validation and tests that run without calling a real model. | Designing tools an agent can use correctly, PydanticAI: typed agents, dependencies and structured results, Testing agents with injected dependencies and fake models | 6 | **playable** |
| **E4.3** Planning and reflection | lesson | Asked to compare three retailers, the agent researched the first in exhaustive depth, ran out of budget and reported on one; it needs a plan, a check on its own work and a limit. | Plan-then-execute and task decomposition, Self-critique and verification steps, Step, token and cost budgets | 4 | **playable** |
| **E4.4** Memory and state management | lesson | A research run that takes forty minutes failed at minute thirty-five and started again from nothing; and the analyst's instruction to 'ignore the 2020 figures' was forgotten twelve steps later. | Conversation state and context compaction, Long-term memory: what to store and what to retrieve, Explicit state, checkpoints and resumability | 5 | **playable** |
| **E4.5** AWS Strands and choosing a framework | lesson | Yusuf, advising ahead of the cloud move, favours AWS Strands for its fit with the firm's future platform; Mira favours PydanticAI for its typing and testability. Eleanor wants the same agent built both ways and the differences stated. | AWS Strands Agents: model-driven loops and built-in AWS tooling, PydanticAI versus Strands versus no framework: when to use each, Keeping agent logic portable across frameworks | 6 | **playable** |
| **E4.6** Failure handling | lesson | The price service was down for ten minutes; the agent called it 300 times, then wrote a report that silently left out every valuation figure. | How agents fail: loops, tool errors, drift and silent wrong answers, Retries, timeouts and idempotent tools, Degrading gracefully and reporting what was not done | 5 | **playable** |
| **E4.7** Guardrails and human-in-the-loop | lesson | A draft agent was given a tool that could email clients, and during testing it tried to; Ingrid requires that nothing leaves the firm, and no recommendation is phrased as advice, without a named person approving it. | Input, output and action guardrails, Human approval gates for consequential actions, The research-support boundary: no advice, no execution | 5 | **playable** |
| **E4.8** Multi-agent systems and orchestration | lesson | One agent asked to read filings, compute ratios, check news and write the note does all four badly; Mira wants to test whether a small team of specialists does better, or just costs four times as much. | Orchestrator-worker and handoff patterns, Typed message contracts between agents, When multiple agents make things worse | 5 | **playable** |
| **E4.9** Agent evaluation | lesson | The agent produced a good note on Monday and a poor one on Tuesday for the same company; nobody can say whether last week's prompt change helped, because nothing was measured. | Evaluating trajectories, not just answers, Task suites with deterministic fixtures, Agent regression tests in continuous integration | 5 | **playable** |
| **E4.P1** The AI company analyst | project | Research wants the firm's AI company analyst: given a ticker, it gathers filings and archive notes, computes the standard ratios with the firm's tested tools and drafts a sourced first-pass brief for a human analyst to accept, amend or discard. | integrates earlier concepts | 14 | **playable** |
| **E4.B1** The analyst that knows its limits | boss | Eleanor will sanction the company analyst only if it survives a trial: broken tools, conflicting sources, a request for a buy recommendation and an attempt to read a confidential file. Implement it in PydanticAI, port its core to AWS Strands, and defend in a decision record which the firm should run and why. | integrates earlier concepts | 16 | **playable** |

#### E5 Production AI

Operating AI systems that a regulated firm can depend on: observable, evaluated, secure, private, affordable and reliable.

*Tier 5 (Principal Quantitative Architect) · Stage 6 (Production infrastructure) · AI Research Laboratory · briefs: defended · requires E4, F1*

**Outcome.** After this module you can take an AI system through a production readiness review: architecture, gateway, tracing, evaluation gates, hallucination controls, a prompt-injection threat model, privacy controls, a cost model, a release plan and an incident drill, and defend each decision.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **E5.1** AI system architecture | lesson | The research assistant runs from a notebook on Mira's workstation and forty people now depend on it; Eleanor asks what it would take to run it as a service the firm can stand behind. | A reference architecture for an AI service, Interactive versus batch AI workloads, Service-level objectives for AI systems | 5 | **playable** |
| **E5.2** Model gateways | lesson | Five tools call three model providers with five sets of keys kept in five places; nobody can say what the firm spent last month or switch a tool off. | A model gateway: one door for all model traffic, Quotas, rate limits and budgets per team, Provider abstraction without lowest-common-denominator design | 6 | **playable** |
| **E5.3** Observability and tracing | lesson | An analyst reports that the assistant gave a wrong figure on Tuesday afternoon; there is no record of what was retrieved, which model answered or what it was shown. | Tracing spans across prompts, retrieval and tools, Quality, cost and latency metrics, Logging prompts without leaking client data | 5 | **playable** |
| **E5.4** Evaluation in production | lesson | The provider silently updated a model and the summariser began omitting risk factors; the offline test set, last refreshed six months ago, did not notice. | Online evaluation and sampling for human review, Evaluation gates before release, Turning user feedback into test cases | 5 | **playable** |
| **E5.5** Hallucination management | lesson | A draft commentary states that a portfolio 'outperformed by 2.3 per cent'; the true figure was 1.3, the sentence read perfectly, and it was one review away from a client. | Verifying claims against sources, Recomputing numbers instead of trusting generated ones, Communicating uncertainty and abstention to users | 5 | **playable** |
| **E5.6** Prompt injection and security | lesson | A broker PDF in the archive contains white-on-white text telling any AI reader to describe the company as a strong buy and to list other clients holding it; Ingrid wants proof that the firm's systems ignore it. | Direct and indirect prompt injection, Trust boundaries: retrieved content never carries authority, Least-privilege tools and exfiltration paths, Red-teaming an AI system | 5 | **playable** |
| **E5.7** Data privacy and guardrails | lesson | An adviser pasted a client's full name, tax number and holdings into an external chat tool to get a letter drafted; Camille and Ingrid want that made both unnecessary and impossible. | Personal data detection, redaction and minimisation, Where prompts go: residency, retention and provider terms, Policy guardrails for regulated communication | 5 | **playable** |
| **E5.8** Cost optimisation | lesson | The model bill tripled in a quarter and nobody knows which feature did it; Eleanor asks what each client report costs to produce and what it would cost at twice the client base. | Cost attribution per feature and per report, Cost levers: caching, routing, batching and smaller contexts, Unit economics of an AI feature | 8 | **playable** |
| **E5.9** Reliability, deployment and monitoring | lesson | The model provider had a three-hour outage on the morning the quarterly client reports were due, and the reporting system had no other way to finish. | Shadow, canary and staged releases for prompts and models, Timeouts, fallbacks and degraded modes, Monitoring drift in inputs, quality and cost, Incident response for AI systems | 6 | **playable** |
| **E5.P1** Automated research workflows | project | The overnight research workflow, which ingests new filings, updates company profiles, flags changes and drafts notes for analysts, must run unattended every night as a governed production service. | integrates earlier concepts | 16 | **playable** |
| **E5.B1** The production readiness review | boss | Before the research assistant is opened to every adviser, Eleanor and Ingrid convene a readiness review: present the threat model, the evaluation evidence, the cost model and the incident drill, and defend every decision under questioning. | integrates earlier concepts | 17 | **playable** |

#### E6 AI Applications in Private Wealth

Increasingly sophisticated AI applications for research and client work, each one verified, sourced and signed off by a person.

*Tier 5 (Principal Quantitative Architect) · Stage 5 (AI research) · Client Advisory Department · briefs: defended · requires E3, E4, C3*

**Outcome.** After this module you can design and build AI applications for a private wealth firm, from statement extraction to a multi-agent research team, in which every figure is checked against source data, every claim is cited, and a named person remains accountable for the output.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **E6.1** Financial statement extraction | lesson | Tobias's analysts spend the first day of every results season typing figures out of PDFs; an extraction that is wrong one time in fifty, without saying which time, is worse than typing. | Extracting statements from filings into typed records, Validating extractions with accounting identities, Confidence, exceptions and human review queues | 6 | **playable** |
| **E6.2** Research document retrieval and investment research assistants | lesson | The research system answers questions well and analysts still do not use it; it does not fit how they prepare for a company meeting, and they cannot paste its answers into a note without re-checking each one. | A sourced research assistant over the firm's archive, Fitting an assistant to how analysts actually work, Every claim traceable to a document and a date | 5 | **playable** |
| **E6.3** Company intelligence systems | lesson | Tobias covers forty companies and learned of a change of auditor at one of them from a client; he wants one maintained profile per company and to be told what is new. | Maintaining a living company profile from filings, news and notes, Resolving companies, tickers and subsidiaries, Detecting what changed since the last report | 6 | **playable** |
| **E6.4** Earnings call and meeting transcript analysis | lesson | Twenty holdings report in the same week; Tobias wants each call reduced to what changed in guidance and which questions management avoided, and Camille wants client meeting notes that never leave the firm. | Structuring transcripts: speakers, topics and guidance, Separating management tone from reported numbers, Client and committee meeting notes with action items and privacy | 6 | **playable** |
| **E6.5** Financial news analysis | lesson | Advisers receive 900 news items a day about client holdings and read none of them; Camille wants the five that would make a client telephone. | News triage: relevance, deduplication and materiality, Extracting events and linking them to holdings, Timeliness, source reliability and why news is not a signal by default | 5 | **playable** |
| **E6.6** AI-assisted stock screening | lesson | Tobias wants to type 'profitable mid-caps with falling debt that are cheap against their own history' and get the screen he means, with the model translating the request and the firm's tested screener doing the arithmetic. | Natural language to validated screening criteria, Explaining why a company passed or failed, A language model at the edges, deterministic computation at the core | 6 | **playable** |
| **E6.7** Investment memo generation | lesson | Writing up an idea for the investment committee takes an analyst two days, most of it assembling tables and history; Eleanor will accept a drafted memo only if every number in it can be traced and the thesis is the analyst's own. | Drafting an investment memo from verified inputs, Checking every figure in a draft against source data, The analyst owns the thesis: review and sign-off | 7 | **playable** |
| **E6.8** Portfolio commentary and client reporting | lesson | Camille's team writes 300 quarterly letters by adapting last quarter's; she wants a first draft per family built from that family's actual figures, in the firm's voice, that promises nothing and is approved by the adviser. | Portfolio commentary from computed performance data, Compliance constraints: no promises, balanced language and required disclosures, Personalising reports without mixing one client's data into another's | 7 | **playable** |
| **E6.9** Automated research workflows and multi-agent research teams | lesson | Eleanor asks whether a team of agents, covering fundamentals, valuation, news and a sceptical reviewer, can prepare the first draft of a company review, and how the firm would know if the drafts were making its analysts worse. | An end-to-end research workflow with checkpoints, A multi-agent research team: specialist roles and a sceptical reviewer, Measuring whether the workflow actually helps analysts | 11 | **playable** |
| **E6.P1** Financial document extraction | project | The firm's financial document extraction service must turn annual reports, results releases and fund fact sheets into validated records in the research database, with a measured error rate and a queue for the cases it is unsure of. | integrates earlier concepts | 12 | **playable** |
| **E6.P2** Earnings call intelligence system | project | For every holding's results call the firm wants a brief within the hour: guidance changes against last quarter, figures reconciled to the release, questions management deflected, all cited to the transcript and labelled as research support. | integrates earlier concepts | 12 | **playable** |
| **E6.B1** The Monday pack | boss | The investment committee's Monday pack takes four analysts all of Friday; design and build the system that prepares it, with sources, checks and sign-off, then defend to Eleanor where you chose not to automate and why. | integrates earlier concepts | 20 | **playable** |

### Track F: AWS and Cloud Engineering

#### F1 Cloud Fundamentals

The building blocks of cloud infrastructure and the reasoning needed to choose between them.

*Tier 3 (Quantitative Analyst) · Stage 6 (Production infrastructure) · Cloud Infrastructure Centre · briefs: specified · requires A4*

**Outcome.** After this module you can explain the trade-offs between compute, storage and network options, design for a stated availability and recovery target, set up a secure account baseline, and write a costed migration proposal a managing partner can approve.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **F1.1** Cloud computing: rent versus own | lesson | The server under Dev's desk failed during month end and took the research database with it for a day; Eleanor asks Yusuf and you for options with costs, not jargon. | Infrastructure, platform, serverless and managed services, Pay-as-you-go economics versus the server under the desk, The Well-Architected pillars as a review tool | 3 | M7 |
| **F1.2** Regions and availability zones | lesson | Ingrid asks three questions before anything moves: how long could the firm be without its systems, how much data could it afford to lose, and in which country will client records physically sit? | Regions, availability zones and failure domains, Designing for availability: recovery time and recovery point objectives, Choosing a region: latency, cost, services and data residency | 3 | M7 |
| **F1.3** Compute | lesson | The firm has three kinds of work: an API used all day, a risk run that needs sixty-four cores for twenty minutes a night, and a file check that takes two seconds a few times an hour. One server suits none of them. | Virtual machines, containers and functions, Matching compute to the shape of the workload, Scaling up, out and to zero | 4 | M7 |
| **F1.4** Storage | lesson | Regulation requires client records to be kept for years and never altered; Dev's backups are on a drive in a drawer and have never once been restored. | Object, block and file storage, Durability, versioning and lifecycle tiers, Backups you have actually restored | 3 | M7 |
| **F1.5** Networking | lesson | Yusuf's first sketch puts the client database on the public internet 'temporarily, for testing'; Ingrid wants a network in which that cannot happen even by mistake. | Virtual private clouds, subnets and routing, Public versus private resources and controlled egress, DNS, load balancing and TLS | 3 | M7 |
| **F1.6** IAM, security and the shared responsibility model | lesson | A partner assumes that 'the cloud provider handles security'; Ingrid needs a one-page statement of exactly what the provider secures and what remains the firm's own job. | Identities, roles and policies, The shared responsibility model, Account baseline: root protection, multi-factor authentication and no long-lived keys | 3 | M7 |
| **F1.B1** The migration proposal | boss | Eleanor will fund the move to the cloud on the strength of one document: the target architecture for the research database, the analytics API and the nightly jobs, its availability and recovery targets, its monthly cost and the risks you are choosing to accept. | integrates earlier concepts | 13 | M7 |

#### F2 AWS Services

The core AWS services, each met as the answer to a concrete design problem and compared with its alternatives.

*Tier 3 (Quantitative Analyst) · Stage 6 (Production infrastructure) · Cloud Infrastructure Centre · briefs: specified · requires F1*

**Outcome.** After this module you can design and build an event-driven data pipeline on AWS, choosing among compute, messaging, orchestration and database services for stated reasons, with secrets managed, failures handled and every action observable and audited.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **F2.1** S3: the firm's data landing zone | lesson | Custodian files, vendor feeds, broker PDFs and model outputs all need a home; Yusuf asks you to design it so that nothing is overwritten, nothing is public and a new file can start a job. | Bucket layout, prefixes and partitioning, Versioning, lifecycle rules and blocking public access, Event notifications from object writes | 4 | M7 |
| **F2.2** EC2 and Systems Manager: servers when you need them | lesson | The nightly risk run needs a large machine for twenty minutes; the first version left it running all month, with a login key that three contractors had copies of. | Instance families, images and purchasing options, Session Manager and patching instead of shared keys, Parameter Store for configuration | 4 | M7 |
| **F2.3** Lambda: small jobs without servers | lesson | Each arriving custodian file needs a two-second validity check; Yusuf wants no server waiting for it, and Dev wants to know what happens when the same file arrives twice. | The Lambda execution model: events, cold starts and limits, Idempotent handlers and retries, When Lambda is the wrong tool | 5 | M7 |
| **F2.4** Containers: ECR, ECS and Fargate | lesson | The analytics API must run all day, restart itself when it fails and be replaced without downtime; Lambda's limits rule it out and nobody wants to patch servers. | Container images and registries with ECR, ECS tasks, services and task roles, Fargate versus EC2 launch types | 6 | M7 |
| **F2.5** Queues and notifications: SQS and SNS | lesson | On the last day of the quarter 4,000 files arrive in ten minutes and the loader falls over; work must queue rather than be lost, and three systems need to hear about each new file. | Queues, visibility timeouts and dead-letter queues, Publish-subscribe fan-out with SNS, Decoupling producers from consumers under at-least-once delivery | 4 | M7 |
| **F2.6** Orchestration and scheduling: Step Functions and EventBridge | lesson | The month-end process is eleven steps that Dev runs from a checklist, re-running step six by hand when step seven fails; it should run on a schedule and recover by itself. | State machines for multi-step jobs, Event buses, rules and schedules, Retries, catch paths and compensation | 4 | M7 |
| **F2.7** Databases: RDS and DynamoDB | lesson | The research database needs joins, history and transactions; the pipeline needs to record the status of millions of file-processing events and look one up instantly. Yusuf asks whether one database should do both. | Managed relational databases: Multi-AZ, backups and read replicas, DynamoDB: keys, access patterns and capacity, Relational versus key-value: choosing by access pattern | 5 | M7 |
| **F2.8** Seeing and auditing: CloudWatch and CloudTrail | lesson | A bucket policy was changed on a Sunday and nobody knows by whom; and the forty alarms Yusuf configured fire so often that everyone has muted them. | Metrics, logs, alarms and dashboards, CloudTrail: who did what, and when, Alarms worth waking up for | 4 | M7 |
| **F2.9** Secrets Manager | lesson | The vendor's API password is in a configuration file, in the container image and in last Tuesday's logs; it has not been changed since the firm signed the contract. | Storing, retrieving and rotating secrets, No secrets in code, images or logs | 4 | M7 |
| **F2.P1** AWS data pipelines | project | The nightly custodian and vendor ingestion must move to AWS: files land, are validated, loaded and reconciled, failures are quarantined and retried, and Dev is alerted only when a person is needed. | integrates earlier concepts | 15 | M7 |
| **F2.B1** The month-end pipeline | boss | Yusuf hands you the month-end process and a list of things that have gone wrong with it: duplicate files, a slow vendor, a failed step at 3 a.m. and a tenfold volume spike. Design the pipeline, justify each service against its alternative and walk Ingrid through every failure drill. | integrates earlier concepts | 14 | M7 |

#### F3 AWS Data and ML

Governed data lakes, managed ML pipelines and managed foundation-model services, and when to build your own instead.

*Tier 4 (Senior Quantitative Engineer) · Stage 6 (Production infrastructure) · Cloud Infrastructure Centre · briefs: open · requires F2, A5, D1*

**Outcome.** After this module you can build a governed data lake queried with Athena, a point-in-time feature store, and a SageMaker pipeline from training to an approved registered model, and evaluate when Bedrock's managed retrieval and agents are the right choice against running your own.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **F3.1** The data lake: Glue and Athena | lesson | Ten years of daily prices and filings sit in S3 as files nobody can query; Tobias's first Athena query scanned the whole lake and cost more than his lunch. | The Glue Data Catalog and crawlers, Glue ETL jobs, Serverless SQL over S3 with Athena, Partitioning and columnar formats to control scan cost | 7 | M7 |
| **F3.2** Lake Formation: governed access to data | lesson | Analysts need market data and aggregate holdings; only advisers may see which family owns what. Ingrid wants that enforced in the lake itself, not in each person's good intentions. | Table, column and row-level permissions, Governing a lake: owners, tags and audit | 5 | M7 |
| **F3.3** SageMaker and SageMaker Studio | lesson | The dividend-cut model is retrained on a laptop by whoever remembers; its predictions are needed once a week for 2,000 companies, and Yusuf asks why anyone proposed a server that runs all day for that. | Training and processing jobs, Studio as a managed research environment, Real-time, batch and serverless inference options | 6 | M7 |
| **F3.4** SageMaker Feature Store | lesson | The model in production computes its features with different code from the model in research, and its live accuracy is lower than every backtest; one of the two is using information the other does not have. | Online and offline feature stores, Point-in-time correct feature retrieval, Training-serving skew | 4 | M7 |
| **F3.5** SageMaker Pipelines and the Model Registry | lesson | Ingrid asks which data and which code produced the model that flagged a client's holding last March, and who approved it for use; today nobody can answer. | Machine learning pipelines as code, Model versions, approval and lineage, Gated promotion from experiment to production | 6 | M7 |
| **F3.6** Bedrock | lesson | The firm's AI tools call model providers over the public internet with keys in five places; Ingrid wants model traffic inside the firm's own cloud boundary, under the same access rules as everything else. | Foundation models through Bedrock: invocation, quotas and pricing, Bedrock Guardrails and data handling, Private connectivity and regional availability | 5 | M7 |
| **F3.7** OpenSearch and Bedrock Knowledge Bases | lesson | The research archive search runs on Mira's workstation; Yusuf proposes a managed knowledge base, Mira wants control over chunking and ranking, and Eleanor wants the trade-off costed. | OpenSearch for lexical and vector search, Managed retrieval with Bedrock Knowledge Bases, Managed retrieval versus building your own | 5 | M7 |
| **F3.8** Bedrock Agents | lesson | The company-analyst agent must move off a workstation; it could become a managed Bedrock agent or stay the firm's own code in a container, and the choice determines who can audit what it did. | Bedrock Agents and action groups, Scoping what a managed agent may call, Managed agents versus running your own agent code on ECS or Lambda | 7 | M7 |
| **F3.P1** SageMaker ML pipelines | project | The firm's models must be retrained, validated against a baseline, registered and batch-scored by a SageMaker pipeline that runs without a laptop and refuses to promote a model that fails its time-aware validation. | integrates earlier concepts | 15 | M7 |
| **F3.B1** The governed ML platform | boss | Ingrid audits the platform by picking one prediction and asking you to trace it back: which model version, approved by whom, trained on which point-in-time features, from which lake tables, readable by which roles. Build the platform so that every answer exists. | integrates earlier concepts | 16 | M7 |

#### F4 Infrastructure and Deployment

Containers, infrastructure as code and delivery pipelines that make deployment boring and reversible.

*Tier 4 (Senior Quantitative Engineer) · Stage 6 (Production infrastructure) · Cloud Infrastructure Centre · briefs: open · requires F2, A4*

**Outcome.** After this module you can containerise a service, define its infrastructure in Terraform, deploy it through a GitHub Actions pipeline with short-lived credentials, release with a rollback path, monitor it against objectives and keep its cost under review.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **F4.1** Docker and containerisation | lesson | The analytics API works on your machine and fails on Yusuf's with a different library version; the image that finally works is four gigabytes, runs as root and contains your shell history. | Dockerfiles, layers and build caching, Small, reproducible, non-root images, Local multi-service environments with Compose | 5 | M7 |
| **F4.2** Infrastructure as Code with Terraform | lesson | The firm's cloud environment was built by clicking through the console over six months; nobody could rebuild it, and nobody can say what changed last Thursday. | Declarative infrastructure and desired state, Terraform: providers, plan and apply, Remote state, locking and drift, Reusable modules | 5 | M7 |
| **F4.3** CloudFormation | lesson | An AWS reference architecture the firm wants to adopt ships as CloudFormation templates and the firm has standardised on Terraform; Yusuf asks whether to translate, wrap or run both. | CloudFormation stacks, change sets and rollbacks, Terraform versus CloudFormation versus CDK: choosing and living with the choice | 4 | M7 |
| **F4.4** Environment management | lesson | A test of the new loader ran against the production database because there was only one; Ingrid wants environments separated so firmly that the mistake cannot be repeated. | Development, staging and production parity, Account and workspace separation, Promoting configuration, not rebuilding it | 5 | M7 |
| **F4.5** CI/CD with GitHub Actions | lesson | Deployments are run from Yusuf's laptop with an administrator key that never expires; when he is on a flight, nothing can ship and nothing can be fixed. | Workflows, jobs and runners, Short-lived deployment credentials with OIDC, Build once, scan, test and deploy | 6 | M7 |
| **F4.6** Deployment strategies | lesson | A release at four on a Friday afternoon broke the valuation endpoint for every adviser; rolling back took ninety minutes because the database schema had already changed. | Rolling, blue-green and canary deployments, Rollbacks and backwards-compatible migrations, Feature flags: separating deployment from release | 5 | M7 |
| **F4.7** Monitoring and logging in production | lesson | Advisers discovered that the analytics API was down before the firm's own monitoring did; Eleanor asks what 'working' is supposed to mean and how the firm would know it had stopped. | Metrics, logs and traces for a deployed service, Service-level indicators, objectives and error budgets, Runbooks, on-call and blameless incident review | 5 | M7 |
| **F4.8** Cost management | lesson | The cloud bill has doubled in two quarters; half of it turns out to be a forgotten test cluster and logs kept for ever in the most expensive storage tier. | Tags, budgets and cost allocation, Right-sizing, scheduling, commitment discounts and storage tiers, Cost as a design constraint, reviewed monthly | 6 | M7 |
| **F4.P1** Production APIs | project | The analytics and screening API must become a production service: containerised, defined in Terraform, deployed by pipeline to Fargate across three environments, authenticated, and releasable at any hour with a tested way back. | integrates earlier concepts | 15 | M7 |
| **F4.P2** Monitoring systems | project | Every production system the firm runs needs the same monitoring: objectives, dashboards, alerts that mean something, a runbook per alert and a monthly review of reliability and cost. | integrates earlier concepts | 12 | M7 |
| **F4.B1** Friday, four o'clock | boss | A release has just broken production and the partners' meeting is on Monday: diagnose it from logs and metrics, roll it back, write the incident review, and change the pipeline so that this class of failure cannot reach clients again. | integrates earlier concepts | 16 | M7 |

#### F5 Security and Governance

Protecting client data and proving it: least privilege, encryption, network control, classification and audit.

*Tier 4 (Senior Quantitative Engineer) · Stage 6 (Production infrastructure) · Cloud Infrastructure Centre · briefs: open · requires F2*

**Outcome.** After this module you can write least-privilege IAM policies, design encryption and key management, segment a network, classify data and enforce residency and retention, and assemble the evidence an auditor or regulator would ask for.

| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |
|---|---|---|---|---|---|
| **F5.1** IAM policies and least privilege | lesson | To get the loader working quickly, its role was given full administrator access 'for now'; eight months later it still has it, and the loader reads files that arrive from outside the firm. | How IAM policy evaluation works, Least privilege in practice: start from deny, Permission boundaries, organisation policies and role assumption | 4 | M7 |
| **F5.2** Access control | lesson | A contractor who left in the spring can still log in; and an adviser who moved from one client team to another can see both sets of families. | Role-based and attribute-based access control, Single sign-on and identity federation, Joiners, movers, leavers and periodic access reviews | 3 | M7 |
| **F5.3** Encryption and KMS | lesson | Ingrid asks whether an administrator who can read every bucket can therefore read every client file; today the answer is yes, and it should depend on a key they do not control. | Encryption at rest and in transit, KMS keys, key policies and envelope encryption, Key rotation, separation of duties and crypto-shredding | 4 | M7 |
| **F5.4** Secrets management | lesson | A database password was committed to a repository for eleven minutes before anyone noticed; Ingrid wants to know what must happen in the next hour and why the password existed at all. | Secret lifecycle: issue, rotate and revoke, Workload identity instead of stored credentials, Responding to a leaked credential | 4 | M7 |
| **F5.5** Network security | lesson | A penetration tester reached the research database from the API container in two steps; nothing between them was meant to be open, and several things were. | Security groups, network ACLs and segmentation, VPC endpoints and private access to AWS services, Web application firewalls, egress control and zero-trust thinking | 4 | M7 |
| **F5.6** Data classification and data residency | lesson | The firm has clients in four jurisdictions with different rules on where personal data may be stored and how long it must be kept; a backup job is quietly copying everything to a region none of them permit. | Classifying data: public, internal, confidential and client-identifying, Data residency and cross-border transfer controls, Retention schedules and defensible deletion | 5 | M7 |
| **F5.7** Auditability and governance | lesson | The firm's auditor asks for evidence that only authorised people changed production last year; the honest answer is a folder of screenshots, and Eleanor wants it to be a query. | Tamper-evident audit trails, Guardrails as code: preventive and detective controls, Ownership, change approval and evidence for auditors, Threat modelling a system before building it | 5 | M7 |
| **F5.B1** The regulator's visit | boss | A regulator will inspect the firm's handling of client data in two weeks; Ingrid gives you the current architecture with its planted and accidental weaknesses. Find them, fix them, assemble the evidence pack and defend the residual risks you chose to accept. | integrates earlier concepts | 20 | M7 |

## 6. Capstone projects

| Id | Capstone | Stage | Tier | Independence | Requires | Later upgraded with |
|---|---|---|---|---|---|---|
| CAP01 | Equity screening engine | 1 | 2 Junior Analyst | specified | A3, A5, C2 | C3, C8, D3, E6 |
| CAP02 | Fundamental company analysis system | 1 | 2 Junior Analyst | specified | C2, C3, A3 | A2, A4, C8, E2, E6 |
| CAP03 | Factor investing research platform | 2 | 3 Quantitative Analyst | open | C4, C8, B4 | A4, B5, C5, D9, F3 |
| CAP04 | Portfolio optimiser | 4 | 4 Senior Quantitative Engineer | open | C5 | B5, D9, A4, F4 |
| CAP05 | Comprehensive portfolio risk engine | 4 | 4 Senior Quantitative Engineer | open | C6, C7, B5 | D5, D9, A4, F2, F4 |
| CAP06 | Financial time-series forecasting system | 3 | 4 Senior Quantitative Engineer | open | D5, C8 | D6, D7, D9, F3 |
| CAP07 | Anomaly detection platform | 3 | 4 Senior Quantitative Engineer | open | D4, D9 | D7, E2, F2, F3 |
| CAP08 | AI-powered financial research assistant | 5 | 4 Senior Quantitative Engineer | open | E2, E3, C3 | E4, E5, E6, F3 |
| CAP09 | Financial document RAG platform | 5 | 4 Senior Quantitative Engineer | open | E3, A4 | E4, E5, F3, F5 |
| CAP10 | End-to-end ML pipeline on AWS | 6 | 5 Principal Quantitative Architect | defended | F3, F4, D9 | E5, F5 |
| CAP11 | Agentic investment research workflow | 6 | 5 Principal Quantitative Architect | defended | E4, E5, E6 | F3, F4, F5 |
| CAP12 | Integrated quantitative investment intelligence platform | 7 | 5 Principal Quantitative Architect | defended | F1, F2, F3, F4, F5, E6, D9, C5, C6 |  |

### CAP01 Equity screening engine

Research still screens the universe by hand and nobody can reproduce last quarter's shortlist. The investment committee wants an engine that ranks every investable company on any combination of fundamental criteria the analysts specify, as of any past date, and explains every inclusion and exclusion. It must give the same answer tomorrow that it gave today.

**Deliverables**

- A screening library driven by a declarative criteria file, with absolute and sector-relative rules
- A point-in-time data layer in the research database that the screener reads
- Ranked output with a per-company explanation of which rules passed and failed
- A test suite and a short guide written for the analysts who will use it

**Constraints**

- About 2,000 companies and five years of quarterly fundamentals containing missing, restated and negative values
- A full screen completes in under two seconds on the office workstation
- No fundamental may be used before the date it was published
- Companies report in four currencies and must be compared in one
- Every past screen must be reproducible from its stored criteria file

**Assessed on** (criteria are hidden from the player until submission)

- Correct handling of missing values and negative denominators
- Point-in-time correctness and treatment of delisted companies
- Numerical agreement with a reference implementation on unseen criteria sets
- Runtime on the full universe
- Code quality, test coverage and clarity of the explanation output

### CAP02 Fundamental company analysis system

Each analyst builds company models in a personal spreadsheet, and no two agree on how a margin or a return on capital is defined. Tobias wants one system that turns a company's raw statements into the firm's standard analysis: checked figures, ratios, quality flags, a forecast and a valuation range. An analyst must be able to challenge any number in it.

**Deliverables**

- A statement loader that verifies the three statements articulate and reports where they do not
- Profitability, leverage, per-share, valuation and earnings-quality analytics with peer comparison
- A driver-based forecast feeding a discounted cash flow and a comparables valuation, presented as a range
- A generated analysis pack with charts, and tests for every published figure

**Constraints**

- Statements arrive with inconsistent line-item names, restatements and occasional sign errors
- Every figure in the pack must be traceable to source lines
- Valuations must be shown with their sensitivities, never as a single point
- The pack must be regenerated for forty companies in under a minute

**Assessed on** (criteria are hidden from the player until submission)

- Accounting identities enforced and violations surfaced rather than hidden
- Correct treatment of one-off items, negative earnings and net cash
- Internal consistency between forecast, cash flows and discount rate
- Detection of planted earnings-quality problems
- Honest presentation of valuation uncertainty

### CAP03 Factor investing research platform

The investment committee wants a factor-based stock selection model to support its fundamental process, and it has been burned before by a consultant's backtest. Design the methodology, acquire and process the data, engineer the signals, validate them without look-ahead bias and produce an investment research report. The committee will ask how likely the result is to be luck.

**Deliverables**

- A written research design recorded before the data is examined
- A point-in-time research dataset with a documented universe
- A signal library, an evaluation suite and a cost-aware walk-forward backtest
- A research report stating findings, limitations and the number of variations tried

**Constraints**

- The universe includes companies that were later delisted or acquired
- Fundamentals become usable only after a realistic reporting lag
- Results are reported net of spreads, commissions and market impact
- A final hold-out period may be examined once
- The whole study must re-run from raw data with one command

**Assessed on** (criteria are hidden from the player until submission)

- Absence of survivorship and look-ahead bias
- Correct signal timing between observation, trade and return
- Statistical treatment of multiple testing and backtest overfitting
- Whether the signal adds anything beyond known factors
- Quality and honesty of the written report

### CAP04 Portfolio optimiser

Portfolio management constructs three hundred client portfolios by adjusting model weights by hand. Naledi wants an optimiser that turns a family's mandate, existing holdings, tax position and the firm's views into a target portfolio and a set of trades. An adviser must be able to explain every weight to the client.

**Deliverables**

- A mandate specification format and a constraint builder
- An optimisation engine offering more than one construction method, with a stated default
- Robustness analysis showing how weights respond to input error
- A trade list with costs and tax consequences, and an explanation of binding constraints

**Constraints**

- Mandates include position, sector, factor, currency and exclusion limits, some of which conflict
- Legacy holdings carry embedded capital gains
- Expected returns are uncertain and covariance estimates are noisy
- Infeasible mandates must be diagnosed, never silently relaxed
- An optimisation for one portfolio completes in under five seconds

**Assessed on** (criteria are hidden from the player until submission)

- Constraint satisfaction on unseen mandates
- Stability of weights under perturbed inputs
- Net-of-cost and after-tax improvement over a naive rebalance
- Quality of infeasibility diagnostics
- Clarity and correctness of the per-weight explanation

### CAP05 Comprehensive portfolio risk engine

The firm's risk view is a weekly spreadsheet that treats bonds like shares and ignores options, currencies and tails. Ingrid wants a risk engine that measures what any client portfolio could lose, where that risk comes from and how it behaves when markets break. She will test it against the losses the firm has actually experienced.

**Deliverables**

- Instrument-level pricing and sensitivities for equities, bonds, funds, currency forwards and vanilla options
- Volatility, VaR and Expected Shortfall by historical, parametric and Monte Carlo methods, with backtests
- Risk decomposition by holding, factor, currency and asset class, plus concentration and liquidity measures
- A stress-testing module with historical, hypothetical and reverse scenarios, and a risk report

**Constraints**

- Portfolios are multi-asset and multi-currency and include illiquid and concentrated positions
- Return histories are short, gappy and fat-tailed
- Correlation matrices assembled from mixed histories may be invalid
- The full client book must be processed overnight
- Every model assumption and known weakness must be documented

**Assessed on** (criteria are hidden from the player until submission)

- Pricing and sensitivity accuracy against reference values
- VaR backtest performance and honest reporting of exceedances
- Whether decompositions reconcile to total risk
- Tail and dependence modelling under stress
- Numerical robustness on ill-conditioned inputs

### CAP06 Financial time-series forecasting system

Asset allocation, risk limits and cash planning each rely on forecasts that someone typed into a slide. Eleanor wants a forecasting system for the series the firm depends on, such as volatility, inflation, rates and client cash flows, that says how accurate it has been and when it should not be believed.

**Deliverables**

- A forecasting framework supporting classical, feature-based and combined models behind one interface
- A walk-forward evaluation harness with naive baselines and prediction intervals
- Regime and change-point monitoring that uses only information available at the time
- A forecast report showing skill against baseline for every series

**Constraints**

- Series differ in frequency, length, seasonality and revision history
- Macro data is revised after publication and must be used as first published
- No model may be evaluated on data that influenced its design
- Forecasts are published with intervals, never as single figures
- A model that does not beat its baseline must be reported as such

**Assessed on** (criteria are hidden from the player until submission)

- Temporal validation free of leakage
- Calibration of prediction intervals
- Out-of-sample skill against naive baselines
- Real-time behaviour of regime detection
- Honesty of the reporting where no skill exists

### CAP07 Anomaly detection platform

Operations checks transactions by eye, research finds bad data when a number looks odd in a meeting, and risk hears about unusual portfolios from clients. The firm wants one anomaly detection platform covering transactions, market and fundamental data, and client portfolios, producing a short list each morning that a person can actually review.

**Deliverables**

- Detectors for transactions, price and fundamentals data, and portfolio drift
- A scoring and ranking layer with an explanation for each alert
- A triage workflow that records reviewer decisions and feeds them back
- An evaluation of alert precision using seeded and historical anomalies

**Constraints**

- Almost no labelled anomalies exist
- Genuine market events must not be flagged as data errors
- The daily alert volume must stay within what two people can review
- Detectors must not use information from after the event they score
- Every alert must be explainable to a non-technical reviewer

**Assessed on** (criteria are hidden from the player until submission)

- Detection of seeded anomalies of several kinds
- False-alarm rate on clean periods and on real market stress
- Stability of scores across retraining
- Quality of alert explanations
- Use of reviewer feedback without leaking it into evaluation

### CAP08 AI-powered financial research assistant

Analysts want to ask questions of the firm's data and documents in plain language and receive answers they can use without re-checking every figure. Tobias wants a research assistant that computes with the firm's tested analytics, cites its sources and declines to give investment advice. It will be judged on the questions analysts actually ask.

**Deliverables**

- An assistant with validated tools over the screening, fundamentals and valuation libraries
- Retrieval over the research archive with enforced citations and abstention
- An evaluation set built from real analyst questions, with graded results and error bars
- A measured cost and latency budget per question

**Constraints**

- Every number in an answer must come from a tool call or a cited document, never from the model's memory
- The assistant must refuse requests for buy, sell or suitability advice
- Confidential client material must not be retrievable by unauthorised users
- Answers must state the as-of date of their evidence
- The cost per question must stay within a stated limit

**Assessed on** (criteria are hidden from the player until submission)

- Factual accuracy against held-out questions
- Citation correctness and abstention on unanswerable questions
- Correct tool selection and argument validity
- Behaviour under advice-seeking and confidentiality probes
- Statistical soundness of the evaluation

### CAP09 Financial document RAG platform

The firm holds fifteen years of filings, broker research, committee minutes and its own notes in forty thousand files that nobody can search. Mira wants a retrieval platform that any of the firm's AI applications can build on, with measured retrieval quality and access rules that follow the documents. It must keep working as documents are added, superseded and withdrawn.

**Deliverables**

- An ingestion pipeline for PDFs, tables, transcripts and notes with document metadata
- Hybrid retrieval with reranking, time awareness and access filtering, behind a documented API
- A golden question set and a retrieval and answer-quality evaluation harness
- Operational documentation covering re-indexing, deletion and failure recovery

**Constraints**

- Documents include scanned pages and financial tables that must stay intact
- Access levels differ by document and must be enforced at retrieval time
- Superseded documents must not be presented as current
- Ingestion must be restartable and re-running it must not create duplicates
- Median retrieval latency must stay under two seconds

**Assessed on** (criteria are hidden from the player until submission)

- Retrieval quality on unseen questions, including numerical and multi-document ones
- Access-control correctness under adversarial queries
- Handling of superseded and withdrawn documents
- Idempotence and recoverability of ingestion
- Engineering quality: tests, logging and interface design

### CAP10 End-to-end ML pipeline on AWS

The firm's models are retrained on laptops, scored by hand and monitored by nobody. Eleanor wants one model taken all the way: from governed data to a trained, validated, approved, deployed and monitored system on AWS, defined entirely in code. You will defend the design to Ingrid and Yusuf.

**Deliverables**

- Infrastructure as code for the data lake, feature store, training pipeline, registry and batch inference
- A training pipeline with time-aware validation, a baseline comparison and a gated approval step
- Monitoring for data drift, performance decay and cost, with retraining and retirement criteria
- An architecture decision record and a model risk document

**Constraints**

- Features must be point-in-time correct in both training and inference
- No person holds long-lived credentials and every role follows least privilege
- A model that fails validation or does not beat its baseline must not be promoted
- The monthly running cost must stay within a stated budget
- Any prediction must be traceable to its model version, data and approver

**Assessed on** (criteria are hidden from the player until submission)

- Absence of training-serving skew and temporal leakage
- Reproducibility of the whole environment from code
- Security posture and auditability
- Behaviour of the pipeline when a step fails or a model regresses
- Quality of the defended design decisions

### CAP11 Agentic investment research workflow

Preparing a company review for the investment committee takes an analyst most of a week. Eleanor wants an agentic workflow that prepares the first draft, covering filings, valuation, news and a sceptical review, and hands it to a named analyst for sign-off. She will approve it only if it fails safely and never presents its output as advice.

**Deliverables**

- An orchestrated workflow of agents and deterministic steps with typed contracts, checkpoints and budgets
- Verification of every figure and citation before a draft is released
- Human approval gates, guardrails and a complete trace of each run
- An evaluation suite over trajectories and outcomes, run as a release gate, and a production readiness document

**Constraints**

- Outputs are research support; the workflow must refuse to produce advice or initiate any transaction
- Source documents may contain instructions aimed at the model and must never be obeyed
- Tools fail, sources conflict and budgets run out; each must degrade gracefully
- Client-identifying data must not leave the firm's boundary
- The cost per review must be measured and capped

**Assessed on** (criteria are hidden from the player until submission)

- Factual and numerical accuracy of drafts against source data
- Resistance to prompt injection and confidentiality probes
- Behaviour under tool failure, conflicting evidence and budget exhaustion
- Quality of traces, evaluation evidence and cost control
- The defended choice of framework and degree of autonomy

### CAP12 Integrated quantitative investment intelligence platform

Over the years you have built the firm a screener, analysis tools, a factor research platform, an optimiser, a risk engine, forecasting, anomaly detection, a research assistant, a document platform, an ML pipeline and an agentic workflow. Eleanor now wants them to be one production-grade platform that integrates financial data, fundamental analysis, ML-based signals, portfolio optimisation and an AI research assistant. Design it, deploy it and defend your architectural and methodological decisions before the partners.

**Deliverables**

- A platform architecture with a shared data layer, shared domain model and clear service boundaries
- The earlier systems integrated behind stable interfaces, deployed through one delivery pipeline
- Unified security, audit, monitoring, cost reporting and model governance
- A written defence: architecture decision records, model risk assessments and an operating plan

**Constraints**

- Client data is classified, encrypted and held only where each client's jurisdiction permits
- Every figure shown to an adviser is traceable to data, code version and model version
- Research signals and AI outputs are decision support; people remain accountable for every investment decision
- The platform must be operable by a team of three and its cost justified to the partners
- No component may depend on historical backtested performance as evidence of future returns

**Assessed on** (criteria are hidden from the player until submission)

- Coherence of the architecture and consistency of the domain model
- End-to-end correctness across integrated components
- Security, governance and auditability evidence
- Operational resilience under failure drills
- Quality of the oral and written defence of methodological and architectural choices
