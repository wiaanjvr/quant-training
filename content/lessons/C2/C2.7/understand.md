# Financial statement analysis

Tobias covers forty-two companies: everything in the research universe except the banks, insurers,
property companies and utilities, which have analysts of their own. He cannot read forty-two annual reports
every March. What he wants is a reading list: the three companies whose economics **changed most**, judged
against their **own history** and against their **peers**, so that his week goes on the filings that matter.

Three techniques make the list, and one rule keeps it honest.

## Common-size statements

A company with GBP 4 billion of revenue and one with ZAR 300 million cannot be compared line by line. Divide
every line by a measure of size and they can:

$$
\text{common-size line} = \frac{\text{line}}{\text{revenue}} \quad \text{(income statement)}, \qquad
\frac{\text{line}}{\text{total assets}} \quad \text{(balance sheet)}
$$

The income statement in common size is a set of margins: cost of sales per unit of revenue, operating
expenses per unit of revenue, and so on, as decimals. The balance sheet in common size shows how the assets
are made up and how they are financed. Both are in no currency at all, which is the point.

```python
money = [c for c in income.columns if c.endswith("_m") and not c.startswith("shares")]
common = income[money].div(income["revenue_m"], axis=0)
```

Mind the units: `shares_weighted_m` and `shares_year_end_m` end in `_m` because they are in millions, but
they are share counts, not money, and a share count divided by revenue means nothing.

Tamar Homeware shows why this matters. Its inventory was 11.6% of total assets in FY2021 and 17.8% in FY2025.
In the raw statements that is just "inventory went up", which it would in any growing company. In common
size it is a change in the shape of the business.

## Against its own history

A margin of 0.12 is good for a retailer and poor for a software house. What the monitor wants is **change**:
where is the company now, against where it usually is?

$$
\Delta_{\text{own}} = m_T - \bar m_{\text{before}}
$$

where $m_T$ is the measure in the latest year $T$ and $\bar m_{\text{before}}$ its average over the earlier
years. A change of 0.03 in a margin is three percentage points: the firm writes it as a decimal, like every
other rate. For year-on-year steps within each company, `groupby("ticker")[column].diff()` subtracts each
year from the one before it, and never one company from another.

## Against its peers

A steelmaker whose margin fell three points in a year when steel prices fell has told you about steel, not
about itself. Subtract what happened to the sector:

$$
\Delta_{\text{relative}} = \Delta_{\text{own}} - \operatorname{median}_{\text{sector}}\left(\Delta_{\text{own}}\right)
$$

The median, not the mean: with six companies a sector, one company's write-down would move a mean by a sixth
of its size, and every one of its peers would appear to have improved. Ranking companies by the size of
$|\Delta_{\text{relative}}|$, largest first, gives the reading list. The same machinery works for any measure;
this lesson uses four:

| Measure | Definition |
|---|---|
| gross margin | `gross_profit_m` / `revenue_m` |
| operating margin | `operating_profit_m` / `revenue_m` |
| net margin | `net_income_m` / `revenue_m` |
| ROIC | NOPAT / (`total_equity_m` + `short_term_debt_m` + `long_term_debt_m` - `cash_m`), as in C2.4 |

ROIC is defined as in lesson C2.4: NOPAT is operating profit times $(1 - t)$, where $t$ is the effective tax
rate (`tax_expense_m` / `pre_tax_income_m`, and 0 when there is no pre-tax profit), over year-end invested
capital (equity plus net debt). It is undefined when invested capital is not positive, and each margin is
undefined when revenue is not positive.

## Point in time: what was known when

Fiscal years end on 31 December, but the accounts take time to audit and publish. The firm's convention:

> FY $t$ accounts are published, and become known, on **1 March of year $t + 1$**. Before that date only
> FY $t - 1$ is known.

| On this date | Latest fiscal year known |
|---|---|
| 28 February 2026 | FY2024 |
| 1 March 2026 | FY2025 |
| 29 February 2024 | FY2022 |

Using a number before it was published is **look-ahead bias**. It is the most common way for a backtest to
look prophetic: a screen run "as of" January 2026 on FY2025 profits is using information nobody had in
January 2026. The rule must hold on every date, including awkward ones. 1 March 2025 was a Saturday, so the
first trading day on which FY2024 was known was Monday 3 March; 29 February 2024 still belonged to the FY2022
world.

```python
from datetime import date

def latest_known_year(as_of):
    """The latest fiscal year whose accounts are known on `as_of`."""
    return as_of.year - 1 if as_of >= date(as_of.year, 3, 1) else as_of.year - 2
```

Real data adds **restatements**: a company corrects last year's figures in this year's report. A
point-in-time database keeps every version with the date it was published, and an analysis on a past date
uses the version known then, however wrong it later proved. The firm's statements have no restatements, but
the rule is the same: the question is never "what were the figures?" but "what did we know on the day?"

## The caveat

The companies at the top of the list changed most; that is all the list says. An impairment can move an
operating margin by thirty points without moving a pound of cash, and a loss-maker narrowing its losses can
rank as one of the biggest improvers in its sector. The monitor decides what Tobias reads first. Reading it
decides what the change means.
