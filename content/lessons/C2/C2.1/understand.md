# The income statement

Tamar Homeware (TMH) sold USD 1,203.22 million of homewares in FY2025, 14% more than the year before. Tobias
does not want to know whether it grew. He wants to know whether it is becoming a **better** business as it
grows, and that question is answered by ratios, not by the size of the top line.

## From revenue to net income

The income statement runs from what customers paid to what is left for shareholders, one deduction at a time.
In `income_statement.csv` there is one row per company and fiscal year (years end on 31 December), and money
is in millions of the company's listing currency: the `_m` suffix.

| Column | TMH FY2025 (USD m) | What it is |
|---|---:|---|
| `revenue_m` | 1,203.22 | sales to customers |
| `cost_of_sales_m` | 683.44 | what the goods sold cost to buy or make |
| `gross_profit_m` | 519.78 | revenue less cost of sales |
| `operating_expenses_m` | 363.11 | staff, rent, marketing, research expensed |
| `other_operating_income_m` | 0.00 | one-off operating gains, such as selling a business |
| `ebitda_m` | 156.67 | earnings before interest, tax, depreciation, amortisation and impairment |
| `depreciation_amortisation_m` | 59.76 | the cost of assets wearing out, spread over their lives |
| `impairment_m` | 0.00 | write-downs of assets that will not earn what was paid for them |
| `operating_profit_m` | 96.91 | operating profit, also called EBIT |
| `interest_expense_m` | 15.65 | the cost of borrowing |
| `pre_tax_income_m` | 81.26 | profit before tax |
| `tax_expense_m` | 17.63 | income tax |
| `net_income_m` | 63.63 | profit after tax, the shareholders' |

Every subtotal is an identity, and the file obeys them exactly:

$$
\begin{aligned}
\text{gross profit} &= \text{revenue} - \text{cost of sales} \\
\text{EBITDA} &= \text{gross profit} - \text{operating expenses} + \text{other operating income} \\
\text{EBIT} &= \text{EBITDA} - \text{depreciation and amortisation} - \text{impairment} \\
\text{net income} &= \text{EBIT} - \text{interest} - \text{tax}
\end{aligned}
$$

A statement whose subtotals do not add up has a typo or a missing line, and nothing computed from it can be trusted.

## Margins: profit per unit of revenue

A margin divides a profit line by revenue, so a large company and a small one can be compared, and so can one
company in two different years:

$$
\text{gross margin} = \frac{\text{gross profit}}{\text{revenue}}, \qquad
\text{operating margin} = \frac{\text{EBIT}}{\text{revenue}}, \qquad
\text{net margin} = \frac{\text{net income}}{\text{revenue}}
$$

and the EBITDA margin likewise. Each margin is a decimal: 0.08 means 8 cents of profit per unit of revenue.

```python
import pandas as pd

income = pd.read_csv("income_statement.csv")
tmh = income[income["ticker"] == "TMH"].set_index("fiscal_year")
operating_margin = tmh["operating_profit_m"] / tmh["revenue_m"]   # one value per year
```

The gross margin tells you about pricing and buying; the operating margin adds the cost of running the
business; the net margin adds financing and tax. When they move apart, the gap tells you where the change is.

| TMH | FY2021 | FY2025 |
|---|---:|---:|
| gross margin | 0.4320 | 0.4320 |
| operating margin | 0.0807 | 0.0805 |
| net margin | 0.0541 | 0.0529 |

## Growth rates

Year-on-year growth compares each year with the one before: $g_y = \text{revenue}_y / \text{revenue}_{y-1} - 1$.
In a table holding many companies, compare each company only with itself, which means grouping before shifting:

```python
income = income.sort_values(["ticker", "fiscal_year"])
growth = income.groupby("ticker")["revenue_m"].pct_change()   # NaN in each company's first year
```

Without the `groupby`, the first year of one company is compared with the last year of the company above it.

Over several years, the **compound annual growth rate** is the constant rate that turns the first value into
the last:

$$
\text{CAGR} = \left(\frac{V_{\text{last}}}{V_{\text{first}}}\right)^{1/n} - 1
$$

where $n$ is the number of years **between** them. FY2021 to FY2025 is four years of growth, not five. TMH's
revenue went from 909.15 to 1,203.22, a CAGR of 0.0726. Growth rates compound, as A1 showed: the average of the
four yearly rates (0.0734) is not the same number.

A growth rate needs a positive starting value. When EBITDA goes from -248.18 to -255.11 the arithmetic says
+0.028, yet the loss got deeper. CAGR from or to a loss is undefined: report it as missing, never as a number.

## EBITDA: use and abuse

EBITDA is popular because it compares businesses before their financing (interest), their tax position and
their accounting choices about asset lives. It is a reasonable first look at operating earnings.

It is also the line most often used to flatter:

- **Depreciation is a real cost.** A utility must replace its pipes and a retailer its shop fittings. A
  business that spends heavily on assets looks better on EBITDA than on EBIT.
- **Impairments vanish.** Sable Therapeutics' FY2025 EBITDA rose 13% while a 2,177.51m impairment turned its
  operating profit into a loss of 809.68m.
- **One-off gains can sit inside it.** A disposal gain in `other_operating_income_m` lifts EBITDA once and
  never again.
- **"Adjusted" EBITDA** is whatever management chose to add back. Read the list of add-backs.
- **EBITDA is not cash.** Customers who have not paid, stock on shelves and new equipment all consume cash that
  EBITDA never sees. Lesson C2.3 shows how much.

## The analyst's layout

The file is tidy: one row per company-year. Analysts read a statement the other way, lines down the side and
years across. That is a transpose:

```python
view = tmh[["revenue_m", "ebitda_m", "operating_profit_m"]].T   # rows: lines; columns: fiscal years
```

## Caveats

Banks and insurers (sector Financials) use a simplified version of this template: revenue is their total
operating income and there is no cost of sales, so their gross margin is always 1.0 and their EBITDA is a
model quantity no analyst would use. Exclude them, or say so, when you compare margins across sectors.

And a margin that held steady for five years is a description of those five years. It is evidence about
how the business has worked, not a promise about how it will.
