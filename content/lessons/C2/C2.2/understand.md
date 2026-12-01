# The balance sheet

Mersey Grid (MSG), a South African power network, trades on a price-to-earnings ratio of 9.5, the lowest of
the six utilities the firm follows. Cheap on earnings. But earnings belong to shareholders only after the
lenders have been paid, and Tobias wants to know how much debt stands in front of the shareholders before
he believes the word "cheap".

## A photograph, not a film

The income statement covers a year. The balance sheet is a photograph taken at the year end, 31 December:
what the company owns (assets), what it owes (liabilities), and the difference, which belongs to the
shareholders (equity).

$$
\text{total assets} = \text{total liabilities} + \text{total equity}
$$

It always balances, because equity is defined as whatever is left. `balance_sheet.csv` has one row per
company and year end, from FY2020 (the opening balance sheet) to FY2025, in millions of the listing currency.

| Group | Columns | MSG FY2025 (ZAR m) |
|---|---|---:|
| current assets (cash within a year) | `cash_m`, `receivables_m`, `inventory_m`, `other_current_assets_m` | 3,899.23 |
| non-current assets | `property_plant_equipment_m`, `intangible_assets_m`, `other_non_current_assets_m` | 58,015.97 |
| current liabilities (due within a year) | `payables_m`, `short_term_debt_m`, `other_current_liabilities_m` | 10,761.59 |
| non-current liabilities | `long_term_debt_m`, `other_non_current_liabilities_m` | 36,956.90 |
| equity | `share_capital_m` (money shareholders put in), `retained_earnings_m` (profits kept) | 14,196.71 |

Every group has a total column (`total_current_assets_m`, `total_assets_m` and so on), and each total is the
sum of its lines. Equity is share capital plus retained earnings. A file whose totals do not add up has an
error somewhere, and should stop the analysis until someone finds it.

## Working capital

Accountants call current assets minus current liabilities **net current assets**. Analysts usually want
something narrower: the cash tied up in running the business day to day.

$$
\text{working capital} = \text{receivables} + \text{inventory} - \text{payables}
$$

Customers who have not yet paid and stock on the shelves are cash the company has spent and not yet got
back; suppliers who have not yet been paid are cash it is holding on their behalf. Cash and debt are left
out on purpose: they belong in net debt, and counting them twice would muddle both. (Mersey Grid's net
current assets are negative, -6,862.36m, almost entirely because of short-term debt; its working capital
is a modest +651.63m.)

The same idea in days, on the firm's convention of year-end balances and a 365-day year:

| Measure | Formula | Reads as |
|---|---|---|
| receivable days (DSO) | receivables / revenue x 365 | how long customers take to pay |
| inventory days (DIO) | inventory / cost of sales x 365 | how long stock sits before it is sold |
| payable days (DPO) | payables / cost of sales x 365 | how long the company takes to pay suppliers |

Tamar Homeware's inventory days went from 63 to 103 between FY2021 and FY2025. Lesson C2.3 shows what that
did to its cash.

## Debt and net debt

$$
\text{total debt} = \text{short-term debt} + \text{long-term debt}, \qquad
\text{net debt} = \text{total debt} - \text{cash}
$$

Net debt is what the company would still owe if it used all its cash to repay lenders. Negative net debt
is **net cash**. Mersey Grid's FY2025 net debt was 42,792.50m: about 4.7 times the 9,050.2m stock-market
value of all its shares. Leases, provisions and pension deficits also behave like debt; in this data they
sit inside `other_non_current_liabilities_m` and cannot be separated, so the net debt here is a floor.

## Leverage ratios

Net debt only means something next to what services it:

| Ratio | Formula | MSG FY2021 | MSG FY2025 |
|---|---|---:|---:|
| debt to equity | total debt / total equity | 2.39 | 3.08 |
| net debt to EBITDA | net debt / EBITDA | 6.61 | 7.78 |
| interest cover | operating profit (EBIT) / interest expense | 1.76 | 1.49 |

Net debt to EBITDA is roughly how many years of operating earnings it would take to repay the debt, if
nothing else needed paying. Interest cover says how many times operating profit pays the interest bill. At
1.49, operating profit could fall by a third ($1 - 1/1.49 = 0.33$) before it no longer covered the interest.
Lenders write these ratios into loan agreements as **covenants**: limits that, once breached, let them
demand repayment or better terms.

The ratios need both statements, so the tables are merged on company and year:

```python
balance = pd.read_csv("balance_sheet.csv")
income = pd.read_csv("income_statement.csv")
both = balance.merge(income, on=["ticker", "fiscal_year", "currency"], validate="one_to_one")
both["net_debt_to_ebitda"] = (
    both["short_term_debt_m"] + both["long_term_debt_m"] - both["cash_m"]
) / both["ebitda_m"]
```

The merge is inner by default, so FY2020, which has a balance sheet but no income statement, drops out.
`validate="one_to_one"` makes pandas raise if either table holds a company-year twice, instead of quietly
multiplying rows.

## Why debt comes first

Lenders are paid interest whatever happens; shareholders get what is left. That ordering magnifies every
change in operating profit before it reaches them. Mersey Grid's FY2025 operating profit was 3,802.03m and
its interest 2,546.69m, leaving 1,255.34m before tax. A 10% fall in operating profit (380.20m) would take
30% off that. A low P/E on a heavily indebted company is often not a bargain but the market's price for
that magnification.

## Caveats

- **Compare like with like.** Utilities have regulated, predictable revenue and carry more debt than a
  retailer could survive. Mersey Grid is judged against the other five utilities, not against the universe.
- **Banks and insurers break these ratios.** In this template their customer deposits and policy reserves
  sit in `other_non_current_liabilities_m`, not in debt. Thornbury Bank shows net cash, which is correct
  arithmetic and nonsense: its deposits alone are more than eight times its equity.
- **Book values are history.** Equity on the balance sheet is what shareholders put in and the company kept,
  not what the shares are worth today.
